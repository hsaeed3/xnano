"""Text printed or logged during a live session never reaches the screen."""

from __future__ import annotations

import os
import pathlib
import select
import subprocess
import sys
import textwrap
import time

import pytest

pty = pytest.importorskip('pty')

ENTER_ALTERNATE_SCREEN = '\x1b[?1049h'
LEAVE_ALTERNATE_SCREEN = '\x1b[?1049l'

PREAMBLE = """
import logging
import sys

from xnano_core._xnano_core import Buffer, Runtime

logging.basicConfig(level=logging.INFO)
"""


def run_in_terminal(
    body: str, *, is_unsized: bool = False, error_path: pathlib.Path | None = None
) -> str:
    """
    Run ``body`` in a child process whose standard streams are a pseudo-terminal.

    An unsized terminal reports a window of zero cells and cannot be asked for its size by
    other means. With an ``error_path``, standard error is redirected to that file, as
    ``2> error_path`` does in a shell.
    """
    master, slave = pty.openpty()
    environment = dict(os.environ)
    if is_unsized:
        import fcntl
        import struct
        import termios

        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 0, 0, 0, 0))
        environment['PATH'] = os.devnull
        environment.pop('TERM', None)
    script = PREAMBLE + textwrap.dedent(body)
    errors = (
        slave if error_path is None else os.open(error_path, os.O_WRONLY | os.O_CREAT)
    )
    process = subprocess.Popen(
        [sys.executable, '-c', script],
        stdin=slave,
        stdout=slave,
        stderr=errors,
        close_fds=True,
        env=environment,
    )
    if errors != slave:
        os.close(errors)
    os.close(slave)
    chunks: list[bytes] = []
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        ready, _, _ = select.select([master], [], [], 0.1)
        if ready:
            try:
                data = os.read(master, 65536)
            except OSError:
                break
            if not data:
                break
            chunks.append(data)
        elif process.poll() is not None:
            break
    process.wait(timeout=10)
    os.close(master)
    assert process.returncode == 0, b''.join(chunks).decode('utf-8', 'replace')
    return b''.join(chunks).decode('utf-8', 'replace')


@pytest.mark.skipif(sys.platform == 'win32', reason='output is only captured on Unix')
class TestLiveOutput:
    def test_printed_and_logged_text_waits_until_the_session_ends(self):
        screen = run_in_terminal(
            """
            with Runtime.live() as runtime:
                runtime.mount(Buffer.with_text('hello'), geometry='inherit')
                print('STRAY-PRINT')
                logging.warning('STRAY-LOG')
                sys.stderr.write('STRAY-ERROR\\n')
                runtime.step()
                runtime.step()
            """
        )
        left = screen.rindex(LEAVE_ALTERNATE_SCREEN)
        assert screen.index(ENTER_ALTERNATE_SCREEN) < screen.index('hello') < left
        for stray in ('STRAY-PRINT', 'STRAY-LOG', 'STRAY-ERROR'):
            assert screen.count(stray) == 1, stray
            assert screen.index(stray) > left, f'{stray} was printed inside the session'

    def test_a_terminal_that_cannot_report_its_size_still_opens(self):
        screen = run_in_terminal(
            """
            with Runtime.live() as runtime:
                runtime.mount(Buffer.with_text('hello'), geometry='inherit')
                runtime.step()
            """,
            is_unsized=True,
        )
        assert ENTER_ALTERNATE_SCREEN in screen

    def test_text_printed_before_the_session_is_not_delayed_into_it(self):
        screen = run_in_terminal(
            """
            print('BEFORE', end='')
            with Runtime.live() as runtime:
                runtime.mount(Buffer.with_text('hello'), geometry='inherit')
                runtime.step()
            print('AFTER')
            """
        )
        assert screen.index('BEFORE') < screen.index(ENTER_ALTERNATE_SCREEN)
        assert screen.index('AFTER') > screen.rindex(LEAVE_ALTERNATE_SCREEN)

    def test_taken_output_is_not_printed_again(self):
        screen = run_in_terminal(
            """
            with Runtime.live() as runtime:
                runtime.mount(Buffer.with_text('hello'), geometry='inherit')
                print('TAKEN-LINE')
                sys.stdout.flush()
                taken = ''
                for _ in range(100):
                    taken += runtime.take_captured_output()
                    if 'TAKEN-LINE' in taken:
                        break
                    import time
                    time.sleep(0.02)
                runtime.step()
            print('RESULT', 'TAKEN-LINE' in taken)
            """
        )
        assert 'RESULT True' in screen
        assert screen.count('TAKEN-LINE') == 0

    def test_output_can_be_left_to_reach_the_terminal(self):
        screen = run_in_terminal(
            """
            from xnano_core._xnano_core import TerminalOptions

            options = TerminalOptions(should_capture_output=False)
            with Runtime.live(options=options) as runtime:
                runtime.mount(Buffer.with_text('hello'), geometry='inherit')
                runtime.step()
                print('PASSED-THROUGH')
                sys.stdout.flush()
                assert runtime.take_captured_output() == ''
            """
        )
        assert screen.index('PASSED-THROUGH') < screen.rindex(LEAVE_ALTERNATE_SCREEN)

    def test_output_survives_an_error_that_ends_the_session(self):
        screen = run_in_terminal(
            """
            try:
                with Runtime.live() as runtime:
                    runtime.mount(Buffer.with_text('hello'), geometry='inherit')
                    runtime.step()
                    print('BEFORE-THE-ERROR')
                    raise RuntimeError('boom')
            except RuntimeError:
                print('RECOVERED')
            """
        )
        left = screen.rindex(LEAVE_ALTERNATE_SCREEN)
        assert screen.index('BEFORE-THE-ERROR') > left
        assert screen.index('RECOVERED') > screen.index('BEFORE-THE-ERROR')

    def test_heavy_output_is_kept_and_printed_after_the_session(self):
        screen = run_in_terminal(
            """
            with Runtime.live() as runtime:
                runtime.mount(Buffer.with_text('hello'), geometry='inherit')
                runtime.step()
                for number in range(2000):
                    print(f'LINE-{number:04d}')
                runtime.step()
            """
        )
        left = screen.rindex(LEAVE_ALTERNATE_SCREEN)
        assert screen.index('LINE-0000') > left
        assert screen.index('LINE-1999') > screen.index('LINE-0000')


# Writes go straight to the descriptors, and `take_until` waits for the reader after each
# one, so the order the runtime receives them in is known.
TAKE_PIECES = """
import os
import time

def take_until(runtime, stream, ending):
    taken = []
    for _ in range(250):
        taken += runtime.take_captured_pieces()
        if ''.join(p.text for p in taken if p.stream == stream).endswith(ending):
            return taken
        time.sleep(0.02)
    raise AssertionError(f'{ending!r} did not arrive on {stream}: {taken}')
"""


@pytest.mark.skipif(sys.platform == 'win32', reason='output is only captured on Unix')
class TestCapturedPieces:
    def test_each_piece_can_be_written_back_to_its_own_stream(self, tmp_path):
        errors = tmp_path / 'errors.log'
        screen = run_in_terminal(
            TAKE_PIECES
            + textwrap.dedent(
                """
                with Runtime.live() as runtime:
                    print('TO-OUTPUT', flush=True)
                    pieces = take_until(runtime, 'stdout', 'TO-OUTPUT\\n')
                    print('TO-ERROR', file=sys.stderr, flush=True)
                    pieces += take_until(runtime, 'stderr', 'TO-ERROR\\n')
                    print('UNFINISHED', end='', flush=True)
                    pieces += take_until(runtime, 'stdout', 'UNFINISHED')
                assert [(piece.stream, piece.text) for piece in pieces] == [
                    ('stdout', 'TO-OUTPUT\\n'),
                    ('stderr', 'TO-ERROR\\n'),
                    ('stdout', 'UNFINISHED'),
                ]
                for piece in pieces:
                    getattr(sys, piece.stream).write(piece.text)
                """
            ),
            error_path=errors,
        )
        assert errors.read_text() == 'TO-ERROR\n'
        assert screen.count('TO-OUTPUT') == screen.count('UNFINISHED') == 1
        assert 'TO-ERROR' not in screen

    def test_a_character_split_between_two_takes_is_whole(self):
        run_in_terminal(
            TAKE_PIECES
            + textwrap.dedent(
                """
                euro = '\\u20ac'.encode()
                with Runtime.live() as runtime:
                    os.write(1, b'price ' + euro[:2])
                    assert take_until(runtime, 'stdout', 'price ')[-1].text == 'price '
                    os.write(2, b'warning')
                    take_until(runtime, 'stderr', 'warning')
                    os.write(1, euro[2:] + b'5')
                    pieces = take_until(runtime, 'stdout', '5')
                    assert [(p.stream, p.text) for p in pieces] == [('stdout', '\\u20ac5')]
                """
            )
        )

    def test_text_that_is_not_taken_goes_to_its_own_stream(self, tmp_path):
        errors = tmp_path / 'errors.log'
        screen = run_in_terminal(
            TAKE_PIECES
            + textwrap.dedent(
                """
                with Runtime.live() as runtime:
                    os.write(2, b'TAKEN' + b'\\xe2\\x82')
                    take_until(runtime, 'stderr', 'TAKEN')
                    os.write(2, b'\\xac LEFT-ERROR')
                    os.write(1, b'LEFT-OUTPUT')
                """
            ),
            error_path=errors,
        )
        # The character that was not finished when the text was taken is written whole.
        assert errors.read_bytes() == '\u20ac LEFT-ERROR'.encode()
        assert screen.count('LEFT-OUTPUT') == 1

    def test_both_ways_to_take_output_share_the_same_text(self):
        run_in_terminal(
            TAKE_PIECES
            + textwrap.dedent(
                """
                with Runtime.live() as runtime:
                    os.write(1, b'first')
                    pieces = take_until(runtime, 'stdout', 'first')
                    assert runtime.take_captured_output() == ''
                    os.write(1, b'second')
                    text = ''
                    while text != 'second':
                        text += runtime.take_captured_output()
                    assert runtime.take_captured_pieces() == []
                assert pieces[0] == pieces[0] and pieces[0] != 'first'
                assert repr(pieces[0]) == "CapturedPiece(stream='stdout', text='first')"
                """
            )
        )

    def test_nothing_is_captured_without_a_live_session(self):
        from xnano_core import Runtime

        with Runtime.offscreen(width=4, height=1) as runtime:
            assert runtime.take_captured_pieces() == []
