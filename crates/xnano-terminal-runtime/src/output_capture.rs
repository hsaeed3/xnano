//! Keeping text written to standard output and standard error off the screen of a live
//! session.
//!
//! A live session draws with escape sequences on the terminal. Anything else written to the
//! terminal at the same time (a `print`, a log record, a warning, a message from a native
//! library) lands in the middle of a frame and corrupts the display. While a session is open,
//! [`OutputCapture`] points descriptors 1 and 2 at pipes and reads them on background
//! threads, so nothing a program prints can reach the screen. The session itself draws
//! through [`terminal_output`], which keeps writing to the real terminal. When the session
//! ends, whatever was not collected with [`OutputCapture::take`] or
//! [`OutputCapture::take_pieces`] is printed to the stream it was written to, so no output is
//! lost.
//!
//! On platforms other than Unix nothing is captured.

use std::collections::VecDeque;
use std::io::{self, IsTerminal, Write};
#[cfg(unix)]
use std::sync::atomic::AtomicBool;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, Weak};

/// The most captured bytes kept; older output is dropped first.
pub const MAXIMUM_CAPTURED_BYTES: usize = 8 * 1024 * 1024;

/// Which stream captured text was written to.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Stream {
    Output,
    Error,
}

/// Captured text and the stream it was written to.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CapturedPiece {
    pub stream: Stream,
    pub text: String,
}

/// The bytes of one read, exactly as they were written.
#[derive(Debug)]
struct Chunk {
    stream: Stream,
    bytes: Vec<u8>,
}

/// The chunks that were not taken, in the order they were received across both streams.
#[derive(Default)]
struct Queue {
    chunks: VecDeque<Chunk>,
    total_bytes: usize,
}

/// Called from a background thread whenever new output was captured.
pub type OutputNotifier = Arc<dyn Fn() + Send + Sync>;

// Output is only captured on Unix, so nothing is pushed elsewhere.
#[cfg_attr(not(unix), allow(dead_code))]
#[derive(Default)]
struct Captured {
    queue: Mutex<Queue>,
    dropped_bytes: AtomicU64,
}

#[cfg_attr(not(unix), allow(dead_code))]
impl Captured {
    fn queue(&self) -> MutexGuard<'_, Queue> {
        self.queue
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
    }

    fn push(&self, stream: Stream, bytes: &[u8]) {
        let mut queue = self.queue();
        queue.chunks.push_back(Chunk {
            stream,
            bytes: bytes.to_vec(),
        });
        queue.total_bytes += bytes.len();
        while queue.total_bytes > MAXIMUM_CAPTURED_BYTES {
            let Some(oldest) = queue.chunks.pop_front() else {
                break;
            };
            queue.total_bytes -= oldest.bytes.len();
            self.dropped_bytes
                .fetch_add(oldest.bytes.len() as u64, Ordering::SeqCst);
        }
    }

    /// Remove every chunk, as bytes.
    fn drain(&self) -> VecDeque<Chunk> {
        std::mem::take(&mut *self.queue()).chunks
    }

    /// Remove every whole character, as text. Each stream is decoded on its own, so a
    /// character split between two reads is put together even when the other stream was
    /// written in between. The bytes of a character that has not fully arrived stay in the
    /// queue, for the next call or for the end of the capture.
    fn drain_pieces(&self) -> Vec<CapturedPiece> {
        let mut queue = self.queue();
        let mut pieces: Vec<CapturedPiece> = Vec::new();
        let (mut output, mut error) = (Vec::new(), Vec::new());
        for chunk in std::mem::take(&mut *queue).chunks {
            let unfinished = match chunk.stream {
                Stream::Output => &mut output,
                Stream::Error => &mut error,
            };
            let mut bytes = std::mem::take(unfinished);
            bytes.extend_from_slice(&chunk.bytes);
            *unfinished = bytes.split_off(bytes.len() - unfinished_character_length(&bytes));
            if bytes.is_empty() {
                continue;
            }
            let text = String::from_utf8_lossy(&bytes);
            match pieces.last_mut() {
                Some(last) if last.stream == chunk.stream => last.text.push_str(&text),
                _ => pieces.push(CapturedPiece {
                    stream: chunk.stream,
                    text: text.into_owned(),
                }),
            }
        }
        for (stream, bytes) in [(Stream::Output, output), (Stream::Error, error)] {
            if !bytes.is_empty() {
                queue.total_bytes += bytes.len();
                queue.chunks.push_back(Chunk { stream, bytes });
            }
        }
        pieces
    }
}

/// How many bytes at the end of `bytes` begin a UTF-8 character that needs more bytes.
fn unfinished_character_length(bytes: &[u8]) -> usize {
    // A character is at most four bytes, so an unfinished one is at most three.
    (1..=bytes.len().min(3))
        .find(|length| {
            std::str::from_utf8(&bytes[bytes.len() - length..])
                .is_err_and(|error| error.valid_up_to() == 0 && error.error_len().is_none())
        })
        .unwrap_or(0)
}

#[cfg(unix)]
mod platform {
    use std::fs::File;
    use std::io::{self, Read};
    use std::os::fd::OwnedFd;
    use std::sync::Mutex;
    use std::sync::atomic::Ordering;
    use std::thread::JoinHandle;
    use std::time::Duration;

    use rustix::event::{PollFd, PollFlags, Timespec, poll};
    use rustix::io::{FdFlags, fcntl_dupfd_cloexec, fcntl_setfd, ioctl_fionread};
    use rustix::pipe::pipe;
    use rustix::stdio::{dup2_stderr, dup2_stdout, stderr, stdout};

    use super::{Arc, AtomicBool, Captured, OutputNotifier, Stream};

    /// The real terminal, while output is captured.
    pub static REAL_TERMINAL: Mutex<Option<Arc<File>>> = Mutex::new(None);

    /// The descriptors needed to point standard output at the terminal and back.
    struct Lift {
        real_output: OwnedFd,
        captured_output: OwnedFd,
    }

    static LIFT: Mutex<Option<Arc<Lift>>> = Mutex::new(None);

    pub struct Redirect {
        real_output: OwnedFd,
        real_error: OwnedFd,
        should_stop: Arc<AtomicBool>,
        readers: Vec<JoinHandle<()>>,
    }

    /// Standard output points at the real terminal for as long as this lives.
    pub struct LiftGuard(Option<Arc<Lift>>);

    impl Drop for LiftGuard {
        fn drop(&mut self) {
            if let Some(lift) = &self.0 {
                let _ = dup2_stdout(&lift.captured_output);
            }
        }
    }

    pub fn lift() -> LiftGuard {
        let lift = LIFT
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
            .clone();
        if let Some(lift) = &lift {
            let _ = dup2_stdout(&lift.real_output);
        }
        LiftGuard(lift)
    }

    fn read_loop(
        pipe: File,
        stream: Stream,
        captured: &Captured,
        should_stop: &AtomicBool,
        notifier: Option<&OutputNotifier>,
    ) {
        let mut pipe = pipe;
        let mut buffer = vec![0_u8; 16 * 1024];
        loop {
            // Read before the pipe is looked at: everything written before the stop is in the
            // pipe by then.
            let is_stopping = should_stop.load(Ordering::SeqCst);
            let timeout = Timespec {
                tv_sec: 0,
                tv_nsec: Duration::from_millis(40).as_nanos() as _,
            };
            let is_readable = {
                let mut descriptors = [PollFd::new(&pipe, PollFlags::IN)];
                matches!(poll(&mut descriptors, Some(&timeout)), Ok(count) if count > 0)
            };
            if !is_readable {
                if is_stopping {
                    return;
                }
                continue;
            }
            if is_stopping {
                // A child process can hold the stream open and never stop writing, so only
                // what is in the pipe now is read, not everything until the stream ends.
                let waiting = ioctl_fionread(&pipe).unwrap_or(0);
                let mut bytes = Vec::new();
                let _ = pipe.take(waiting).read_to_end(&mut bytes);
                captured.push(stream, &bytes);
                return;
            }
            match pipe.read(&mut buffer) {
                // Every writer closed.
                Ok(0) => return,
                Ok(count) => {
                    captured.push(stream, &buffer[..count]);
                    if let Some(notify) = notifier {
                        notify();
                    }
                }
                Err(error) if error.kind() == io::ErrorKind::Interrupted => {}
                Err(_) => return,
            }
        }
    }

    pub fn start(
        captured: &Arc<Captured>,
        notifier: Option<OutputNotifier>,
    ) -> io::Result<Redirect> {
        // A child process gets descriptors 1 and 2 and none of the copies kept here.
        let real_output = fcntl_dupfd_cloexec(stdout(), 3)?;
        let real_error = fcntl_dupfd_cloexec(stderr(), 3)?;
        let (output_read, output_write) = pipe()?;
        let (error_read, error_write) = pipe()?;
        for end in [&output_read, &output_write, &error_read, &error_write] {
            fcntl_setfd(end, FdFlags::CLOEXEC)?;
        }
        dup2_stdout(&output_write)?;
        dup2_stderr(&error_write)?;
        // Only descriptors 1 and 2 (and the lift below) may keep the write ends open, so
        // the readers see the end of the stream when they are restored.
        drop(error_write);
        *LIFT
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner) = Some(Arc::new(Lift {
            real_output: real_output.try_clone()?,
            captured_output: output_write,
        }));
        *REAL_TERMINAL
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner) =
            Some(Arc::new(File::from(real_output.try_clone()?)));
        let should_stop = Arc::new(AtomicBool::new(false));
        let mut readers = Vec::new();
        for (read_end, stream) in [(output_read, Stream::Output), (error_read, Stream::Error)] {
            let captured = Arc::clone(captured);
            let should_stop = Arc::clone(&should_stop);
            let notifier = notifier.clone();
            readers.push(
                std::thread::Builder::new()
                    .name("xnano-output-capture".into())
                    .spawn(move || {
                        read_loop(
                            File::from(read_end),
                            stream,
                            &captured,
                            &should_stop,
                            notifier.as_ref(),
                        );
                    })?,
            );
        }
        Ok(Redirect {
            real_output,
            real_error,
            should_stop,
            readers,
        })
    }

    impl Redirect {
        /// Point descriptors 1 and 2 back at the terminal and stop the readers once they
        /// have read everything that was written.
        pub fn restore(self) {
            let _ = dup2_stdout(&self.real_output);
            let _ = dup2_stderr(&self.real_error);
            *REAL_TERMINAL
                .lock()
                .unwrap_or_else(std::sync::PoisonError::into_inner) = None;
            *LIFT
                .lock()
                .unwrap_or_else(std::sync::PoisonError::into_inner) = None;
            self.should_stop.store(true, Ordering::SeqCst);
            for reader in self.readers {
                let _ = reader.join();
            }
        }
    }

    pub fn real_terminal() -> Option<Arc<File>> {
        REAL_TERMINAL
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
            .clone()
    }
}

#[cfg(not(unix))]
mod platform {
    use std::io;
    use std::sync::Arc;

    use super::{Captured, OutputNotifier};

    pub struct Redirect;

    pub struct LiftGuard;

    impl Drop for LiftGuard {
        fn drop(&mut self) {}
    }

    pub fn lift() -> LiftGuard {
        LiftGuard
    }

    pub fn start(
        _captured: &Arc<Captured>,
        _notifier: Option<OutputNotifier>,
    ) -> io::Result<Redirect> {
        Err(io::Error::new(
            io::ErrorKind::Unsupported,
            "output capture is not available on this platform",
        ))
    }

    impl Redirect {
        pub fn restore(self) {}
    }
}

/// Point standard output at the real terminal until the guard is dropped.
///
/// Some terminal libraries write their questions (such as "where is the cursor?") to
/// standard output without being given a writer. While output is captured those would
/// land in the capture, so they are asked with this held.
pub fn lift_capture() -> impl Drop {
    platform::lift()
}

/// A writer that waits for room when what it writes to is full. For the live session it is the
/// real terminal, even while output is captured.
pub struct TerminalOutput(OutputTarget);

enum OutputTarget {
    Standard(io::Stdout),
    Error(io::Stderr),
    #[cfg(unix)]
    Terminal(io::BufWriter<std::fs::File>),
}

/// A writer for the real terminal.
///
/// While output is captured this is a buffered copy of the descriptor that was standard
/// output when capturing started; otherwise it is standard output.
pub fn terminal_output() -> TerminalOutput {
    #[cfg(unix)]
    if let Some(terminal) = platform::real_terminal()
        && let Ok(file) = terminal.try_clone()
    {
        return TerminalOutput(OutputTarget::Terminal(io::BufWriter::with_capacity(
            64 * 1024,
            file,
        )));
    }
    TerminalOutput(OutputTarget::Standard(io::stdout()))
}

impl TerminalOutput {
    /// Whether this writes to a terminal.
    pub fn is_terminal(&self) -> bool {
        match &self.0 {
            OutputTarget::Standard(output) => output.is_terminal(),
            OutputTarget::Error(output) => output.is_terminal(),
            #[cfg(unix)]
            OutputTarget::Terminal(output) => output.get_ref().is_terminal(),
        }
    }
}

/// The descriptor that was standard output when capturing started, while it is captured.
///
/// Used to ask what the terminal supports while standard output is a pipe.
pub fn real_terminal_file() -> Option<Arc<std::fs::File>> {
    #[cfg(unix)]
    {
        platform::real_terminal()
    }
    #[cfg(not(unix))]
    {
        None
    }
}

impl Write for TerminalOutput {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        loop {
            let result = match &mut self.0 {
                OutputTarget::Standard(output) => output.write(bytes),
                OutputTarget::Error(output) => output.write(bytes),
                #[cfg(unix)]
                OutputTarget::Terminal(output) => output.write(bytes),
            };
            if !self.waited_for_room(&result) {
                return result;
            }
        }
    }

    fn flush(&mut self) -> io::Result<()> {
        loop {
            let result = match &mut self.0 {
                OutputTarget::Standard(output) => output.flush(),
                OutputTarget::Error(output) => output.flush(),
                #[cfg(unix)]
                OutputTarget::Terminal(output) => output.flush(),
            };
            if !self.waited_for_room(&result) {
                return result;
            }
        }
    }
}

impl TerminalOutput {
    /// A terminal that was switched to non-blocking mode (the input library does that to a
    /// descriptor it shares) refuses a write while its buffer is full. Wait until it has room,
    /// and say whether the write should be tried again.
    fn waited_for_room<T>(&self, result: &io::Result<T>) -> bool {
        if !matches!(result, Err(error) if error.kind() == io::ErrorKind::WouldBlock) {
            return false;
        }
        #[cfg(unix)]
        {
            use rustix::event::{PollFd, PollFlags, Timespec, poll};
            use std::os::fd::AsFd;

            let fd = match &self.0 {
                OutputTarget::Standard(output) => output.as_fd().try_clone_to_owned(),
                OutputTarget::Error(output) => output.as_fd().try_clone_to_owned(),
                OutputTarget::Terminal(output) => output.get_ref().as_fd().try_clone_to_owned(),
            };
            let Ok(fd) = fd else {
                return false;
            };
            let mut descriptors = [PollFd::new(&fd, PollFlags::OUT)];
            let limit = Timespec {
                tv_sec: 0,
                tv_nsec: 50_000_000,
            };
            poll(&mut descriptors, Some(&limit)).is_ok()
        }
        #[cfg(not(unix))]
        {
            std::thread::sleep(std::time::Duration::from_millis(1));
            true
        }
    }
}

/// Standard output and standard error, captured until [`OutputCapture::finish`].
pub struct OutputCapture(Arc<CaptureState>);

struct CaptureState {
    captured: Arc<Captured>,
    /// Taken by whoever ends the capture first.
    redirect: Mutex<Option<platform::Redirect>>,
}

/// The capture that holds descriptors 1 and 2, for ending it without the session that owns it.
static ACTIVE: Mutex<Weak<CaptureState>> = Mutex::new(Weak::new());

/// End the running capture, if there is one, and print what was not taken.
///
/// For a process that is about to exit while the owner of the capture cannot answer.
pub fn finish_active_capture() {
    let active = ACTIVE
        .lock()
        .unwrap_or_else(std::sync::PoisonError::into_inner)
        .upgrade();
    if let Some(state) = active {
        state.finish();
    }
}

impl OutputCapture {
    /// Start capturing. `notifier` is called from a background thread when output arrives.
    ///
    /// Anything the program has buffered itself (Python's `sys.stdout`, for example) should
    /// be flushed first, so it is shown before the session rather than inside it.
    pub fn start(notifier: Option<OutputNotifier>) -> io::Result<Self> {
        let captured = Arc::new(Captured::default());
        let _ = io::stdout().flush();
        let _ = io::stderr().flush();
        let redirect = platform::start(&captured, notifier)?;
        let state = Arc::new(CaptureState {
            captured,
            redirect: Mutex::new(Some(redirect)),
        });
        *ACTIVE
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner) = Arc::downgrade(&state);
        Ok(Self(state))
    }

    /// Everything captured since the last call, with both streams joined. Text from one
    /// stream keeps the order it was written in; text from the two streams is joined in the
    /// order it was read, which can differ slightly from the order it was written. The
    /// text is no longer printed when the capture finishes.
    pub fn take(&self) -> String {
        let bytes: Vec<u8> = self
            .0
            .captured
            .drain()
            .into_iter()
            .flat_map(|chunk| chunk.bytes)
            .collect();
        String::from_utf8_lossy(&bytes).into_owned()
    }

    /// Everything captured since the last call, in the order it was received, each piece
    /// with the stream it was written to. Neighboring text of one stream is one piece.
    ///
    /// The bytes of a character that has not fully arrived are not taken: the next call
    /// returns the whole character, or the bytes are printed when the capture finishes.
    /// Bytes that are not UTF-8 become `U+FFFD`.
    pub fn take_pieces(&self) -> Vec<CapturedPiece> {
        self.0.captured.drain_pieces()
    }

    /// Give standard output and standard error back, then print what was not taken to the
    /// stream it was written to.
    pub fn finish(self) {
        self.0.finish();
    }
}

impl CaptureState {
    fn finish(&self) {
        let redirect = self
            .redirect
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
            .take();
        let Some(redirect) = redirect else {
            return;
        };
        let _ = io::stdout().flush();
        let _ = io::stderr().flush();
        redirect.restore();
        let chunks = self.captured.drain();
        let mut output = TerminalOutput(OutputTarget::Standard(io::stdout()));
        let mut error = TerminalOutput(OutputTarget::Error(io::stderr()));
        for chunk in chunks {
            let _ = match chunk.stream {
                Stream::Output => output.write_all(&chunk.bytes),
                Stream::Error => error.write_all(&chunk.bytes),
            };
        }
        let dropped = self.captured.dropped_bytes.load(Ordering::SeqCst);
        if dropped > 0 {
            let _ = writeln!(
                error,
                "xnano: {dropped} bytes of earlier output were dropped because more than \
                 {MAXIMUM_CAPTURED_BYTES} bytes were written during the live session"
            );
        }
        let _ = output.flush();
        let _ = error.flush();
    }
}

impl Drop for OutputCapture {
    fn drop(&mut self) {
        self.0.finish();
    }
}

#[cfg(all(test, unix))]
mod tests {
    use super::*;

    /// Descriptors 1 and 2 are process-wide, so the capture tests run one at a time.
    static SERIAL: Mutex<()> = Mutex::new(());

    #[test]
    fn captured_output_is_taken_and_kept_off_the_terminal() {
        let _serial = SERIAL
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        // The test harness prints its progress (such as the `.` of a passing test) to
        // descriptor 1 from its own thread, so that text is captured too and can land right
        // before or after these writes, on the same line. Each write is one write of fewer
        // than `PIPE_BUF` bytes to a pipe, so it arrives whole, and is looked for as text
        // rather than as a line of its own.
        let (first, second, third) = (
            "output capture test: first\n",
            "output capture test: second\n",
            "output capture test: third\n",
        );
        let capture = OutputCapture::start(None).expect("capture starts");
        // Writes straight to descriptors 1 and 2, as a native library would.
        {
            use std::os::fd::AsFd;
            let _ = rustix::io::write(rustix::stdio::stdout().as_fd(), first.as_bytes());
            let _ = rustix::io::write(rustix::stdio::stderr().as_fd(), second.as_bytes());
            let _ = rustix::io::write(rustix::stdio::stdout().as_fd(), third.as_bytes());
        }
        let mut text = String::new();
        for _ in 0..100 {
            text.push_str(&capture.take());
            if [first, second, third]
                .iter()
                .all(|written| text.contains(written))
            {
                break;
            }
            std::thread::sleep(std::time::Duration::from_millis(20));
        }
        capture.finish();
        for written in [first, second, third] {
            assert_eq!(
                text.matches(written).count(),
                1,
                "{written:?} is captured once, in {text:?}"
            );
        }
        // Within one stream the order is the order written.
        assert!(
            text.find(first) < text.find(third),
            "standard output keeps its order, in {text:?}"
        );
    }

    #[test]
    fn the_terminal_writer_bypasses_the_capture() {
        let _serial = SERIAL
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        let capture = OutputCapture::start(None).expect("capture starts");
        // The harness prints the names of other tests into the capture, and names hold no
        // hyphen, so this text cannot come from them.
        let drawing = "drawn-by-the-terminal-writer";
        let mut terminal = terminal_output();
        terminal
            .write_all(drawing.as_bytes())
            .expect("the real terminal accepts writes");
        terminal.flush().expect("and flushes");
        std::thread::sleep(std::time::Duration::from_millis(100));
        assert!(
            !capture.take().contains(drawing),
            "drawing is not captured output"
        );
        capture.finish();
    }

    #[test]
    fn finishing_restores_the_descriptors() {
        let _serial = SERIAL
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        let capture = OutputCapture::start(None).expect("capture starts");
        capture.finish();
        // After the capture, a writer is the real standard output again.
        assert!(matches!(terminal_output().0, OutputTarget::Standard(_)));
    }

    #[test]
    fn the_oldest_output_is_dropped_past_the_limit() {
        let captured = Captured::default();
        let block = vec![b'x'; MAXIMUM_CAPTURED_BYTES / 2 + 1];
        captured.push(Stream::Output, &block);
        captured.push(Stream::Output, &block);
        assert_eq!(captured.drain().len(), 1);
        assert_eq!(
            captured.dropped_bytes.load(Ordering::SeqCst),
            block.len() as u64
        );
    }

    fn piece(stream: Stream, text: &str) -> CapturedPiece {
        CapturedPiece {
            stream,
            text: text.to_owned(),
        }
    }

    #[test]
    fn pieces_keep_their_stream_and_the_order_across_streams() {
        let captured = Captured::default();
        captured.push(Stream::Output, b"one ");
        captured.push(Stream::Output, b"two\n");
        captured.push(Stream::Error, b"three\n");
        captured.push(Stream::Output, b"four");
        assert_eq!(
            captured.drain_pieces(),
            [
                piece(Stream::Output, "one two\n"),
                piece(Stream::Error, "three\n"),
                piece(Stream::Output, "four"),
            ]
        );
        assert_eq!(captured.drain_pieces(), []);
        assert_eq!(captured.queue().total_bytes, 0);
    }

    #[test]
    fn a_character_split_anywhere_is_whole_in_one_take_or_in_two() {
        for character in ["\u{e9}", "\u{20ac}", "\u{1f980}"] {
            for split in 1..character.len() {
                for is_taken_between in [false, true] {
                    let captured = Captured::default();
                    let (first, second) = character.as_bytes().split_at(split);
                    captured.push(Stream::Output, &[b"a", first].concat());
                    // The other stream is written in the middle of the character.
                    captured.push(Stream::Error, b"error");
                    let mut pieces = Vec::new();
                    if is_taken_between {
                        pieces = captured.drain_pieces();
                        assert_eq!(captured.queue().total_bytes, split);
                    }
                    captured.push(Stream::Output, &[second, b"b"].concat());
                    pieces.extend(captured.drain_pieces());
                    assert_eq!(
                        pieces,
                        [
                            piece(Stream::Output, "a"),
                            piece(Stream::Error, "error"),
                            piece(Stream::Output, &format!("{character}b")),
                        ]
                    );
                }
            }
        }
    }

    #[test]
    fn both_streams_can_wait_for_the_rest_of_a_character() {
        let captured = Captured::default();
        captured.push(Stream::Output, b"\xe2\x82");
        captured.push(Stream::Error, b"\xc3");
        assert_eq!(captured.drain_pieces(), []);
        assert_eq!(captured.drain_pieces(), []);
        captured.push(Stream::Error, b"\xa9");
        captured.push(Stream::Output, b"\xac");
        assert_eq!(
            captured.drain_pieces(),
            [
                piece(Stream::Error, "\u{e9}"),
                piece(Stream::Output, "\u{20ac}"),
            ]
        );
    }

    #[test]
    fn an_unfinished_character_stays_as_bytes_for_the_end_of_the_capture() {
        let captured = Captured::default();
        captured.push(Stream::Error, b"text\xe2\x82");
        assert_eq!(captured.drain_pieces(), [piece(Stream::Error, "text")]);
        let left = captured.drain();
        assert_eq!(left.len(), 1);
        assert_eq!(left[0].stream, Stream::Error);
        assert_eq!(left[0].bytes, b"\xe2\x82");
    }

    #[test]
    fn bytes_that_are_not_text_are_replaced_and_never_held_back() {
        let captured = Captured::default();
        captured.push(Stream::Output, b"a\xff");
        captured.push(Stream::Output, b"\xe2\x82");
        captured.push(Stream::Output, b"b\x80");
        assert_eq!(
            captured.drain_pieces(),
            [piece(Stream::Output, "a\u{fffd}\u{fffd}b\u{fffd}")]
        );
        assert!(captured.drain().is_empty());
    }
}
