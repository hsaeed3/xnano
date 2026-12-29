"""
xnano.devices._output

What a canvas has drawn, and the text a canvas on the screen held back.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import xnano_core as _core

if TYPE_CHECKING:
    from xnano.canvas import Canvas

__all__ = ['Output']


class Output:
    r"""
    The last frame a canvas drew, and the text printed while it was on the screen.

    Get it from ``canvas.screen.output``. ``text``, ``ansi``, ``size``, ``revision``,
    ``cursor_position``, ``is_cursor_visible``, ``lines()`` and ``to_cell_grid()`` read the
    last frame that was drawn without drawing a new one. To see a change, draw a frame first
    with ``canvas.clock.step()``, ``canvas.screen.output.render()`` or
    [`Screen.render`][xnano.devices.Screen.render].

    Each of these shorthands reads its own snapshot of the last drawn frame at the moment
    it is called. Code that needs several values from one frame should call
    [`snapshot`][xnano.devices.Output.snapshot] once and read them from the returned frame.

    Every member raises [`TerminalClosedError`][xnano.errors.TerminalClosedError] once the
    canvas is closed.

    Attributes:
        is_captured: Whether a canvas on the screen is holding back what is printed, so it
            cannot corrupt the screen.
        text: The last drawn frame's plain text rows joined by newlines.
        ansi: The last drawn frame as text with styling escape sequences.
        size: The size of the last drawn frame in cells.
        revision: A number that increases with every drawn frame; ``0`` before the first
            one.
        cursor_position: Where the cursor is in the last drawn frame, or ``None`` when no
            cursor is placed.
        is_cursor_visible: Whether the cursor is shown in the last drawn frame.

    Examples:
        ```python
        import xnano

        with xnano.new(width=12, height=2) as canvas:
            canvas.screen.write('hello', x=1, y=1)
            assert canvas.screen.output.revision == 0
            canvas.clock.step()
            assert canvas.screen.output.text == '\n hello'
            assert canvas.screen.output.lines() == ['', ' hello']
            assert canvas.screen.output.size.width == 12
            assert canvas.screen.output.revision == 1
        ```
    """

    def __init__(self, canvas: Canvas[object, object]) -> None:
        """
        Create the output's view of a canvas. Use ``canvas.screen.output`` instead of calling this.

        Args:
            canvas: The canvas whose frames and held-back text this reads.
        """
        self._canvas = canvas

    @property
    def is_captured(self) -> bool:
        """Whether a canvas on the screen is holding back what is printed, so it cannot corrupt the screen."""
        canvas = self._canvas
        canvas._require_open()
        return canvas._host.call(lambda: canvas._runtime.is_output_captured)

    @property
    def text(self) -> str:
        """The last drawn frame's plain text rows joined by newlines."""
        return self.snapshot().text

    @property
    def ansi(self) -> str:
        """The last drawn frame as text with styling escape sequences."""
        return self.snapshot().ansi

    @property
    def size(self) -> _core.Size:
        """The size of the last drawn frame in cells."""
        return self.snapshot().size

    @property
    def revision(self) -> int:
        """A number that increases with every drawn frame; ``0`` before the first one."""
        return self.snapshot().revision

    @property
    def cursor_position(self) -> _core.Point | None:
        """Where the cursor is in the last drawn frame, or ``None`` when no cursor is placed."""
        return self.snapshot().cursor_position

    @property
    def is_cursor_visible(self) -> bool:
        """Whether the cursor is shown in the last drawn frame."""
        return self.snapshot().is_cursor_visible

    def render(self) -> _core.FrameSnapshot:
        """
        Draw a frame now and return it.

        Raises:
            TerminalClosedError: The canvas is closed.
        """
        canvas = self._canvas
        canvas._require_open()
        return canvas._host.call(lambda: canvas._runtime.render())

    def snapshot(self) -> _core.FrameSnapshot:
        """
        Return the last frame that was drawn, without drawing.

        Raises:
            TerminalClosedError: The canvas is closed.
        """
        canvas = self._canvas
        canvas._require_open()
        return canvas._host.call(lambda: canvas._runtime.snapshot())

    def lines(self) -> list[str]:
        """
        Return the plain text rows of the last drawn frame, without drawing.

        Raises:
            TerminalClosedError: The canvas is closed.
        """
        return self.snapshot().lines()

    def to_cell_grid(self) -> bytes:
        """
        Pack the last drawn frame into the cell grid byte format, without drawing.

        Raises:
            TerminalClosedError: The canvas is closed.
        """
        return self.snapshot().to_cell_grid()

    def take_captured(self) -> str:
        """
        Return the text printed or logged since the last call, from a canvas on the screen.

        A canvas on the screen holds back anything written to standard output or standard
        error so it cannot corrupt the screen. Text you do not take is printed when the
        canvas closes. To know which stream each piece of text came from, use
        [`take_captured_pieces`][xnano.devices.Output.take_captured_pieces].
        """
        canvas = self._canvas
        canvas._require_open()
        return canvas._host.call(lambda: canvas._runtime.take_captured_output())

    def take_captured_pieces(self) -> list[_core.CapturedPiece]:
        """
        Return the same text as `take_captured`, in pieces that name their stream.

        Use it to show printed text and errors differently, or to write each piece back to its
        own stream later. The ``stream`` of a piece is ``'stdout'`` for ``print()``, and
        ``'stderr'`` for warnings, errors and the default output of ``logging``. Pieces are in
        the order they arrived, and both methods take from the same text.

        Returns:
            The pieces that arrived since the last call, each with its ``stream`` and ``text``.

        Raises:
            TerminalClosedError: The canvas is closed.

        Examples:
            ```python
            import logging

            import xnano

            with xnano.open() as terminal:
                printed = terminal.write('')
                errors = terminal.write('', y=10, foreground='red')

                @terminal.hook(on='tick', every=0.1)
                def show_messages(context: xnano.Context) -> None:
                    for piece in terminal.screen.output.take_captured_pieces():
                        placement = errors if piece.stream == 'stderr' else printed
                        placement.text += piece.text

                print('ready')
                logging.warning('the disk is almost full')
                terminal.run(stop_on='q')
            ```
        """
        canvas = self._canvas
        canvas._require_open()
        return canvas._host.call(lambda: canvas._runtime.take_captured_pieces())
