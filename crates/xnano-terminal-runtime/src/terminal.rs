//! The live terminal: capability queries, input, modes and frame presentation.
//!
//! Everything that touches the real terminal lives here, behind the `terminal` feature, so
//! offscreen runtimes (and WebAssembly builds) never link it.

#[cfg(unix)]
use std::io::Read;
use std::io::{self, IsTerminal, Write, stdout};
use std::sync::atomic::{AtomicBool, AtomicU32, AtomicUsize, Ordering};
use std::sync::{Arc, Once};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

use crossterm::cursor::{MoveTo, SetCursorStyle, Show};
use crossterm::event::{
    DisableBracketedPaste, DisableFocusChange, EnableBracketedPaste, EnableFocusChange,
    KeyboardEnhancementFlags, PopKeyboardEnhancementFlags, PushKeyboardEnhancementFlags,
};
use crossterm::style::{Attribute, ResetColor, SetAttribute};
use crossterm::terminal::{
    BeginSynchronizedUpdate, EnableLineWrap, EndSynchronizedUpdate, EnterAlternateScreen,
    LeaveAlternateScreen, SetTitle, disable_raw_mode, enable_raw_mode,
};
use crossterm::{ExecutableCommand, QueueableCommand};
use ratatui::backend::{Backend, ClearType, CrosstermBackend, WindowSize};
use ratatui::{Terminal, TerminalOptions as RatatuiOptions, Viewport};
use ratatui_core::layout::{Position, Rect};
use termprofile::{DetectorSettings, TermProfile};

use crate::cursor::{CursorPlacement, CursorShape};
use crate::event::{Event, EventKind, EventPayload, terminal::from_crossterm};
use crate::geometry::Size;
use crate::grid::{Grid, is_protocol_cell};
use crate::output_capture::{
    CapturedPiece, OutputCapture, OutputNotifier, TerminalOutput, finish_active_capture,
    lift_capture, terminal_output,
};

pub use crate::device::{DeviceModes, KeyboardInfo, Status, TerminalInfo};

/// What the terminal said when asked.
#[derive(Debug, Default, Clone, PartialEq, Eq)]
pub struct Replies {
    pub is_kitty_graphics_supported: bool,
    pub is_sixel_supported: bool,
    pub cell_size_in_pixels: Option<(u16, u16)>,
    pub is_synchronized_output_supported: Option<bool>,
    /// The kitty keyboard protocol flags the terminal reported, when it answered.
    pub keyboard_flags: Option<u32>,
    /// Whether the primary device attributes reply, which ends every exchange, arrived.
    pub did_finish: bool,
}

/// Whether `data` holds a primary device attributes reply (`ESC [ ? attributes c`).
#[cfg_attr(not(unix), allow(dead_code))]
fn has_device_attributes_reply(data: &str) -> bool {
    data.split("\x1b[?").skip(1).any(|part| {
        let end = part
            .find(|character: char| !(character.is_ascii_digit() || character == ';'))
            .unwrap_or(part.len());
        part[end..].starts_with('c')
    })
}

/// Parse everything the terminal sent back.
pub fn parse_replies(data: &str) -> Replies {
    let mut replies = Replies::default();
    if data.contains("\x1b_Gi=31;OK") {
        replies.is_kitty_graphics_supported = true;
    }
    for part in data.split("\x1b[?").skip(1) {
        if let Some(end) = part.find('c') {
            let attributes = &part[..end];
            if attributes
                .chars()
                .all(|character| character.is_ascii_digit() || character == ';')
            {
                if attributes.split(';').any(|attribute| attribute == "4") {
                    replies.is_sixel_supported = true;
                }
                replies.did_finish = true;
            }
        }
        if let Some(rest) = part.strip_prefix("2026;")
            && let Some(state) = rest.split('$').next()
        {
            replies.is_synchronized_output_supported = Some(matches!(state, "1" | "2" | "3"));
        }
        // Kitty keyboard protocol: ESC [ ? flags u
        let digits: String = part.chars().take_while(char::is_ascii_digit).collect();
        if !digits.is_empty() && part[digits.len()..].starts_with('u') {
            replies.keyboard_flags = digits.parse().ok();
        }
    }
    if let Some(start) = data.find("\x1b[6;") {
        let rest = &data[start + 4..];
        if let Some(end) = rest.find('t') {
            let mut numbers = rest[..end]
                .split(';')
                .filter_map(|value| value.parse::<u16>().ok());
            if let (Some(height), Some(width)) = (numbers.next(), numbers.next())
                && width > 0
                && height > 0
            {
                replies.cell_size_in_pixels = Some((width, height));
            }
        }
    }
    replies
}

/// Wait up to `timeout` for input on standard input.
#[cfg(unix)]
fn wait_for_input(timeout: Duration) -> bool {
    use rustix::event::{PollFd, PollFlags, Timespec, poll};
    let stdin = io::stdin();
    let mut descriptors = [PollFd::new(&stdin, PollFlags::IN)];
    let timeout = Timespec {
        tv_sec: timeout.as_secs() as _,
        tv_nsec: i64::from(timeout.subsec_nanos()) as _,
    };
    matches!(poll(&mut descriptors, Some(&timeout)), Ok(count) if count > 0)
}

#[cfg(not(unix))]
fn wait_for_input(timeout: Duration) -> bool {
    crossterm::event::poll(timeout).unwrap_or(false)
}

/// Ask the terminal about graphics, synchronized output, cell size and the keyboard.
///
/// Returns `None` when there is no terminal to ask. The exchange ends with the primary
/// device attributes request, which every terminal answers, so a terminal that does not
/// know the other queries still ends the wait early.
#[cfg(unix)]
pub fn query_terminal(timeout: Duration) -> Option<Replies> {
    if !(terminal_output().is_terminal() && io::stdin().is_terminal()) {
        return None;
    }
    let was_raw = crossterm::terminal::is_raw_mode_enabled().unwrap_or(false);
    if !was_raw {
        enable_raw_mode().ok()?;
    }
    let query = "\x1b_Gi=31,s=1,v=1,a=q,t=d,f=24;AAAA\x1b\\\x1b[?2026$p\x1b[16t\x1b[?u\x1b[c";
    let mut output = terminal_output();
    let written = output
        .write_all(query.as_bytes())
        .and_then(|()| output.flush());
    let mut received = Vec::new();
    if written.is_ok() {
        let deadline = Instant::now() + timeout;
        let mut chunk = [0_u8; 512];
        loop {
            let remaining = deadline.saturating_duration_since(Instant::now());
            if remaining.is_zero() || !wait_for_input(remaining) {
                break;
            }
            match io::stdin().lock().read(&mut chunk) {
                Ok(0) | Err(_) => break,
                Ok(count) => received.extend_from_slice(&chunk[..count]),
            }
            if has_device_attributes_reply(&String::from_utf8_lossy(&received)) {
                break;
            }
        }
    }
    if !was_raw {
        let _ = disable_raw_mode();
    }
    written.ok()?;
    Some(parse_replies(&String::from_utf8_lossy(&received)))
}

#[cfg(not(unix))]
pub fn query_terminal(_timeout: Duration) -> Option<Replies> {
    None
}

fn color_profile_name(profile: TermProfile) -> &'static str {
    match profile {
        TermProfile::NoTty => "no_terminal",
        TermProfile::NoColor => "no_color",
        TermProfile::Ansi16 => "ansi16",
        TermProfile::Ansi256 => "ansi256",
        TermProfile::TrueColor => "truecolor",
    }
}

/// Everything one terminal query learns.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Probe {
    pub terminal: TerminalInfo,
    pub keyboard: KeyboardInfo,
}

fn keyboard_from(is_terminal: bool, replies: Option<&Replies>, timeout: Duration) -> KeyboardInfo {
    if !is_terminal {
        return KeyboardInfo {
            enhancement: Status::Unsupported,
            unavailable_reason: Some(
                "standard input and output are not a terminal, so there is no keyboard to query"
                    .to_owned(),
            ),
        };
    }
    match replies {
        None => KeyboardInfo {
            enhancement: Status::Unknown,
            unavailable_reason: Some("the terminal could not be queried".to_owned()),
        },
        Some(replies) if replies.keyboard_flags.is_some() => KeyboardInfo {
            enhancement: Status::Supported,
            unavailable_reason: None,
        },
        Some(replies) if replies.did_finish => KeyboardInfo {
            enhancement: Status::Unsupported,
            unavailable_reason: Some(
                "the terminal answered but does not support the kitty keyboard protocol".to_owned(),
            ),
        },
        Some(_) => KeyboardInfo {
            enhancement: Status::Unknown,
            unavailable_reason: Some(format!(
                "the terminal did not answer within {} milliseconds",
                timeout.as_millis()
            )),
        },
    }
}

/// Ask the terminal what it supports, falling back to the environment when it is silent.
///
/// A terminal that never answers yields `Unknown` statuses, never an error.
pub fn probe(timeout: Duration) -> Probe {
    let is_terminal = terminal_output().is_terminal() && io::stdin().is_terminal();
    let profile = match crate::output_capture::real_terminal_file() {
        Some(terminal) => TermProfile::detect(&*terminal, DetectorSettings::default()),
        None => TermProfile::detect(&stdout(), DetectorSettings::default()),
    };
    let is_inside_tmux = std::env::var_os("TMUX").is_some();
    let replies = if is_terminal {
        query_terminal(timeout)
    } else {
        None
    };
    let known = replies.clone().unwrap_or_default();
    let program = std::env::var("TERM_PROGRAM").unwrap_or_default();
    let is_iterm2_like = matches!(program.as_str(), "iTerm.app" | "WezTerm" | "vscode")
        || std::env::var_os("ITERM_SESSION_ID").is_some();
    let graphics_protocol = if !is_terminal || is_inside_tmux {
        "half_blocks"
    } else if known.is_kitty_graphics_supported {
        "kitty"
    } else if known.is_sixel_supported {
        "sixel"
    } else if is_iterm2_like {
        "iterm2"
    } else {
        "half_blocks"
    };
    Probe {
        terminal: TerminalInfo {
            is_terminal,
            is_live_terminal_available: true,
            color_profile: color_profile_name(profile),
            graphics_protocol,
            cell_size_in_pixels: known.cell_size_in_pixels,
            synchronized_output: match known.is_synchronized_output_supported {
                Some(true) => Status::Supported,
                Some(false) => Status::Unsupported,
                None => Status::Unknown,
            },
        },
        keyboard: keyboard_from(is_terminal, replies.as_ref(), timeout),
    }
}

/// Find out what the terminal supports.
pub fn detect_terminal(timeout: Duration) -> TerminalInfo {
    probe(timeout).terminal
}

/// Ask whether the terminal supports richer key reporting. Asking enables nothing.
pub fn query_keyboard(timeout: Duration) -> KeyboardInfo {
    probe(timeout).keyboard
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum MouseCapture {
    Off,
    Buttons,
    Motion,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum KeyboardMode {
    /// Key events are not delivered from the device (an interrupt chord may still be).
    Off,
    Basic,
    Disambiguated,
    ReleaseEvents,
}

/// How a live session sets up the terminal.
#[derive(Debug, Clone)]
pub struct SessionOptions {
    pub mouse: MouseCapture,
    /// Deliver wheel reports. The terminal reports the wheel only while mouse reporting is on,
    /// so this switches reporting on even when `mouse` is off; the reader then drops the
    /// button and motion reports.
    pub scroll: bool,
    /// Keep the interrupt chord (Ctrl-C) whatever `keyboard` says: the runtime turns it into
    /// a stop, so dropping it would leave a session that cannot be ended from the keyboard.
    pub keeps_interrupt_chord: bool,
    pub bracketed_paste: bool,
    pub focus_reporting: bool,
    pub keyboard: KeyboardMode,
    pub capability_timeout: Duration,
    pub alternate_screen: bool,
    pub raw_mode: bool,
    pub drain_reports_on_exit: bool,
    pub drain_timeout: Duration,
    pub inline_height: Option<u16>,
    /// Draw no wider than this many columns (an inline session only).
    pub inline_width: Option<u16>,
    pub should_handle_exit_signals: bool,
    /// Erase the session's area when it closes instead of leaving it on the screen.
    pub should_clear_on_close: bool,
    /// Keep text written to standard output and standard error off the screen while the
    /// session is open (see [`crate::output_capture`]).
    pub should_capture_output: bool,
}

/// Whether an event that came from the device is passed on, given the session's input gates.
///
/// Only events from the person at the terminal are filtered: a keyboard that is off drops key
/// events (except the interrupt chord when the session keeps it), mouse reporting that is off
/// drops button and motion reports, and a wheel that is off drops wheel reports. Every other
/// kind of event passes.
pub fn should_deliver(event: &Event, options: &SessionOptions) -> bool {
    match &event.payload {
        EventPayload::Key(_) => {
            options.keyboard != KeyboardMode::Off
                || (options.keeps_interrupt_chord && is_interrupt_chord(event))
        }
        EventPayload::Mouse(mouse) => {
            if mouse.kind == crate::event::MouseKind::Scroll {
                options.scroll
            } else {
                options.mouse != MouseCapture::Off
            }
        }
        _ => true,
    }
}

/// Whether an event is a key event of Ctrl-C.
pub fn is_interrupt_chord(event: &Event) -> bool {
    matches!(&event.payload, EventPayload::Key(key)
        if key.key == "c" && key.modifiers.contains(crate::event::KeyModifiers::CONTROL))
}

/// Rolls back terminal modes if taking over the terminal fails halfway through.
#[derive(Default)]
struct TerminalSetupGuard {
    modes: DeviceModes,
    armed: bool,
}

impl Drop for TerminalSetupGuard {
    fn drop(&mut self) {
        if !self.armed {
            return;
        }
        let mut output = terminal_output();
        if self.modes.is_alternate_screen_enabled {
            let _ = output.execute(LeaveAlternateScreen);
            IS_ON_ALTERNATE_SCREEN.store(false, Ordering::SeqCst);
        }
        if self.modes.is_raw_mode_enabled {
            let _ = disable_raw_mode();
        }
        emit_reset_sequences();
        let _ = output.flush();
    }
}

pub type EventSink = Arc<dyn Fn(Event) + Send + Sync>;

/// Best-effort reset used on every exit path. Errors are ignored.
const RESET_BLOB: &[u8] = b"\
\x1b[!p\x0f\x1b(B\x1b)B\x1b[0m\x1b[39m\x1b[49m\x1b[59m\x1b[?25h\x1b[0 q\x1b[?7h\
\x1b[?1000l\x1b[?1002l\x1b[?1003l\x1b[?1005l\x1b[?1006l\x1b[?1015l\x1b[?1004l\
\x1b[?2004l\x1b[?2026l";

/// Leave every private mode the session may have armed.
pub fn emit_reset_sequences() {
    let mut out = terminal_output();
    let _ = out.execute(EndSynchronizedUpdate);
    let _ = out.execute(DisableBracketedPaste);
    let _ = out.execute(DisableFocusChange);
    let _ = out.execute(PopKeyboardEnhancementFlags);
    let _ = out.execute(Show);
    let _ = out.execute(SetCursorStyle::DefaultUserShape);
    let _ = out.execute(EnableLineWrap);
    let _ = out.execute(ResetColor);
    let _ = out.execute(SetAttribute(Attribute::Reset));
    let _ = out.write_all(RESET_BLOB);
    let _ = out.flush();
}

/// Whether the live session draws on the alternate screen.
static IS_ON_ALTERNATE_SCREEN: AtomicBool = AtomicBool::new(false);

static ABANDON_PREPARATION: std::sync::OnceLock<fn()> = std::sync::OnceLock::new();

/// Set what runs before `abandon_session` ends the process, such as handing over text the
/// program buffered. It must return soon even while the program is stuck.
pub fn set_abandon_preparation(prepare: fn()) {
    let _ = ABANDON_PREPARATION.set(prepare);
}

/// End the process while the program does not answer: put the terminal back, print the text
/// that was held back and exit.
///
/// The session belongs to a thread that is stuck, so nothing here waits for it.
pub fn abandon_session(exit_code: i32) -> ! {
    if let Some(prepare) = ABANDON_PREPARATION.get() {
        prepare();
    }
    let _ = disable_raw_mode();
    let mut output = terminal_output();
    if IS_ON_ALTERNATE_SCREEN.load(Ordering::SeqCst) {
        let _ = output.execute(LeaveAlternateScreen);
    } else {
        // Below the line the cursor is on, without the rest of an inline region.
        let _ = output.write_all(b"\r\n\x1b[J");
    }
    let _ = output.flush();
    emit_reset_sequences();
    finish_active_capture();
    std::process::exit(exit_code)
}

thread_local! {
    static IS_PANIC_GUARDED: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}

/// Restore the previous panic-suppression state, including across nested guards.
struct PanicScope(bool);

impl PanicScope {
    fn enter() -> Self {
        Self(IS_PANIC_GUARDED.with(|flag| flag.replace(true)))
    }
}

impl Drop for PanicScope {
    fn drop(&mut self) {
        IS_PANIC_GUARDED.with(|flag| flag.set(self.0));
    }
}

/// Run `body` so a panic inside it is reported to the caller instead of resetting the
/// terminal under the interface.
pub fn guard_panics<T>(body: impl FnOnce() -> T) -> Result<T, String> {
    let _scope = PanicScope::enter();
    let outcome = std::panic::catch_unwind(std::panic::AssertUnwindSafe(body));
    outcome.map_err(|payload| {
        payload
            .downcast_ref::<&str>()
            .map(|message| (*message).to_owned())
            .or_else(|| payload.downcast_ref::<String>().cloned())
            .unwrap_or_else(|| "an unknown internal error".to_owned())
    })
}

type PanicHook = Arc<dyn Fn(&std::panic::PanicHookInfo<'_>) + Sync + Send>;

static PANIC_HOOK_INSTALL: Once = Once::new();
static ACTIVE_TERMINAL_SESSIONS: AtomicUsize = AtomicUsize::new(0);

/// Puts the terminal back when a panic escapes while a live session exists.
struct PanicGuard;

impl PanicGuard {
    fn install() -> Self {
        PANIC_HOOK_INSTALL.call_once(|| {
            let previous: PanicHook = Arc::from(std::panic::take_hook());
            let hook = Arc::clone(&previous);
            std::panic::set_hook(Box::new(move |info| {
                if IS_PANIC_GUARDED.with(std::cell::Cell::get) {
                    return;
                }
                if ACTIVE_TERMINAL_SESSIONS.load(Ordering::SeqCst) > 0 {
                    let _ = disable_raw_mode();
                    let _ = terminal_output().execute(LeaveAlternateScreen);
                    emit_reset_sequences();
                }
                hook(info);
            }));
        });
        ACTIVE_TERMINAL_SESSIONS.fetch_add(1, Ordering::SeqCst);
        Self
    }
}

impl Drop for PanicGuard {
    fn drop(&mut self) {
        ACTIVE_TERMINAL_SESSIONS.fetch_sub(1, Ordering::SeqCst);
    }
}

#[cfg(unix)]
mod exit_signals {
    //! `SIGTERM` and `SIGHUP` while a live session is open.
    //!
    //! The first becomes an `exit_requested` event so the application can shut down; a
    //! second restores the terminal and exits.

    use super::{Event, EventKind, EventPayload, EventSink};
    use std::sync::atomic::{AtomicBool, Ordering};
    use std::sync::{Arc, Mutex, Once, Weak};

    use signal_hook::consts::{SIGHUP, SIGTERM};
    use signal_hook::iterator::Signals;

    static SINKS: Mutex<Vec<Weak<dyn Fn(Event) + Send + Sync>>> = Mutex::new(Vec::new());
    static IS_EXIT_REQUESTED: AtomicBool = AtomicBool::new(false);
    static LISTENER: Once = Once::new();

    fn live_sinks() -> Vec<EventSink> {
        let mut sinks = SINKS
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        sinks.retain(|sink| sink.strong_count() > 0);
        sinks.iter().filter_map(Weak::upgrade).collect()
    }

    fn handle(signal: i32) {
        let sinks = live_sinks();
        if sinks.is_empty() {
            let _ = signal_hook::low_level::emulate_default_handler(signal);
            return;
        }
        if IS_EXIT_REQUESTED.swap(true, Ordering::SeqCst) {
            super::abandon_session(128 + signal);
        }
        for sink in sinks {
            sink(Event::new(
                EventKind::ExitRequested,
                EventPayload::Signal(signal),
            ));
        }
    }

    pub fn register(sink: &EventSink) {
        LISTENER.call_once(|| {
            if let Ok(mut signals) = Signals::new([SIGTERM, SIGHUP]) {
                let _ = std::thread::Builder::new()
                    .name("xnano-exit-signals".into())
                    .spawn(move || {
                        for signal in signals.forever() {
                            handle(signal);
                        }
                    });
            }
        });
        SINKS
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
            .push(Arc::downgrade(sink));
    }

    pub fn unregister(sink: &EventSink) {
        let mut sinks = SINKS
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        sinks.retain(|candidate| {
            candidate
                .upgrade()
                .is_some_and(|other| !Arc::ptr_eq(&other, sink))
        });
        if sinks.is_empty() {
            IS_EXIT_REQUESTED.store(false, Ordering::SeqCst);
        }
    }
}

/// Reads terminal input on its own thread and hands each event to the sink.
struct InputReader {
    should_stop: Arc<AtomicBool>,
    handle: Option<JoinHandle<()>>,
}

/// Where the drawing area starts on the screen, as `column << 16 | row`.
///
/// Mouse reports are in screen cells, so an inline region (which starts wherever the cursor
/// was) subtracts this to report cells inside the region.
type Origin = Arc<AtomicU32>;

fn pack_origin(area: Rect) -> u32 {
    (u32::from(area.x) << 16) | u32::from(area.y)
}

/// The terminal went away (its window closed, or its connection broke): ask the session to
/// end, as a signal would, instead of drawing to a terminal nobody is looking at.
fn hang_up(sink: &EventSink) {
    sink(Event::new(EventKind::ExitRequested, EventPayload::None));
}

/// What waiting for the terminal found.
enum Wait {
    /// Input may have arrived, or the time ran out.
    Ready,
    /// The terminal was closed from the other side.
    #[cfg_attr(not(unix), allow(dead_code))]
    Closed,
}

/// Wait up to ``timeout`` for the terminal on standard input, and notice when it is closed.
///
/// Reading a closed terminal returns end-of-file forever, and the input library then polls
/// it without end, ignoring its timeout. So the closed state has to be seen here, before the
/// library is asked to read anything.
#[cfg(unix)]
fn wait_for_terminal(timeout: Duration) -> Wait {
    use rustix::event::{PollFd, PollFlags, Timespec, poll};
    use rustix::stdio::stdin;

    let input = stdin();
    let mut descriptors = [PollFd::new(&input, PollFlags::IN)];
    let limit = Timespec {
        tv_sec: 0,
        tv_nsec: timeout.as_nanos() as _,
    };
    match poll(&mut descriptors, Some(&limit)) {
        Ok(count)
            if count > 0
                && descriptors[0]
                    .revents()
                    .intersects(PollFlags::HUP | PollFlags::ERR | PollFlags::NVAL) =>
        {
            Wait::Closed
        }
        _ => Wait::Ready,
    }
}

/// The size of the terminal on standard input in cells, when it can be read.
#[cfg(unix)]
fn terminal_size() -> Option<(u16, u16)> {
    rustix::termios::tcgetwinsize(rustix::stdio::stdin())
        .ok()
        .filter(|size| size.ws_col > 0 && size.ws_row > 0)
        .map(|size| (size.ws_col, size.ws_row))
}

#[cfg(not(unix))]
fn terminal_size() -> Option<(u16, u16)> {
    None
}

#[cfg(not(unix))]
fn wait_for_terminal(timeout: Duration) -> Wait {
    std::thread::sleep(timeout.min(Duration::from_millis(5)));
    Wait::Ready
}

impl InputReader {
    /// Start reading input. `known_size` is the size of the terminal that the session was
    /// opened at: a later size is reported as a resize, also when the window changed before
    /// this thread first ran.
    fn spawn(
        sink: EventSink,
        origin: Origin,
        options: SessionOptions,
        known_size: Option<(u16, u16)>,
    ) -> Self {
        let should_stop = Arc::new(AtomicBool::new(false));
        let flag = Arc::clone(&should_stop);
        let handle = std::thread::Builder::new()
            .name("xnano-input".into())
            .spawn(move || {
                let mut last_size = known_size;
                while !flag.load(Ordering::SeqCst) {
                    if matches!(wait_for_terminal(Duration::from_millis(20)), Wait::Closed) {
                        hang_up(&sink);
                        break;
                    }
                    // A resize is also noticed by looking at the size, so it is never missed
                    // when the signal that announces it was not delivered or not handled.
                    let size = terminal_size();
                    if size != last_size
                        && let Some((columns, rows)) = size
                    {
                        last_size = size;
                        if let Some(event) =
                            from_crossterm(crossterm::event::Event::Resize(columns, rows))
                        {
                            sink(event);
                        }
                    }
                    // The library may hold events it has already read, so drain them all.
                    while matches!(crossterm::event::poll(Duration::ZERO), Ok(true)) {
                        match crossterm::event::read() {
                            Ok(event) => {
                                if let crossterm::event::Event::Resize(columns, rows) = event {
                                    if last_size == Some((columns, rows)) {
                                        continue; // already reported by looking at the size
                                    }
                                    last_size = Some((columns, rows));
                                }
                                if let Some(mut event) = from_crossterm(event) {
                                    if let EventPayload::Mouse(mouse) = &mut event.payload {
                                        let start = origin.load(Ordering::Relaxed);
                                        mouse.column -= (start >> 16) as i32;
                                        mouse.row -= (start & 0xffff) as i32;
                                    }
                                    if should_deliver(&event, &options) {
                                        sink(event);
                                    }
                                }
                            }
                            Err(_) => {
                                hang_up(&sink);
                                return;
                            }
                        }
                    }
                }
            })
            .ok();
        Self {
            should_stop,
            handle,
        }
    }

    fn stop(&mut self) {
        self.should_stop.store(true, Ordering::SeqCst);
        if let Some(handle) = self.handle.take() {
            let _ = handle.join();
        }
    }
}

impl Drop for InputReader {
    fn drop(&mut self) {
        self.stop();
    }
}

/// A fingerprint of the terminal graphics images in a frame.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
struct GraphicsSignature {
    area: (u16, u16, u16, u16),
    anchors: u64,
    cells: u64,
}

fn graphics_signature(grid: &Grid) -> Option<GraphicsSignature> {
    use std::hash::{Hash, Hasher};
    let buffer = grid.buffer();
    let (mut left, mut top, mut right, mut bottom) = (u16::MAX, u16::MAX, 0_u16, 0_u16);
    let mut anchors = std::collections::hash_map::DefaultHasher::new();
    let mut found = false;
    for y in 0..grid.height() {
        for x in 0..grid.width() {
            let Some(cell) = buffer.cell((x, y)) else {
                continue;
            };
            if is_protocol_cell(cell) {
                found = true;
                left = left.min(x);
                top = top.min(y);
                right = right.max(x + 1);
                bottom = bottom.max(y + 1);
                if cell.symbol().starts_with('\x1b') {
                    (x, y, cell.symbol()).hash(&mut anchors);
                }
            }
        }
    }
    if !found {
        return None;
    }
    let mut cells = std::collections::hash_map::DefaultHasher::new();
    for y in top..bottom {
        for x in left..right {
            if let Some(cell) = buffer.cell((x, y)) {
                cell.symbol().hash(&mut cells);
                cell.style().hash(&mut cells);
            }
        }
    }
    Some(GraphicsSignature {
        area: (left, top, right, bottom),
        anchors: anchors.finish(),
        cells: cells.finish(),
    })
}

/// The size assumed for a terminal that cannot report its own.
const FALLBACK_COLUMNS: u16 = 80;
const FALLBACK_ROWS: u16 = 24;

/// The crossterm backend, asking the terminal its questions with output capture lifted.
///
/// Drawing goes to the real terminal through [`TerminalOutput`]. Reading the cursor position
/// is the one thing crossterm writes to standard output itself, so that call is made with
/// standard output pointing at the terminal.
pub struct SessionBackend {
    inner: CrosstermBackend<TerminalOutput>,
}

impl SessionBackend {
    fn new() -> Self {
        Self {
            inner: CrosstermBackend::new(terminal_output()),
        }
    }
}

impl Write for SessionBackend {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        self.inner.write(bytes)
    }

    fn flush(&mut self) -> io::Result<()> {
        Write::flush(&mut self.inner)
    }
}

impl Backend for SessionBackend {
    type Error = io::Error;

    fn draw<'a, I>(&mut self, content: I) -> io::Result<()>
    where
        I: Iterator<Item = (u16, u16, &'a ratatui_core::buffer::Cell)>,
    {
        self.inner.draw(content)
    }

    fn append_lines(&mut self, lines: u16) -> io::Result<()> {
        self.inner.append_lines(lines)
    }

    fn hide_cursor(&mut self) -> io::Result<()> {
        self.inner.hide_cursor()
    }

    fn show_cursor(&mut self) -> io::Result<()> {
        self.inner.show_cursor()
    }

    fn get_cursor_position(&mut self) -> io::Result<Position> {
        let _lifted = lift_capture();
        self.inner.get_cursor_position()
    }

    fn set_cursor_position<P: Into<Position>>(&mut self, position: P) -> io::Result<()> {
        self.inner.set_cursor_position(position)
    }

    fn clear(&mut self) -> io::Result<()> {
        self.inner.clear()
    }

    fn clear_region(&mut self, clear_type: ClearType) -> io::Result<()> {
        self.inner.clear_region(clear_type)
    }

    fn size(&self) -> io::Result<ratatui_core::layout::Size> {
        // A terminal that cannot say how large it is (a pseudo-terminal nobody sized) is
        // still a terminal: draw into the classic 80 by 24 cells.
        Ok(self.inner.size().unwrap_or(ratatui_core::layout::Size::new(
            FALLBACK_COLUMNS,
            FALLBACK_ROWS,
        )))
    }

    fn window_size(&mut self) -> io::Result<WindowSize> {
        Ok(self.inner.window_size().unwrap_or(WindowSize {
            columns_rows: ratatui_core::layout::Size::new(FALLBACK_COLUMNS, FALLBACK_ROWS),
            pixels: ratatui_core::layout::Size::new(0, 0),
        }))
    }

    fn flush(&mut self) -> io::Result<()> {
        Backend::flush(&mut self.inner)
    }
}

/// A live terminal session.
pub struct TerminalSession {
    terminal: Terminal<SessionBackend>,
    options: SessionOptions,
    modes: DeviceModes,
    input: Option<InputReader>,
    #[cfg_attr(not(unix), allow(dead_code))]
    sink: EventSink,
    last_graphics: Option<GraphicsSignature>,
    /// The frame the screen shows, so an identical frame writes nothing.
    last_presented: Option<(ratatui_core::buffer::Buffer, Option<CursorPlacement>)>,
    last_cursor_style: Option<(CursorShape, bool)>,
    last_area: Rect,
    origin: Origin,
    capture: Option<OutputCapture>,
    /// The window size last seen by an inline region whose size the program sets, which is
    /// drawn in a fixed area the session moves itself; `None` while ratatui places the region.
    resized_window: Option<ratatui_core::layout::Size>,
    _panic_guard: PanicGuard,
}

impl TerminalSession {
    /// Take over the terminal.
    pub fn open(
        options: SessionOptions,
        keyboard: Option<&KeyboardInfo>,
        sink: EventSink,
        output_notifier: Option<OutputNotifier>,
    ) -> io::Result<Self> {
        let panic_guard = PanicGuard::install();
        // Declared before the setup guard, so the guard puts the modes back through the real
        // terminal before the capture gives standard output back.
        let capture = if options.should_capture_output {
            OutputCapture::start(output_notifier).ok()
        } else {
            None
        };
        let mut setup = TerminalSetupGuard::default();
        setup.armed = true;
        let mut output = terminal_output();
        if options.raw_mode {
            if let Err(error) = enable_raw_mode() {
                // Nothing was changed yet, so there is nothing to put back, and the reset
                // sequence must not be written to a stream that is not a terminal.
                setup.armed = false;
                return Err(error);
            }
            setup.modes.is_raw_mode_enabled = true;
        }
        let is_inline = options.inline_height.is_some();
        if options.alternate_screen && !is_inline {
            output.execute(EnterAlternateScreen)?;
            IS_ON_ALTERNATE_SCREEN.store(true, Ordering::SeqCst);
            setup.modes.is_alternate_screen_enabled = true;
        }
        // The terminal reports the wheel only while mouse reporting is on, so a wheel without
        // buttons asks for button reporting and the reader drops what was not asked for.
        let mouse_reporting = match (options.mouse, options.scroll) {
            (MouseCapture::Off, true) => MouseCapture::Buttons,
            (mouse, _) => mouse,
        };
        match mouse_reporting {
            MouseCapture::Off => {}
            MouseCapture::Buttons => {
                output.write_all(b"\x1b[?1000h\x1b[?1002h\x1b[?1006h")?;
                setup.modes.is_mouse_capture_enabled = true;
            }
            MouseCapture::Motion => {
                output.write_all(b"\x1b[?1000h\x1b[?1002h\x1b[?1003h\x1b[?1006h")?;
                setup.modes.is_mouse_capture_enabled = true;
            }
        }
        if options.bracketed_paste {
            output.execute(EnableBracketedPaste)?;
            setup.modes.is_bracketed_paste_enabled = true;
        }
        if options.focus_reporting {
            output.execute(EnableFocusChange)?;
            setup.modes.is_focus_reporting_enabled = true;
        }
        if matches!(
            options.keyboard,
            KeyboardMode::Disambiguated | KeyboardMode::ReleaseEvents
        ) && keyboard.is_some_and(|info| info.enhancement == Status::Supported)
        {
            let (flags, names): (KeyboardEnhancementFlags, Vec<&'static str>) =
                match options.keyboard {
                    KeyboardMode::Disambiguated => (
                        KeyboardEnhancementFlags::DISAMBIGUATE_ESCAPE_CODES,
                        vec!["disambiguate"],
                    ),
                    _ => (
                        KeyboardEnhancementFlags::DISAMBIGUATE_ESCAPE_CODES
                            | KeyboardEnhancementFlags::REPORT_EVENT_TYPES
                            | KeyboardEnhancementFlags::REPORT_ALL_KEYS_AS_ESCAPE_CODES,
                        vec!["disambiguate", "event_types", "all_keys"],
                    ),
                };
            output.execute(PushKeyboardEnhancementFlags(flags))?;
            setup.modes.keyboard_features = names;
        }
        output.flush()?;
        let viewport = match options.inline_height {
            Some(height) => Viewport::Inline(height.max(1)),
            None => Viewport::Fullscreen,
        };
        // Read before the terminal measures itself, so no resize falls between the two.
        let known_size = terminal_size();
        let terminal = Terminal::with_options(SessionBackend::new(), RatatuiOptions { viewport })?;
        let modes = std::mem::take(&mut setup.modes);
        setup.armed = false;
        let mut terminal = terminal;
        let origin: Origin = Arc::new(AtomicU32::new(pack_origin(terminal.get_frame().area())));
        let input = Some(InputReader::spawn(
            Arc::clone(&sink),
            Arc::clone(&origin),
            options.clone(),
            known_size,
        ));
        #[cfg(unix)]
        if options.should_handle_exit_signals {
            exit_signals::register(&sink);
        }
        Ok(Self {
            terminal,
            options,
            modes,
            input,
            sink,
            last_graphics: None,
            last_presented: None,
            last_cursor_style: None,
            last_area: Rect::default(),
            origin,
            capture,
            resized_window: None,
            _panic_guard: panic_guard,
        })
    }

    /// Whether standard output and standard error are being held back from the screen.
    pub fn is_output_captured(&self) -> bool {
        self.capture.is_some()
    }

    /// The text written to standard output and standard error since the last call, or
    /// nothing when output is not captured. Text taken here is not printed when the
    /// session ends.
    pub fn take_captured_output(&self) -> String {
        self.capture
            .as_ref()
            .map(OutputCapture::take)
            .unwrap_or_default()
    }

    /// The same text as [`Self::take_captured_output`], in pieces that name their stream.
    pub fn take_captured_pieces(&self) -> Vec<CapturedPiece> {
        self.capture
            .as_ref()
            .map(OutputCapture::take_pieces)
            .unwrap_or_default()
    }

    pub fn modes(&self) -> &DeviceModes {
        &self.modes
    }

    pub fn is_inline(&self) -> bool {
        self.options.inline_height.is_some()
    }

    /// Give an inline region a new size, in place below what the terminal printed before it.
    ///
    /// The region keeps its top row while it fits in the window. When it grows past the
    /// bottom of the window, the window's content scrolls up to make room, as printing would.
    /// Rows the region no longer covers are erased. `width` limits how wide frames are drawn;
    /// `None` draws as wide as the window. From the first call on, the session places the
    /// region itself, in a fixed area that follows window resizes.
    pub fn resize_inline(&mut self, width: Option<u16>, height: u16) -> io::Result<()> {
        if !self.is_inline() {
            return Err(io::Error::other(
                "only an inline region can be resized; a session that takes the whole window \
                 follows the window",
            ));
        }
        let window = self.terminal.size()?;
        let area = self.terminal.get_frame().area();
        let height = height.clamp(1, window.height.max(1));
        let mut top = area.y;
        let old_bottom = area.bottom().min(window.height);
        let backend = self.terminal.backend_mut();
        if top.saturating_add(height) > window.height {
            // Like printing at the bottom of the window: the lines above scroll up.
            let scroll = top.saturating_add(height) - window.height;
            backend.set_cursor_position(Position::new(0, window.height.saturating_sub(1)))?;
            backend.append_lines(scroll)?;
            top = top.saturating_sub(scroll);
        }
        let new_bottom = top.saturating_add(height);
        for row in new_bottom..old_bottom {
            backend.set_cursor_position(Position::new(0, row))?;
            backend.clear_region(ClearType::CurrentLine)?;
        }
        Backend::flush(backend)?;
        let next_area = Rect::new(0, top, window.width, height);
        if self.resized_window.is_none() {
            // A fixed viewport is placed where it is told, without asking the terminal where
            // its cursor is, which input that is being read would otherwise swallow.
            self.terminal = Terminal::with_options(
                SessionBackend::new(),
                RatatuiOptions {
                    viewport: Viewport::Fixed(next_area),
                },
            )?;
        } else {
            self.terminal.resize(next_area)?;
        }
        self.resized_window = Some(window);
        self.options.inline_height = Some(height);
        self.options.inline_width = width;
        self.last_presented = None;
        self.last_graphics = None;
        self.last_area = next_area;
        self.origin.store(pack_origin(next_area), Ordering::Relaxed);
        Ok(())
    }

    /// Follow a window resize for an inline region the session places itself.
    fn follow_window(&mut self) -> io::Result<()> {
        let Some(previous) = self.resized_window else {
            return self.terminal.autoresize();
        };
        let window = self.terminal.size()?;
        if window == previous {
            return Ok(());
        }
        let area = self.terminal.get_frame().area();
        let height = area.height.clamp(1, window.height.max(1));
        // A window that gets shorter than the region pushes its top up, as terminals scroll
        // the lines that no longer fit.
        let top = area.y.min(window.height.saturating_sub(height));
        self.terminal
            .resize(Rect::new(0, top, window.width, height))?;
        self.resized_window = Some(window);
        Ok(())
    }

    /// The size of the area frames are drawn into, following any terminal resize.
    pub fn viewport(&mut self) -> io::Result<Size> {
        self.follow_window()?;
        let area = self.terminal.get_frame().area();
        self.last_area = area;
        self.origin.store(pack_origin(area), Ordering::Relaxed);
        let width = self
            .options
            .inline_width
            .map_or(area.width, |limit| limit.min(area.width).max(1));
        Ok(Size::new(i32::from(width), i32::from(area.height)))
    }

    /// The size of the whole terminal window in cells.
    pub fn window_size(&mut self) -> io::Result<Size> {
        let size = self.terminal.size()?;
        Ok(Size::new(i32::from(size.width), i32::from(size.height)))
    }

    /// Set the window title through the terminal output, bypassing captured stdout.
    pub fn set_title(&mut self, title: &str) -> io::Result<()> {
        self.terminal.backend_mut().queue(SetTitle(title))?;
        Backend::flush(self.terminal.backend_mut())
    }

    /// Show `frame` in one synchronized update, and return whether anything was written.
    ///
    /// A frame identical to the last one, with the cursor in the same place, writes nothing.
    pub fn present(&mut self, frame: &Grid, cursor: Option<CursorPlacement>) -> io::Result<bool> {
        let signature = graphics_signature(frame);
        let needs_full_redraw = match (self.last_graphics, signature) {
            (Some(previous), Some(current)) => {
                previous.area == current.area
                    && previous.anchors == current.anchors
                    && previous.cells != current.cells
            }
            _ => false,
        };
        self.last_graphics = signature;
        if needs_full_redraw {
            self.terminal.clear()?;
        } else if self
            .last_presented
            .as_ref()
            .is_some_and(|(buffer, placement)| buffer == frame.buffer() && *placement == cursor)
        {
            return Ok(false);
        }
        self.terminal.backend_mut().queue(BeginSynchronizedUpdate)?;
        if let Some(CursorPlacement {
            style: Some(style), ..
        }) = cursor
            && self.last_cursor_style != Some(style)
        {
            let (shape, is_blinking) = style;
            self.last_cursor_style = Some(style);
            self.terminal
                .backend_mut()
                .queue(match (shape, is_blinking) {
                    (CursorShape::Block, true) => SetCursorStyle::BlinkingBlock,
                    (CursorShape::Block, false) => SetCursorStyle::SteadyBlock,
                    (CursorShape::Bar, true) => SetCursorStyle::BlinkingBar,
                    (CursorShape::Bar, false) => SetCursorStyle::SteadyBar,
                    (CursorShape::Underline, true) => SetCursorStyle::BlinkingUnderScore,
                    (CursorShape::Underline, false) => SetCursorStyle::SteadyUnderScore,
                })?;
        }
        let result = self.terminal.draw(|terminal_frame| {
            let target = terminal_frame.buffer_mut();
            let source = frame.buffer();
            // The frame always starts at its own origin, but an inline region starts wherever
            // the cursor was, so cells are copied by their position inside each area.
            let origin = target.area.as_position();
            if target.area == source.area {
                target.content.clone_from_slice(&source.content);
            } else {
                let width = target.area.width.min(source.area.width);
                let height = target.area.height.min(source.area.height);
                for row in 0..height {
                    for column in 0..width {
                        if let (Some(from), Some(to)) = (
                            source.cell((source.area.x + column, source.area.y + row)),
                            target.cell_mut((origin.x + column, origin.y + row)),
                        ) {
                            to.clone_from(from);
                        }
                    }
                }
            }
            if let Some(placement) = cursor
                && placement.position.x >= 0
                && placement.position.y >= 0
            {
                terminal_frame.set_cursor_position((
                    origin.x.saturating_add(placement.position.x as u16),
                    origin.y.saturating_add(placement.position.y as u16),
                ));
            }
        });
        let drawn = result.map(|_| ());
        self.terminal.backend_mut().execute(EndSynchronizedUpdate)?;
        self.last_presented = drawn.is_ok().then(|| (frame.buffer().clone(), cursor));
        drawn.map(|()| true)
    }

    pub fn clear(&mut self) -> io::Result<()> {
        self.last_presented = None;
        self.terminal.clear()
    }

    /// Give the terminal back, optionally swallowing late replies from the terminal.
    pub fn close(mut self) {
        if let Some(mut reader) = self.input.take() {
            reader.stop();
        }
        #[cfg(unix)]
        if self.options.should_handle_exit_signals {
            exit_signals::unregister(&self.sink);
        }
        emit_reset_sequences();
        let mut output = terminal_output();
        if self.modes.is_alternate_screen_enabled {
            let _ = output.execute(LeaveAlternateScreen);
            IS_ON_ALTERNATE_SCREEN.store(false, Ordering::SeqCst);
        }
        if self.options.should_clear_on_close && !self.modes.is_alternate_screen_enabled {
            // A transient session leaves nothing behind: erase its area and put the cursor
            // where the area began.
            let _ = self.terminal.clear();
            let _ = Write::flush(self.terminal.backend_mut());
            let _ = output.execute(MoveTo(0, self.last_area.top()));
        } else if self.is_inline() {
            let _ = output.execute(MoveTo(0, self.last_area.bottom()));
        }
        // A closed terminal answers nothing, and reading it never ends.
        if self.options.drain_reports_on_exit
            && !matches!(wait_for_terminal(Duration::ZERO), Wait::Closed)
        {
            let deadline = Instant::now() + self.options.drain_timeout;
            while Instant::now() < deadline
                && !matches!(wait_for_terminal(Duration::ZERO), Wait::Closed)
                && wait_for_input(Duration::from_millis(15))
            {
                let _ = crossterm::event::read();
            }
        }
        if self.modes.is_raw_mode_enabled {
            let _ = disable_raw_mode();
        }
        emit_reset_sequences();
        let _ = output.flush();
        // Where output is captured this closes the copy of the real terminal before the
        // capture ends; elsewhere the output holds nothing to close.
        #[cfg_attr(not(unix), allow(clippy::drop_non_drop))]
        drop(output);
        // The terminal is back to normal, so anything printed during the session can be
        // shown without disturbing a screen.
        if let Some(capture) = self.capture.take() {
            capture.finish();
        }
    }
}

#[cfg(test)]
mod panic_scope_tests {
    use super::{IS_PANIC_GUARDED, guard_panics};

    #[test]
    fn nested_panic_guards_restore_their_parent_state() {
        let result = guard_panics(|| {
            assert!(IS_PANIC_GUARDED.with(std::cell::Cell::get));
            let nested = guard_panics(|| assert!(IS_PANIC_GUARDED.with(std::cell::Cell::get)));
            assert!(nested.is_ok());
            assert!(IS_PANIC_GUARDED.with(std::cell::Cell::get));
        });

        assert!(result.is_ok());
        assert!(!IS_PANIC_GUARDED.with(std::cell::Cell::get));
    }

    #[test]
    fn panic_guard_restores_state_when_body_panics() {
        let result = guard_panics(|| panic!("test panic"));

        assert_eq!(result.unwrap_err(), "test panic");
        assert!(!IS_PANIC_GUARDED.with(std::cell::Cell::get));
    }
}

#[cfg(test)]
mod delivery_tests {
    use super::{KeyboardMode, MouseCapture, SessionOptions, should_deliver};
    use crate::event::{
        Event, EventKind, EventPayload, KeyEvent, KeyKind, KeyModifiers, MouseButton, MouseEvent,
        MouseKind,
    };
    use std::time::Duration;

    fn options(
        mouse: MouseCapture,
        scroll: bool,
        keyboard: KeyboardMode,
        keeps_interrupt_chord: bool,
    ) -> SessionOptions {
        SessionOptions {
            mouse,
            scroll,
            keeps_interrupt_chord,
            bracketed_paste: true,
            focus_reporting: true,
            keyboard,
            capability_timeout: Duration::from_millis(1),
            alternate_screen: true,
            raw_mode: true,
            drain_reports_on_exit: false,
            drain_timeout: Duration::from_millis(1),
            inline_height: None,
            inline_width: None,
            should_handle_exit_signals: false,
            should_clear_on_close: false,
            should_capture_output: false,
        }
    }

    fn key(name: &str, modifiers: KeyModifiers) -> Event {
        Event::new(
            EventKind::Key,
            EventPayload::Key(KeyEvent {
                key: name.to_owned(),
                text: None,
                modifiers,
                kind: KeyKind::Press,
            }),
        )
    }

    fn mouse(kind: MouseKind, scroll_y: i32) -> Event {
        Event::new(
            EventKind::Mouse,
            EventPayload::Mouse(MouseEvent {
                column: 1,
                row: 1,
                kind,
                button: (kind == MouseKind::Press).then_some(MouseButton::Left),
                scroll_x: 0,
                scroll_y,
            }),
        )
    }

    #[test]
    fn keyboard_gate_drops_keys_only_when_off() {
        let on = options(MouseCapture::Off, false, KeyboardMode::Basic, false);
        let off = options(MouseCapture::Off, false, KeyboardMode::Off, false);
        assert!(should_deliver(&key("a", KeyModifiers::default()), &on));
        assert!(!should_deliver(&key("a", KeyModifiers::default()), &off));
    }

    #[test]
    fn interrupt_chord_survives_a_keyboard_that_is_off() {
        let mut chord = KeyModifiers::default();
        chord.insert(KeyModifiers::CONTROL);
        let keeps = options(MouseCapture::Off, false, KeyboardMode::Off, true);
        let drops = options(MouseCapture::Off, false, KeyboardMode::Off, false);
        assert!(should_deliver(&key("c", chord), &keeps));
        assert!(!should_deliver(&key("x", chord), &keeps));
        assert!(!should_deliver(&key("c", KeyModifiers::default()), &keeps));
        assert!(!should_deliver(&key("c", chord), &drops));
    }

    #[test]
    fn mouse_and_scroll_are_separate_gates() {
        let buttons_only = options(MouseCapture::Buttons, false, KeyboardMode::Basic, false);
        let scroll_only = options(MouseCapture::Off, true, KeyboardMode::Basic, false);
        let both = options(MouseCapture::Motion, true, KeyboardMode::Basic, false);
        let neither = options(MouseCapture::Off, false, KeyboardMode::Basic, false);
        for (settings, buttons, wheel) in [
            (&buttons_only, true, false),
            (&scroll_only, false, true),
            (&both, true, true),
            (&neither, false, false),
        ] {
            assert_eq!(
                should_deliver(&mouse(MouseKind::Press, 0), settings),
                buttons
            );
            assert_eq!(
                should_deliver(&mouse(MouseKind::Move, 0), settings),
                buttons
            );
            assert_eq!(
                should_deliver(&mouse(MouseKind::Scroll, -1), settings),
                wheel
            );
        }
    }

    #[test]
    fn other_events_always_pass() {
        let closed = options(MouseCapture::Off, false, KeyboardMode::Off, false);
        for event in [
            Event::new(EventKind::Paste, EventPayload::Paste("text".to_owned())),
            Event::new(EventKind::FocusGained, EventPayload::None),
            Event::new(EventKind::ExitRequested, EventPayload::None),
        ] {
            assert!(should_deliver(&event, &closed));
        }
    }
}
