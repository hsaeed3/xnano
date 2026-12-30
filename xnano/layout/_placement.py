"""
xnano.layout._placement

A buffer placed on a canvas, with a position and size that are expressions.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

import xnano_core as _core
from xnano_core import EvaluationContext

if TYPE_CHECKING:
    from rich.console import Console as RichConsole
    from rich.console import ConsoleOptions as RichConsoleOptions
    from rich.console import RenderResult as RichRenderResult
    from rich.measure import Measurement as RichMeasurement

    from xnano._runtime._flow import Flow
    from xnano._schema._effects import WritableEffectSpecification
    from xnano.canvas import Canvas
    from xnano.components import _ComponentDriver
    from xnano.devices._screen import Screen

from xnano._internal._attributes import refuse_unknown_keywords
from xnano._internal._axes import (
    axis_expression,
    axis_limits,
    check_cells,
    check_count,
    check_edges,
    check_layer,
    check_point,
    check_size,
    hold_within,
    is_static_expression,
    reads_pointer,
    round_half_away,
)
from xnano._internal._dynamic_operations import DynamicOperation
from xnano._runtime._flow import FLOW_POSITION
from xnano._schema._appearance import ColorValue, Spacing
from xnano._schema._axes import Axis, AxisName, Bound, NumericExpression
from xnano._schema._content import Content
from xnano._schema._generics import DepsT, StateT, WrittenDepsT, WrittenStateT
from xnano._schema._layout import EdgeBehavior
from xnano.art._images import ImageSource, cells_within_limits, image_size
from xnano.effects._properties import WritableEffectProperties
from xnano.effects._registry import apply_effects
from xnano.errors import TerminalClosedError, TerminalError
from xnano.hooks._handles import _Hooked
from xnano.layout._region import Region
from xnano.operations import (
    ContextualOperation,
)
from xnano.state import StateNamespace
from xnano.styles._core_styles import FontValue
from xnano.styles._decoration import Decorated, insets_for
from xnano.styles._look import (
    MOST_CELLS,
    TOP_LEFT,
    Appearance,
    TextAlignment,
    align_offset,
    aligned_text,
    text_lines,
)
from xnano.styles._owners import _TextModifiers
from xnano.themes import Theme, ThemeName, themed_text

__all__ = ['Placement']


class Placement(_Hooked[DepsT, StateT], _TextModifiers):
    """
    A buffer placed on a canvas, with a position and size that are expressions.

    Assign any of ``x``, ``y``, ``width`` and ``height`` an [`Axis`][xnano.layout.Axis]:
    a number, a percentage of the parent, or an expression. Numbers apply at once;
    everything else is evaluated again before every frame, so a placement can follow the
    clock, the canvas's size or another buffer without a callback. A placement written with
    no position follows the one written before it (``'next'``, see
    [`FlowPosition`][xnano.layout.FlowPosition]) until it is given a position of its own;
    assigning ``'next'`` makes it follow again.

    Assigning a range instead (``(0, 20)``) limits the axis rather than setting it.
    For ``x`` and ``y`` the range is how far the placement may travel, so a slider's thumb
    is a placement whose ``x`` is limited to its track; whatever is assigned to it later,
    by a drag hook, is held inside the track.
    For ``width`` and ``height`` it is the smallest and largest size.

    Percentages and ranges only change when something about the canvas does, so they
    cost nothing while it is still. An expression is assumed to change with time, so a
    canvas with one keeps drawing every frame; use a percentage for a layout that only
    follows the size of the canvas.

    An expression can read input that the canvas did not receive yet, such as
    [`PointerPosition`][xnano.expressions.PointerPosition] before the pointer moves. Then
    the placement is not drawn. When each of its axes has a value, it is drawn, and it
    follows the input from then on. Until that time, such an axis reads the value that it
    had before: ``0`` for the position of a new placement, and the size of the content for
    its size. ``is_visible`` keeps the value that you set. A placement that follows the
    pointer does not keep the canvas drawing: the canvas draws a frame when the pointer
    moves.

    Get one from [`Screen.write`][xnano.devices.Screen.write] or nest a child placement inside
    another with [`Placement.write`][xnano.layout.Placement.write].

    Attributes:
        core_buffer: The core buffer that is placed.
        canvas: The canvas the buffer is placed on.
        parent: Symbolic expressions for the parent container's ``width``, ``height`` and ``size``.
        root: Symbolic expressions for the root canvas's ``width``, ``height``, ``size`` and ``time``.
        time: Symbolic expression for elapsed seconds on the canvas clock.
        x: The column of the left edge, relative to the parent.
        y: The row of the top edge, relative to the parent.
        width: The width in cells.
        height: The height in cells.
        right_edge: The first column after the placement, ``x + width``, relative to the parent.
        bottom_edge: The first row below the placement, ``y + height``, relative to the parent.
        layer: Placements with a higher layer are drawn over those with a lower one.
        is_visible: Whether the placement is shown, as you set it.
        text: The text shown, line by line.

    Examples:
        ```python
        import xnano
        from xnano.events import Event
        from xnano.expressions import PointerPosition, parent

        with xnano.new(width=20, height=3) as canvas:
            label = canvas.screen.write('hi')
            label.x = (parent.width - label.width) // 2
            assert label.x == 9

            thumb = canvas.screen.write('#', x=(2, 10))
            thumb.x = 40
            assert thumb.x == 10
            thumb.x = 0
            assert thumb.x == 2

        with xnano.new(width=20, height=3) as canvas:
            marker = canvas.screen.write('+', x=PointerPosition.x, y=PointerPosition.y)
            assert canvas.screen.render().strip() == ''
            canvas.push(Event.mouse_event(column=4, row=1, kind='move'))
            canvas.deliver_events()
            assert (marker.x, marker.y) == (4, 1)
        ```
    """

    # Defaults kept on the class, so that creating a placement sets none of them: a write
    # stays as quick as it can be. Each is set on the placement when it changes.
    # The flow of the container it was written into, and its neighbours in write order.
    _flow: Flow | None = None
    _flow_previous: Placement[object, object] | None = None
    _flow_next: Placement[object, object] | None = None
    _follows_x: bool = False
    _follows_y: bool = False
    _is_flow_participant: bool = False
    # The sizes that were given (the rest follow the content), where text sits in a box
    # larger than it is, and the text of a placement that shows plain text.
    _given_sizes: frozenset[AxisName] = frozenset()
    _alignment: TextAlignment = TOP_LEFT
    _text_value: str | None = None
    _font: _core.Font | None = None
    """The font the placement's text is written in, from ``write(..., font=...)``."""
    _font_source_text: str | None = None
    """The text as it was given, before the font wrote it."""
    # The same text with the styles of its spans, when it was given as styled text.
    _styled_text: _core.StyledText | None = None
    _theme: Theme | None = None
    _is_secondary: bool = False
    # The cells of a region written as a snapshot, drawn where the alignment says.
    _snapshot_cells: _core.Buffer | None = None
    _is_drawing_text: bool = False
    # While a write sets the axes one by one, the content is drawn once, after the last.
    _is_placing: bool = False
    # The axes whose expression did not have a value yet. The placement is not drawn while
    # one of them waits.
    _waiting_axes: frozenset[AxisName] = frozenset()
    # Whether an expression or a range of this placement reads the pointer. While one does,
    # a pointer move draws a frame.
    _reads_pointer: bool = False
    # The axes the parent's size decides, as the buffer has them.
    _parent_measured: tuple[AxisName, ...] = ()
    # Whether this is the placement of a canvas written in here that fits its content.
    _is_fitted_canvas: bool = False
    _removed: bool = False
    _is_text: bool = False
    # Whether the placement draws the look of a box from xnano.box(), whose size includes
    # its border and padding.
    _is_box: bool = False
    _edges: EdgeBehavior | None = None
    # An area that terminal.write uses inside a canvas's block follows that canvas.
    _edges_owner: Canvas[object, object] | None = None
    _wrapped_text: str | _core.StyledText | None = None
    _wrapped_width: int | None = None
    _decorated: Decorated | None = None
    # The picture an image placement shows, which is converted to the size it has.
    _image: ImageSource | None = None
    _is_fitting_image: bool = False
    _has_nested: bool = False
    _state_namespace: StateNamespace | None = None
    _driver: _ComponentDriver | None = None
    # The effects started through ``fx``, made when ``fx`` is first read.
    _writable_effects: WritableEffectProperties | None = None

    def __init__(
        self,
        canvas: Canvas[DepsT, StateT],
        buffer: _core.Buffer,
        parent_buffer: _core.Buffer | None = None,
        parent_owner: Canvas[object, object] | Placement[object, object] | None = None,
    ) -> None:
        """
        Place a buffer on a canvas. Get one from ``canvas.screen.write`` instead of calling this.

        Args:
            canvas: The canvas the buffer is placed on.
            buffer: The buffer that is placed.
            parent_buffer: The parent buffer ``buffer`` is attached to (defaults to
                ``canvas.screen.core_buffer``).
            parent_owner: The placement or canvas that owns ``parent_buffer`` (defaults to
                ``canvas``).
        """
        super().__init__()
        self._canvas = canvas
        self._buffer = buffer
        self._parent_buffer: _core.Buffer = (
            canvas._root if parent_buffer is None else parent_buffer
        )
        self._parent_owner: Canvas[object, object] | Placement[object, object] = cast(
            'Canvas[object, object] | Placement[object, object]',
            canvas if parent_owner is None else parent_owner,
        )
        self._bindings: dict[AxisName, tuple[NumericExpression, bool]] = {}
        self._limits: dict[AxisName, tuple[Bound | None, Bound | None, bool]] = {}
        self._seal()

    @property
    def core_buffer(self) -> _core.Buffer:
        """
        The core buffer of the content, which core operations and widgets draw into.

        A placement with a border, padding or margin around content that is not plain text
        draws that decoration in a buffer of its own; this is the buffer inside it.
        """
        self._flush_look()
        decorated = self._decorated
        return self._buffer if decorated is None else decorated.inner

    @property
    def _content(self) -> _core.Buffer:
        """The buffer that the content and nested placements live in."""
        decorated = self._decorated
        return self._buffer if decorated is None else decorated.inner

    def local(self, point: _core.Point) -> _core.Point:
        """
        Convert a cell of the screen into a cell of this placement.

        Args:
            point: A cell in screen coordinates, such as ``context.mouse.position``.

        Examples:
            ```python
            import xnano
            from xnano_core import Point

            with xnano.new(width=20, height=4) as canvas:
                placement = canvas.screen.write('hi', x=10, y=1)
                assert placement.local(Point(11, 1)) == Point(1, 0)
            ```
        """
        point = check_point(point)
        bounds = self._buffer._absolute_bounds
        return _core.Point(point.x - bounds.x, point.y - bounds.y)

    @property
    def canvas(self) -> Canvas[DepsT, StateT]:
        """The canvas the buffer is placed on."""
        return self._canvas

    @property
    def state(self) -> StateNamespace:
        """
        State that belongs to this placement, read with ``get`` and written with ``set``.

        It is the state of one placement, separate from the canvas's own
        ([`Canvas.state`][xnano.canvas.Canvas.state]) and from that of other placements, and
        it is deleted when the placement is removed. Asking a removed placement for its state
        raises a [`TerminalClosedError`][xnano.errors.TerminalClosedError], so finish with the
        state before calling ``remove``. See [`StateNamespace`][xnano.state.StateNamespace] for the
        path rules.

        Examples:
            ```python
            import xnano

            with xnano.new(width=8, height=1) as canvas:
                first = canvas.screen.write('a')
                second = canvas.screen.write('b')
                first.state.set('clicks', 2)
                assert first.state.get('clicks') == 2
                assert second.state.get('clicks', default=0) == 0
            ```
        """
        if self._removed:
            raise TerminalClosedError(
                'This placement was removed from its canvas, so it no longer has state. Read '
                'state from canvas.state, or from a placement that is still on the canvas.'
            )
        namespace = self._state_namespace
        if namespace is None:
            namespace = self._state_namespace = self._canvas._new_state_namespace(
                'buffers'
            )
        return namespace

    def _require_attached(self) -> None:
        """Raise when the canvas is closed or this placement was removed from it."""
        self._canvas._require_open()
        if self._removed:
            raise TerminalClosedError(
                'This placement was removed from its canvas, so it can no longer change or '
                'hold anything. Write to the canvas again with canvas.screen.write(...) to put '
                'something on it.'
            )

    def _set_axis(self, axis: AxisName, value: Axis) -> None:
        self._require_attached()
        if axis in ('width', 'height') and not isinstance(value, tuple):
            if axis not in self._given_sizes:
                self._given_sizes = frozenset((*self._given_sizes, axis))
        elif axis in ('x', 'y') and (
            isinstance(value, str) or self._alignment is not TOP_LEFT
        ):
            # A number or an expression puts text at the start; only a word changes that.
            self._align_content(axis, value)
        if axis in ('x', 'y'):
            is_following = self._follows_x if axis == 'x' else self._follows_y
            if isinstance(value, str) and value == FLOW_POSITION:
                with self._canvas._lock:
                    self._bindings.pop(axis, None)
                self._refresh_reads_pointer()
                self._set_waiting(axis, is_waiting=False)
                self._measure_by_parent(axis, is_measured=False)
                flow = self._flow
                if flow is None:
                    raise ValueError(
                        f"{axis}='next' places a placement after the one written before it, "
                        f'but this placement is not part of the flow of what it was written '
                        f'into. Give {axis} a number of cells, a percentage or a word.'
                    )
                if not is_following:
                    flow.follow(
                        cast('Placement[object, object]', self), axis, is_following=True
                    )
                return
            if is_following and not isinstance(value, tuple):
                flow = self._flow
                if flow is not None:
                    flow.follow(
                        cast('Placement[object, object]', self), axis, is_following=False
                    )
        if isinstance(value, tuple):
            low, high = axis_limits(value, axis)
            is_time_dependent = any(not is_static_expression(bound) for bound in value)
            with self._canvas._lock:
                previous = self._limits.get(axis)
                if low is None and high is None:
                    self._limits.pop(axis, None)
                else:
                    self._limits[axis] = (low, high, is_time_dependent)
            try:
                self._enforce(axis)
            except ValueError:
                with self._canvas._lock:
                    if previous is None:
                        self._limits.pop(axis, None)
                    else:
                        self._limits[axis] = previous
                raise
            self._canvas._bindings_changed(self)
            return
        converted = axis_expression(value, axis)
        if isinstance(converted, (int, float)):
            check_size(converted, axis, value)
            if axis in self._bindings:
                with self._canvas._lock:
                    self._bindings.pop(axis, None)
                self._refresh_reads_pointer()
            if self._parent_measured:
                self._measure_by_parent(axis, is_measured=False)
            self._assign_within_limits(axis, converted)
            self._set_waiting(axis, is_waiting=False)
            return
        # A word, a percentage or an expression is measured in the parent, so a parent that fits
        # its content places this within the size the rest gives it.
        self._measure_by_parent(axis, is_measured=True)
        is_time_dependent = not is_static_expression(value)
        binding = (converted, is_time_dependent)
        with self._canvas._lock:
            previous = self._bindings.get(axis)
            self._bindings[axis] = binding

        def evaluate() -> None:
            try:
                first = self._buffer.inspect(cast('_core.Expression[float]', converted))
            except _core.RuntimeRequiredError:
                return
            if first is None:
                # The expression reads input that did not arrive, such as the pointer before
                # it moves. The placement is not drawn until the expression has a value.
                self._set_waiting(axis, is_waiting=True)
                return
            self._assign_within_limits(axis, float(first))
            self._set_waiting(axis, is_waiting=False)

        root = self._canvas._canvas
        if root._has_fit():
            # The parent takes the size of its content, so that size is made current first.
            root._fit_now()
        try:
            # The first value is worked out now, on the canvas's loop, so that an expression that
            # cannot be evaluated is reported to the caller instead of stopping the canvas.
            self._canvas._host.call(evaluate)
        except BaseException:
            # An expression that cannot be evaluated is not kept.
            with self._canvas._lock:
                if self._bindings.get(axis) is binding:
                    if previous is None:
                        del self._bindings[axis]
                    else:
                        self._bindings[axis] = previous
            raise
        self._canvas._bindings_changed(self)

    def _refresh_reads_pointer(self) -> None:
        """Note whether an expression or a range of this placement reads the pointer."""
        with self._canvas._lock:
            bounds: list[object] = [
                expression for expression, _ in self._bindings.values()
            ]
            for low, high, _ in self._limits.values():
                bounds.extend((low, high))
        self._reads_pointer = any(reads_pointer(bound) for bound in bounds)

    def _set_waiting(self, axis: AxisName, *, is_waiting: bool) -> None:
        """Say whether an axis waits for a value. The placement is drawn when none waits."""
        if (axis in self._waiting_axes) == is_waiting:
            return
        with self._canvas._lock:
            waiting = self._waiting_axes
            if (axis in waiting) == is_waiting:
                return
            changed: frozenset[AxisName] = frozenset((axis,))
            waiting = waiting | changed if is_waiting else waiting - changed
            self._waiting_axes = waiting
            self._buffer._is_waiting_for_value = bool(waiting)

    def _assign(self, axis: AxisName, value: int) -> None:
        if getattr(self._buffer, axis) != value:
            try:
                setattr(self._buffer, axis, value)
            except OverflowError:
                raise ValueError(
                    f'{axis} is {value}, which is too far from the canvas to be a cell. '
                    f'Pass a number of cells near the canvas, such as {axis}=0.'
                ) from None
            except ValueError:
                if axis not in ('width', 'height'):
                    raise
                raise ValueError(
                    f'{axis} must be a whole number of cells from 0 to {MOST_CELLS}, but the '
                    f'{axis} given works out to {value} cells on this canvas. Pass a size '
                    f"such as {axis}=4 or a share such as {axis}='50%', or leave {axis} out "
                    f'to use the size of the content.'
                ) from None
            driver = self._driver
            if (
                driver is not None
                and axis in ('width', 'height')
                and driver.is_size_followed
            ):
                driver.refresh()
            decorated = self._decorated
            if decorated is not None and axis in ('width', 'height'):
                self._refit_decoration(decorated)
            elif (
                axis in ('width', 'height')
                and self._is_box
                and self._appearance is not None
            ):
                # The cells a resize added take the colors of the box.
                self._apply_content_colors(self._appearance, self._buffer)
                self._canvas._request_frame()
            if axis in ('width', 'height'):
                if axis in self._given_sizes:
                    # A size that follows the content changes with it, and whatever changed
                    # the content draws it; a given size leaves room the content is placed in.
                    self._draw_content()
                # 'center' and 'right' read this size, so they follow it now.
                self._follow_own_size()
            self._geometry_changed(is_width_changed=axis == 'width')

    def _align_content(self, axis: AxisName, value: Axis) -> None:
        """Place text inside a larger box where the word that places the box says."""
        across, down = self._alignment
        word = value.strip().lower() if isinstance(value, str) else None
        if axis == 'x':
            across = (
                'center' if word == 'center' else 'right' if word == 'right' else 'left'
            )
        else:
            down = (
                'center' if word == 'center' else 'bottom' if word == 'bottom' else 'top'
            )
        alignment: TextAlignment = (across, down)
        if alignment != self._alignment:
            self._alignment = alignment
            self._draw_content()

    def _draw_content(self) -> None:
        """Draw text or a snapshot of cells into the box at its size and alignment."""
        if self._is_placing:
            return
        if self._is_text:
            if self._given_sizes or self._has_several_lines():
                self._draw_text()
        elif self._snapshot_cells is not None and self._given_sizes:
            self._draw_snapshot()

    def _has_several_lines(self) -> bool:
        """Whether the text has more than one line, whose shorter lines alignment places."""
        look = self._appearance
        text = self._text_value if look is None else look.text
        return text is not None and '\n' in text

    def _set_natural_size(self, axis: AxisName, cells: int) -> None:
        """Give an axis the size of the content, unless a size was given for it."""
        if axis not in self._given_sizes:
            self._assign_within_limits(axis, cells)

    def _draw_text(self) -> None:
        """Draw the text into the box the placement has now, its lines placed by alignment."""
        if self._is_drawing_text or self._removed:
            return
        self._is_drawing_text = True
        try:
            if self._appearance is not None:
                self._redraw_look()
                return
            value = self._text_value
            if value is None:
                return
            buffer = self._buffer
            width = buffer.width
            across, down = self._alignment
            lines = text_lines(value if self._styled_text is None else self._styled_text)
            top = align_offset(len(lines), buffer.height, down)
            buffer.fill()
            for row, line in enumerate(lines):
                buffer.write(
                    line,
                    x=align_offset(_core.display_width(str(line)), width, across),
                    y=top + row,
                )
        finally:
            self._is_drawing_text = False

    def _draw_snapshot(self) -> None:
        """Draw the cells of a region written as a snapshot where the alignment puts them."""
        cells = self._snapshot_cells
        if cells is None or self._removed or self._decorated is not None:
            return
        buffer = self._buffer
        across, down = self._alignment
        buffer.update(
            _core.Fill(_core.Cell(' ')),
            _core.Paste(
                cells,
                x=align_offset(cells.width, buffer.width, across),
                y=align_offset(cells.height, buffer.height, down),
                mode='replace',
            ),
        )

    def _follow_own_size(self) -> None:
        """Work out again the position expressions that read this placement's own size now."""
        with self._canvas._lock:
            positions = [axis for axis in ('x', 'y') if axis in self._bindings]
        if not positions or self._canvas._is_closed:
            return
        canvas = self._canvas._canvas
        canvas._host.call(lambda: self._apply_bindings(canvas._runtime))

    def _measure_by_parent(self, axis: AxisName, *, is_measured: bool) -> None:
        """Say whether the parent's size decides one axis of this placement."""
        current = self._parent_measured
        if (axis in current) == is_measured:
            return
        measured: tuple[AxisName, ...] = (
            (*current, axis)
            if is_measured
            else tuple(name for name in current if name != axis)
        )
        self._parent_measured = measured
        if not self._is_placing:
            # A write gives the buffer every axis at once, when it has set them all.
            self._buffer.parent_measured_axes = measured

    def _geometry_changed(self, *, is_width_changed: bool = True) -> None:
        """Move what follows this placement in the flow, after it moved or changed size."""
        flow = self._flow
        if flow is not None and self._is_flow_participant:
            flow.changed(cast('Placement[object, object]', self))
        root = self._canvas._canvas
        if root._fitted_placements and not root._is_fitting:
            # A canvas written in here that fits its content may have changed size with it.
            root._fit_now()
        if is_width_changed:
            # The room on each line of what was written inside it changed with its width.
            inner = self._canvas._canvas._flows.get(id(self._content))
            if inner is not None and inner.link_count:
                inner.settle()

    def _clamp(
        self, axis: AxisName, value: float, resolve: Callable[[Bound], float | None]
    ) -> float:
        """Hold a value inside the axis's range, or inside its area with ``edges='stop'``."""
        edge_range = self._edge_range(axis)
        if edge_range is not None:
            return min(max(value, edge_range[0]), edge_range[1])
        limits = self._limits.get(axis)
        if limits is None:
            return value
        low_bound, high_bound, _ = limits
        low = None if low_bound is None else resolve(low_bound)
        high = None if high_bound is None else resolve(high_bound)
        return hold_within(value, low, high, axis)

    def _resolve_offline(self, bound: Bound) -> float | None:
        if isinstance(bound, (int, float)):
            return bound
        if not self._canvas._host.is_on_loop():
            raise _core.RuntimeRequiredError(
                'a bound that is an expression is evaluated by the canvas on its next frame'
            )
        value = self._buffer.inspect(cast('_core.Expression[float]', bound))
        # A bound that reads input that did not arrive limits nothing until the input arrives.
        return None if value is None else float(value)

    def _assign_within_limits(self, axis: AxisName, value: float) -> None:
        """Assign a value now, held inside the range when the range is known now."""
        try:
            value = self._clamp(axis, value, self._resolve_offline)
        except _core.RuntimeRequiredError:
            pass
        self._assign(axis, round_half_away(value))
        if axis in ('width', 'height'):
            self._fit_image(self._resolve_offline)

    def _sizes_itself(self, axis: AxisName) -> bool:
        """Whether the picture of an image placement decides its size on this axis."""
        return (
            self._image is not None
            and axis in ('width', 'height')
            and axis not in self._given_sizes
        )

    def _fit_image(self, resolve: Callable[[Bound], float | None]) -> None:
        """
        Convert the picture of an image placement to the size the placement has.

        A size that was given stays. The picture decides the other one, held inside its range.
        """
        source = self._image
        if source is None or self._is_placing or self._is_fitting_image or self._removed:
            return
        content = self._content
        insets = None if self._decorated is None else self._decorated.insets
        extra_width = 0 if insets is None else insets.horizontal
        extra_height = 0 if insets is None else insets.vertical

        def clamp(axis: AxisName, cells: int) -> int:
            extra = extra_width if axis == 'width' else extra_height
            return self._clamp_picture(axis, cells, extra, resolve)

        columns, rows = cells_within_limits(
            source.picture,
            content.width if 'width' in self._given_sizes else None,
            content.height if 'height' in self._given_sizes else None,
            source.limit,
            clamp,
        )
        self._is_fitting_image = True
        try:
            self._show_picture(source, columns, rows, extra_width, extra_height)
        finally:
            self._is_fitting_image = False

    def _clamp_picture(
        self,
        axis: AxisName,
        cells: int,
        extra: int,
        resolve: Callable[[Bound], float | None],
    ) -> int:
        """Hold a size of a picture inside the range of its placement, which has ``extra``."""
        try:
            held = self._clamp(axis, cells + extra, resolve)
        except _core.RuntimeRequiredError:
            # The canvas works out the range on its next frame.
            return cells
        return max(0, round_half_away(held) - extra)

    def _show_picture(
        self,
        source: ImageSource,
        columns: int | None,
        rows: int | None,
        extra_width: int,
        extra_height: int,
    ) -> None:
        """Convert a picture to a size, give the placement that size and draw it."""
        fitted = None
        if columns == 0 or rows == 0:
            width, height = image_size(source.picture, columns, rows, source.limit)
            source.shown_size = None
        else:
            fitted = source.fit(columns, rows)
            if fitted is None:
                return
            width, height = fitted.columns, fitted.rows
        if 'width' not in self._given_sizes:
            self._assign('width', width + extra_width)
        if 'height' not in self._given_sizes:
            self._assign('height', height + extra_height)
        if fitted is not None:
            source.show(fitted)
            self._canvas._request_frame()

    def _enforce(self, axis: AxisName) -> None:
        """Hold the current value of an axis inside its range."""
        if self._sizes_itself(axis):
            self._fit_image(self._resolve_offline)
            return
        self._assign_within_limits(axis, getattr(self._buffer, axis))

    def _lock_axes(self) -> None:
        """
        Give each axis the number of cells that it has now, for ``lock=True``.

        Raises:
            ValueError: An axis reads input that the canvas did not receive yet.
        """
        axes: tuple[AxisName, ...] = ('x', 'y', 'width', 'height')
        for axis in axes:
            if axis in self._waiting_axes:
                raise TerminalError(
                    f'lock=True keeps the position and size that the content has now. But '
                    f'{axis} reads input that the canvas did not receive yet, such as '
                    f'PointerPosition before the pointer moves, so {axis} has no value now. '
                    f'Remove lock=True to follow the input, or give {axis} a number of cells.',
                    code='validation.value',
                    location=axis,
                    input_value=self._bindings[axis][0],
                )
        if self._image is not None:
            # Both sizes are kept together: fixing one must not make the other follow it.
            self._given_sizes = frozenset((*self._given_sizes, 'width', 'height'))
        for axis in axes:
            self._set_axis(axis, int(getattr(self, axis)))

    def _apply_bindings(self, runtime: _core.Runtime) -> bool:
        """Evaluate every expression on the canvas's loop; return whether any follows time."""
        with self._canvas._lock:
            bindings = dict(self._bindings)
            limits = dict(self._limits)

        def resolve(bound: Bound) -> float | None:
            if isinstance(bound, (int, float)):
                return bound
            return bound.evaluate(EvaluationContext(buffer=self._buffer, runtime=runtime))

        wanted: set[AxisName] = {*bindings, *limits}
        if self.edges == 'stop':
            wanted.update(('x', 'y'))
        # Sizes before positions: 'center' and 'right' place the placement by its size.
        order: tuple[AxisName, ...] = ('width', 'height', 'x', 'y')
        axes: list[AxisName] = [axis for axis in order if axis in wanted]
        is_image_fitted = False
        for axis in axes:
            if axis in ('x', 'y') and not is_image_fitted:
                # 'center' and 'right' read the size, so the picture takes its size first.
                self._fit_image(resolve)
                is_image_fitted = True
            if axis not in bindings and self._sizes_itself(axis):
                # The picture decides this size, and holds it inside its range.
                continue
            if axis in bindings:
                expression, _ = bindings[axis]
                value = expression.evaluate(
                    EvaluationContext(buffer=self._buffer, runtime=runtime)
                )
                if value is None:
                    # Input or state the expression reads has no value at this moment, so the
                    # axis keeps what it had until the expression has one again.
                    continue
            else:
                value = getattr(self._buffer, axis)
            self._assign(axis, round_half_away(self._clamp(axis, value, resolve)))
            if axis in self._waiting_axes:
                self._set_waiting(axis, is_waiting=False)
        if not is_image_fitted:
            self._fit_image(resolve)
        self._refresh_wrap()
        return any(flag for _, flag in bindings.values()) or any(
            flag for _, _, flag in limits.values()
        )

    @property
    def x(self) -> int:
        """
        The column of the left edge, relative to the parent.

        If ``x`` reads input that the canvas did not receive yet, the placement is not
        drawn, and ``x`` is the value that it had before: ``0`` for a new placement.
        """
        self._flush_look()
        return self._buffer.x

    @x.setter
    def x(self, value: Axis) -> None:
        """Set the column from an [`Axis`][xnano.layout.Axis]; a range limits how far it may travel."""
        self._set_axis('x', value)

    @property
    def y(self) -> int:
        """
        The row of the top edge, relative to the parent.

        If ``y`` reads input that the canvas did not receive yet, the placement is not
        drawn, and ``y`` is the value that it had before: ``0`` for a new placement.
        """
        self._flush_look()
        return self._buffer.y

    @y.setter
    def y(self, value: Axis) -> None:
        """Set the row from an [`Axis`][xnano.layout.Axis]; a range limits how far it may travel."""
        self._set_axis('y', value)

    @property
    def width(self) -> int:
        """
        The width in cells.

        If ``width`` reads input that the canvas did not receive yet, the placement is not
        drawn, and ``width`` is the value that it had before: the width of the content
        for a new placement.
        """
        self._flush_look()
        return self._buffer.width

    @width.setter
    def width(self, value: Axis) -> None:
        """Set the width from an [`Axis`][xnano.layout.Axis]; a range limits the smallest and largest size."""
        self._set_axis('width', value)

    @property
    def height(self) -> int:
        """
        The height in cells.

        If ``height`` reads input that the canvas did not receive yet, the placement is not
        drawn, and ``height`` is the value that it had before: the height of the content
        for a new placement.
        """
        self._flush_look()
        return self._buffer.height

    @height.setter
    def height(self, value: Axis) -> None:
        """Set the height from an [`Axis`][xnano.layout.Axis]; a range limits the smallest and largest size."""
        self._set_axis('height', value)

    @property
    def right_edge(self) -> int:
        """
        The first column after the placement: ``x + width``, in cells, relative to the parent.

        Like ``x`` and ``width``, it is a number of cells at the moment you read it. If ``x``
        or ``width`` is an expression, it uses the value that the canvas calculated last.

        Examples:
            ```python
            import xnano

            with xnano.new(width=20, height=2) as canvas:
                label = canvas.screen.write('name', x=2, y=0)
                arrow = canvas.screen.write('→', x=label.right_edge + 1, y=label.y)
                assert (label.right_edge, arrow.x) == (6, 7)
                assert canvas.screen.render().splitlines()[0] == '  name →'
            ```
        """
        self._flush_look()
        buffer = self._buffer
        return buffer.x + buffer.width

    @property
    def bottom_edge(self) -> int:
        """
        The first row below the placement: ``y + height``, in cells, relative to the parent.

        Like ``y`` and ``height``, it is a number of cells at the moment you read it. If ``y``
        or ``height`` is an expression, it uses the value that the canvas calculated last.

        Examples:
            ```python
            import xnano

            with xnano.new(width=20, height=6) as canvas:
                card = canvas.screen.write('card', x=0, y=1, border='plain')
                caption = canvas.screen.write('below', x=0, y=card.bottom_edge)
                assert (card.bottom_edge, caption.y) == (4, 4)
            ```
        """
        self._flush_look()
        buffer = self._buffer
        return buffer.y + buffer.height

    @property
    def layer(self) -> int:
        """Placements with a higher layer are drawn over those with a lower one."""
        return self._buffer.layer

    @layer.setter
    def layer(self, value: int) -> None:
        self._buffer.layer = check_layer(value)

    @property
    def is_visible(self) -> bool:
        """
        Whether the placement is shown. Set it to ``False`` to hide the placement.

        A placement whose position or size reads input that the canvas did not receive yet
        is not drawn. ``is_visible`` keeps the value that you set, and the placement is
        drawn when the input arrives, if ``is_visible`` is ``True``.
        """
        return self._buffer.is_visible

    @is_visible.setter
    def is_visible(self, value: bool) -> None:
        self._buffer.is_visible = value

    @property
    def edges(self) -> EdgeBehavior:
        """
        What this content does at the edges of its area: ``'clip'``, ``'stop'`` or ``'wrap'``.

        Its area is what it is written on: the canvas, the placement around it, or its slot
        on a canvas with a ``'column'`` or ``'row'`` layout. Content written on the outer
        canvas inside the ``with`` block of a canvas created in it lives in that canvas's
        area, and follows that canvas's ``edges``. ``'clip'`` lets it move past an
        edge, where it is not drawn. ``'stop'`` holds it inside the area whenever it moves
        or is assigned a position, so a moved piece stops at the edge; a range given for
        ``x`` or ``y`` takes the place of the area's edges on that axis. ``'wrap'`` continues
        text on the next rows of the area, wrapped again whenever the area's width changes;
        on content that is not text it is the same as ``'clip'``. Assign ``None`` to follow
        what it is written on again: the setting of the placement around it, or the canvas's
        ``edges``.

        Raises:
            ValueError: The value is not ``'clip'``, ``'stop'``, ``'wrap'`` or ``None``.

        Examples:
            ```python
            import xnano

            with xnano.new(width=10, height=3) as canvas:
                ball = canvas.screen.write('o', edges='stop')
                ball.right(50).down(50)
                assert (ball.x, ball.y) == (9, 2)
                note = canvas.screen.write('one two three', x=0, y=0, edges='wrap')
                assert note.text == 'one two three'
                assert canvas.screen.render().splitlines()[:2] == ['one two', 'three']
            ```
        """
        if self._edges is not None:
            return self._edges
        owner = self._edges_owner or self._parent_owner
        # A canvas keeps the edges of its screen; a placement may take its parent's in turn.
        return owner.edges if isinstance(owner, Placement) else owner._edges

    @edges.setter
    def edges(self, value: EdgeBehavior | None) -> None:
        self._require_attached()
        self._edges = None if value is None else check_edges(value)
        self._follow_edges()

    def _take_edges(self, edges: EdgeBehavior | None, content: object) -> None:
        """Keep the edges a write was given, and the text it wrote for wrapping."""
        self._edges = edges
        behavior = self.edges
        if behavior == 'clip':
            return
        if behavior == 'wrap' and self._is_text:
            if isinstance(content, (str, _core.StyledText)):
                self._wrapped_text = content
            elif isinstance(content, (list, tuple)):
                self._wrapped_text = '\n'.join(cast('Sequence[str]', content))
        self._follow_edges()

    def _follow_edges(self) -> None:
        """Apply the edges setting now, and look at the placement before each frame."""
        self._refresh_wrap()
        for axis in ('x', 'y'):
            self._enforce(cast('AxisName', axis))
        if self._needs_frames():
            self._canvas._bindings_changed(self)

    def _needs_frames(self) -> bool:
        """Whether an expression, a range or the edges setting is looked at before each frame."""
        return bool(self._bindings or self._limits) or self.edges in ('stop', 'wrap')

    def _edge_range(self, axis: AxisName) -> tuple[int, int] | None:
        """The positions ``'stop'`` holds ``x`` or ``y`` within, or ``None`` when it does not."""
        if axis not in ('x', 'y') or axis in self._limits or self.edges != 'stop':
            return None
        parent = self._parent_buffer
        if axis == 'x':
            room = parent.width - self._buffer.width
        else:
            room = parent.height - self._buffer.height
        return (0, max(0, room))

    def _refresh_wrap(self) -> None:
        """Wrap text at its area's width, or show the text as written once it no longer wraps."""
        if not self._is_text:
            return
        written = self._wrapped_text
        if self.edges != 'wrap':
            if written is not None:
                self._wrapped_text = None
                self._wrapped_width = None
                self._show_text(written)
            return
        if written is None:
            look = self._appearance
            styled = self._styled_text if look is None else look.styled_text
            written = self.text if styled is None else styled
            self._wrapped_text = written
        width = self._parent_buffer.width
        if width == self._wrapped_width or width <= 0:
            return
        self._wrapped_width = width
        self._show_text(_wrapped(written, width))

    def move(self, x: int = 0, y: int = 0) -> Placement[DepsT, StateT]:
        """
        Move the placement by a number of cells along each axis.

        The move is held inside a range on the axis
        (``x=(0, 39)``), so a slider's thumb stops at the ends of its track. A position that
        is an expression keeps its expression and shifts it. Piping ``xnano.operations.Move`` onto
        the placement is also held inside its ranges.

        Args:
            x: Columns to move right; a negative number moves left.
            y: Rows to move down; a negative number moves up.

        Returns:
            The placement, so calls can chain.

        Raises:
            TypeError: An amount is not a whole number.

        Examples:
            ```python
            import xnano

            with xnano.new(width=20, height=3) as canvas:
                thumb = canvas.screen.write('#', x=(0, 10), y=1)
                thumb.move(x=4, y=-1)
                assert (thumb.x, thumb.y) == (4, 0)
                thumb.right(99)
                assert thumb.x == 10
            ```
        """
        horizontal = check_cells(x, 'x')
        vertical = check_cells(y, 'y')
        self._require_attached()
        steps: tuple[tuple[AxisName, int], ...] = (('x', horizontal), ('y', vertical))
        for axis, step in steps:
            if step == 0:
                continue
            with self._canvas._lock:
                binding = self._bindings.get(axis)
            if binding is None:
                self._set_axis(axis, getattr(self._buffer, axis) + step)
                continue
            # An expression moves only as far as its range or edges let it, so moves past an
            # edge do not pile up and have to be undone before the opposite move shows.
            current = getattr(self._buffer, axis)
            try:
                target = self._clamp(axis, current + step, self._resolve_offline)
            except _core.RuntimeRequiredError:
                target = current + step
            self._set_axis(axis, binding[0] + round_half_away(target - current))
        return self

    def up(self, count: int = 1) -> Placement[DepsT, StateT]:
        """
        Move the placement up by ``count`` rows; see [`move`][xnano.layout.Placement.move].

        Args:
            count: How many rows to move.

        Raises:
            TypeError: ``count`` is not a whole number.
            ValueError: ``count`` is negative.
        """
        return self.move(y=-check_count(count, verb='up', opposite='down'))

    def down(self, count: int = 1) -> Placement[DepsT, StateT]:
        """
        Move the placement down by ``count`` rows; see [`move`][xnano.layout.Placement.move].

        Args:
            count: How many rows to move.

        Raises:
            TypeError: ``count`` is not a whole number.
            ValueError: ``count`` is negative.
        """
        return self.move(y=check_count(count, verb='down', opposite='up'))

    def left(self, count: int = 1) -> Placement[DepsT, StateT]:
        """
        Move the placement left by ``count`` columns; see [`move`][xnano.layout.Placement.move].

        Args:
            count: How many columns to move.

        Raises:
            TypeError: ``count`` is not a whole number.
            ValueError: ``count`` is negative.
        """
        return self.move(x=-check_count(count, verb='left', opposite='right'))

    def right(self, count: int = 1) -> Placement[DepsT, StateT]:
        """
        Move the placement right by ``count`` columns; see [`move`][xnano.layout.Placement.move].

        Args:
            count: How many columns to move.

        Raises:
            TypeError: ``count`` is not a whole number.
            ValueError: ``count`` is negative.
        """
        return self.move(x=check_count(count, verb='right', opposite='left'))

    @property
    def fx(self) -> WritableEffectProperties:
        """
        The visual effects of this placement, one method for each effect.

        ``placement.fx.fade_to(foreground='red')`` starts a fade on the placement at once, from
        a hook or from anywhere else, and ``placement.fx.clear()`` stops what was started here.
        See [`WritableEffectProperties`][xnano.effects.WritableEffectProperties].

        Examples:
            ```python
            import xnano
            from xnano.events import Event

            with xnano.new(width=20, height=1) as canvas:
                content = canvas.screen.write('Press e')

                @canvas.hook(on='key')
                def flash(context: xnano.Context) -> None:
                    if context.keyboard.key == 'e':
                        content.fx.fade_to(foreground='red', duration_milliseconds=200)

                canvas.push(Event.key_press('e'))
                canvas.clock.step()
                assert len(content.fx.active) == 1
            ```
        """
        effects = self._writable_effects
        if effects is None:
            effects = self._writable_effects = WritableEffectProperties(
                cast('Placement[object, object]', self)
            )
        return effects

    @property
    def region(self) -> Region[int]:
        """
        The cells of the content as a [`Region`][xnano.layout.Region]: read and write
        ``placement.region[x, y]``.

        Around text with a border, padding or margin, the region is the area inside them. The
        same holds for a box from [`box`][xnano.box] whose look the placement draws: a box
        with a relative size, a box written with a ``width`` or a ``height``, and a box
        written with a look. A box written as it is, with no size and no look, is a snapshot
        whose border is part of its cells, so the region includes the border.

        Examples:
            ```python
            import xnano

            with xnano.new(width=10, height=3) as canvas:
                label = canvas.screen.write('abc')
                label.region[0, 0] = xnano.Pixel('star')
                assert label.region[0, 0].character == '★'
            ```
        """
        buffer, inset = self._region_buffer()
        return Region(buffer, owner=cast('Placement[object, object]', self), inset=inset)

    def __contains__(self, item: object) -> bool:
        """
        Whether a screen cell or a whole area is inside the cells that the placement takes.

        These cells include the border, the padding and the margin of the placement. Its
        mouse hooks hear the mouse in the same cells. The region of the placement is only the
        area inside the border, padding and margin. For a placement with a border, padding or
        margin, ``item in placement`` and ``item in placement.region`` can give different
        answers. See [`Region`][xnano.layout.Region] for the comparison of areas.

        Args:
            item: A screen cell as a ``(x, y)`` pair of numbers or a
                [`Point`][xnano_core.Point], such as ``context.mouse.position``. It can also be
                an area: a [`Region`][xnano.layout.Region], a placement or a
                [`Screen`][xnano.devices.Screen]. A placement counts as all the cells that it
                takes. Other values are not inside.

        Examples:
            ```python
            import xnano

            with xnano.new(width=20, height=4) as canvas:
                button = canvas.screen.write('ok', x=2, y=1, border='rounded')
                assert (2, 1) in button and (6, 1) not in button
                assert (2, 1) not in button.region
                assert button.region in button
            ```
        """
        return item in self._screen_area()

    def overlaps(
        self,
        other: _core.Point
        | tuple[float, float]
        | Region
        | Placement[Any, Any]
        | Screen[Any, Any],
    ) -> bool:
        """
        Whether the cells that the placement takes and another area share at least one cell.

        These cells include the border, the padding and the margin of the placement, as with
        ``in``. For a placement with a border, padding or margin,
        ``placement.overlaps(other)`` and ``placement.region.overlaps(other)`` can give
        different answers. See [`Region.overlaps`][xnano.layout.Region.overlaps].

        Args:
            other: An area: a [`Region`][xnano.layout.Region], a placement or a
                [`Screen`][xnano.devices.Screen]. A placement counts as all the cells that it
                takes. A screen cell as a ``(x, y)`` pair of numbers or a
                [`Point`][xnano_core.Point] overlaps when it is inside.

        Returns:
            ``True`` when the two share a cell, or when the cell is inside the placement.

        Raises:
            TypeError: ``other`` is not an area or a screen cell.

        Examples:
            ```python
            import xnano

            with xnano.new(width=20, height=6) as canvas:
                basket = canvas.screen.write('[___]', x=5, y=5)
                apple = canvas.screen.write('o', x=7, y=4)
                assert not basket.overlaps(apple)
                apple.down()
                assert basket.overlaps(apple) and apple.overlaps(basket)
                card = canvas.screen.write('card', x=12, y=0, border='plain')
                assert card.overlaps((12, 0)) and not card.region.overlaps((12, 0))
            ```
        """
        return self._screen_area().overlaps(other)

    def _screen_area(self) -> Region[int]:
        """The cells the placement takes on the screen, with its border, padding and margin."""
        self._flush_look()
        return Region(self._buffer, owner=cast('Placement[object, object]', self))

    def _region_buffer(self) -> tuple[_core.Buffer, tuple[int, int, int, int]]:
        """The buffer that ``region`` addresses, drawn up to date, and the cells left out of it."""
        self._flush_look()
        decorated = self._decorated
        if decorated is not None:
            return decorated.inner, (0, 0, 0, 0)
        return self._buffer, self._single_buffer_inset()

    def _region_cell_size(self) -> tuple[int, int]:
        """The width and height of ``region`` in cells, without making the region."""
        buffer, (left, top, right, bottom) = self._region_buffer()
        return (
            max(0, buffer.width - left - right),
            max(0, buffer.height - top - bottom),
        )

    def render(self, *, format: Literal['text', 'ansi'] = 'text') -> str:
        """
        Draw the placement, with its border, padding and nested placements, to a string.

        Args:
            format: ``'text'`` for the characters only, ``'ansi'`` with colors and styles.

        Examples:
            ```python
            import xnano

            with xnano.new(width=10, height=3) as canvas:
                card = canvas.screen.write('hi', border='rounded')
                assert card.render().splitlines() == ['╭──╮', '│hi│', '╰──╯']
            ```
        """
        self._flush_look()
        return self._buffer.render(format=format)

    def __rich_console__(
        self, console: RichConsole, options: RichConsoleOptions
    ) -> RichRenderResult:
        """
        Show the placement in rich and Textual, with its colors and styles.

        Rich shows what [`render`][xnano.layout.Placement.render] draws: the placement
        with its border, padding and nested placements. If a line is longer than the space
        that rich gives it, rich cuts the line. Rich must be installed.
        """
        from rich.text import Text as RichText

        yield RichText.from_ansi(
            self.render(format='ansi'), no_wrap=True, overflow='crop'
        )

    def __rich_measure__(
        self, console: RichConsole, options: RichConsoleOptions
    ) -> RichMeasurement:
        """
        Tell rich the width of what it shows, so that rich keeps it whole when it can.

        A frame of cells cannot wrap, so its smallest and its largest width are the same.
        Rich uses this width to lay out panels, columns and nested tables. In a rich
        ``Table``, add the column with ``no_wrap=True``, so that rich makes the other
        columns narrower before it cuts this one.
        """
        from rich.measure import Measurement as RichMeasurement

        width = self.width
        return RichMeasurement(width, width)

    def _single_buffer_inset(self) -> tuple[int, int, int, int]:
        """The cells of border, padding and margin around the text of a one-buffer placement."""
        look = self._appearance
        if look is None or not self._is_text:
            return (0, 0, 0, 0)
        text = look.text.split('\n')
        insets = insets_for(look, max((len(line) for line in text), default=0), len(text))
        return insets.as_tuple()

    def refresh(self) -> None:
        """
        Draw a placement made from a component again, at the next frame.

        A component is evaluated once, and again only when it read something that changes. When
        something it does not track changes, such as a field of a class-based component or a
        value in ``context.deps``, call this to evaluate it again. A placement that was not made
        from a component has nothing to evaluate, so this does nothing.

        Examples:
            ```python
            import xnano

            @xnano.writable
            def counter(context: xnano.Context) -> str:
                return str(context.deps['count'])

            dependencies = {'count': 0}
            with xnano.new(width=4, height=1, deps=dependencies) as canvas:
                placement = canvas.screen.write(counter)
                dependencies['count'] = 7
                placement.refresh()
                canvas.clock.step()
                assert canvas.screen.render().strip() == '7'
            ```
        """
        driver = self._driver
        if driver is not None:
            driver.refresh()

    @property
    def text(self) -> str:
        r"""
        The text shown, line by line, without styles.

        Assign a string or a [`StyledText`][xnano.styles.StyledText] to change what a text
        placement says. The placement grows or shrinks to fit the text, unless its size was
        set. Styled text is drawn with the styles of its spans, and the colors and modifiers
        of the placement go over them.

        Raises:
            TypeError: The value is not a string or a ``StyledText``.

        Examples:
            ```python
            import xnano
            from xnano.styles import StyledText

            with xnano.new(width=20, height=1) as canvas:
                log = canvas.screen.write('starting')
                log.text = StyledText.from_ansi('\x1b[31merror\x1b[0m: disk full')
                assert log.text == 'error: disk full'
                assert log.width == 16
                assert log.core_buffer[0, 0].foreground == xnano.Color('red')
            ```
        """
        if self._font_source_text is not None:
            return self._font_source_text
        if self._wrapped_text is not None:
            return str(self._wrapped_text)
        self._flush_look()
        if self._appearance is not None and self._is_text:
            return self._appearance.text
        if self._is_text and self._text_value is not None:
            return self._text_value
        return self._content.text

    @text.setter
    def text(self, value: str | _core.StyledText) -> None:
        self._require_attached()
        if not isinstance(value, (str, _core.StyledText)):
            raise TypeError(
                f'text must be a string or a StyledText, but got {value!r}. Pass text such '
                f'as "hello", or styled text such as StyledText.from_ansi(line). Join lines '
                f'with newlines.'
            )
        if self._font is not None:
            if not isinstance(value, str):
                raise TypeError(
                    f'This placement writes its text in the font {self._font.name!r}, so its '
                    f'text must be a string, but got {type(value).__name__}. Pass plain text; '
                    f'the colors of the placement apply to it.'
                )
            self._font_source_text = value
            value = self._font.render(value)
        if self._theme is not None:
            if isinstance(value, str):
                value = _core.StyledText(
                    [_core.TextSpan(value, style=_core.Style(dim=self._is_secondary))]
                )
            if isinstance(value, _core.StyledText):
                value = themed_text(self._theme, value)
        if self._wrapped_text is not None:
            self._wrapped_text = value
            self._wrapped_width = None
            self._refresh_wrap()
            return
        self._show_text(value)

    def _show_text(self, value: str | _core.StyledText) -> None:
        """Draw text in the placement, which grows or shrinks to fit it."""
        styled = value if isinstance(value, _core.StyledText) else None
        plain = str(value)
        if self._appearance is not None:
            self._flush_look()
            if styled is None:
                self._appearance.text = plain
            else:
                self._appearance.styled_text = styled
            self._look_changed()
            self._flush_look()
            return
        self._text_value = plain
        self._styled_text = styled
        lines = plain.split('\n')
        self._set_natural_size('width', max(_core.display_width(line) for line in lines))
        self._set_natural_size('height', len(lines))
        self._draw_text()

    # -- the look ------------------------------------------------------------------------

    @property
    def style(self) -> _core.Style | None:
        """A ready-made style that the colors and modifiers are applied over."""
        look = self._appearance
        return None if look is None else look.style

    @style.setter
    def style(self, value: _core.Style | None) -> None:
        self._ensure_look().style = value
        self._look_changed()

    def _look_text(self) -> str:
        return self._content.text.rstrip('\n')

    def _look_canvas(self) -> Canvas[object, object] | None:
        return cast('Canvas[object, object]', self._canvas)

    def _look_size(self) -> tuple[int, int]:
        look = self._appearance
        if look is not None and self._is_text:
            text = look.text.split('\n')
            return (max((len(line) for line in text), default=0), len(text))
        content = self._content
        return (content.width, content.height)

    def _ensure_look(self) -> Appearance:
        self._require_attached()
        is_new = self._appearance is None
        look = super()._ensure_look()
        if is_new and self._is_text and self._styled_text is not None:
            # The spans keep their styles, and the look goes over them.
            look.styled_text = self._styled_text
        return look

    def _is_decoration_wanted(self, look: Appearance) -> bool:
        """Whether text needs the two-buffer layout: per-side settings or nested content."""
        if look.sides:
            return True
        has_children = self._has_nested or (
            self._decorated is None and bool(self._buffer.children)
        )
        return has_children and self._has_frame(look)

    def _has_frame(self, look: Appearance) -> bool:
        width, height = self._look_size()
        insets = insets_for(look, width, height)
        return bool(insets.horizontal or insets.vertical)

    def _redraw_look(self) -> None:
        """Draw the current look: one buffer for text with a uniform border, else two."""
        was_drawing = self._is_drawing_text
        # Resizing the placement to its look would otherwise draw the text again.
        self._is_drawing_text = True
        try:
            self._draw_look()
        finally:
            self._is_drawing_text = was_drawing

    def _draw_look(self) -> None:
        """Draw the look; see [`_redraw_look`][xnano.layout.Placement._redraw_look]."""
        look = self._appearance
        if look is None or self._removed:
            return
        self._canvas._require_open()
        if self._is_text:
            if not self._is_decoration_wanted(look):
                if self._decorated is not None:
                    self._decorated.demote(copy_cells=False)
                    self._decorated = None
                self._show_appearance()
                return
        elif self._decorated is None and not self._has_frame(look):
            self._apply_content_colors(look, self._buffer)
            self._canvas._request_frame()
            return
        is_wrapped_now = False
        if self._decorated is None:
            if self._is_self_drawn():
                self._wrap_self_drawn_content()
                is_wrapped_now = True
            else:
                self._decorated = Decorated.promote(
                    self._buffer, copy_cells=not self._is_text
                )
        decorated = self._decorated
        assert decorated is not None
        if self._is_text:
            content = look.text_buffer()
            insets = insets_for(look, content.width, content.height)
            outer_width = (
                self._buffer.width
                if 'width' in self._given_sizes
                else content.width + insets.horizontal
            )
            outer_height = (
                self._buffer.height
                if 'height' in self._given_sizes
                else content.height + insets.vertical
            )
            inner_width = max(0, outer_width - insets.horizontal)
            inner_height = max(0, outer_height - insets.vertical)
            if (inner_width, inner_height) != (content.width, content.height) or (
                self._alignment != TOP_LEFT
            ):
                content = aligned_text(
                    look.drawn_text,
                    inner_width,
                    inner_height,
                    style=look.text_style(),
                    alignment=self._alignment,
                )
            decorated.inner.width = inner_width
            decorated.inner.height = inner_height
            decorated.inner.update(
                _core.Fill(_core.Cell(' ')), _core.Paste(content, mode='replace')
            )
            self._buffer.width = outer_width
            self._buffer.height = outer_height
        else:
            inner = decorated.inner
            if self._is_box:
                # The size of a box includes its border and padding, so they take room
                # inside it instead of growing it.
                insets = insets_for(look, self._buffer.width, self._buffer.height)
            else:
                insets = insets_for(look, inner.width, inner.height)
                previous = decorated.insets
                self._buffer.width = max(
                    1, self._buffer.width + insets.horizontal - previous.horizontal
                )
                self._buffer.height = max(
                    1, self._buffer.height + insets.vertical - previous.vertical
                )
                if is_wrapped_now:
                    # The box around a widget must fit in the parent, so the border is not
                    # cut off.
                    parent = self._parent_buffer
                    if 0 < parent.width < self._buffer.width:
                        self._buffer.width = max(insets.horizontal + 1, parent.width)
                    if 0 < parent.height < self._buffer.height:
                        self._buffer.height = max(insets.vertical + 1, parent.height)
            decorated.insets = insets
            decorated.fit_inner()
            self._apply_content_colors(look, inner)
        decorated.repaint(look, insets)
        if (
            not self._is_text
            and not insets.horizontal
            and not insets.vertical
            and not self._is_self_drawn()
        ):
            decorated.demote(copy_cells=True)
            self._decorated = None
        self._canvas._request_frame()
        self._geometry_changed()

    def _is_self_drawn(self) -> bool:
        """Whether the content is a widget or an image, which draws its own cells."""
        content = self._content
        return isinstance(content, _core.Widget) or id(content) in self._canvas._images

    def _wrap_self_drawn_content(self) -> None:
        """
        Put a widget or an image inside a new outer buffer that takes its place.

        The content keeps drawing its own cells as the child of the outer buffer, which
        carries the position, the layer, the visibility and the hooks of the placement.
        """
        content = self._buffer
        parent = self._parent_buffer
        siblings = list(parent.children)
        later = siblings[siblings.index(content) + 1 :] if content in siblings else []
        outer = _core.Buffer(width=content.width, height=content.height)
        outer.x = content.x
        outer.y = content.y
        outer.layer = content.layer
        outer.is_visible = content.is_visible
        outer._is_waiting_for_value = content._is_waiting_for_value
        for buffer in (content, *later):
            parent.detach(buffer)
        content.x = 0
        content.y = 0
        content.layer = 0
        content.is_visible = True
        content._is_waiting_for_value = False
        outer.attach(content, mode='transparent')
        parent.attach(outer, mode='transparent')
        for buffer in later:
            parent.attach(buffer, mode='transparent')
        self._buffer = outer
        self._decorated = Decorated(outer, content)
        for handle in list(self._registrations):
            handle._move_to_buffer(outer)

    def _refit_decoration(self, decorated: Decorated) -> None:
        """The outer size changed: make the content follow and draw the decoration again."""
        look = self._appearance
        if look is None or self._is_text:
            # Text draws its whole box again at the new size; see _draw_text.
            return
        if self._is_box:
            decorated.insets = insets_for(look, self._buffer.width, self._buffer.height)
        if not self._is_text:
            decorated.fit_inner()
            if self._is_box:
                self._apply_content_colors(look, decorated.inner)
        decorated.repaint(look, decorated.insets)

    def _show_appearance(self) -> None:
        """Draw text with a uniform look into the one buffer, resizing the placement to fit."""
        appearance = self._appearance
        if appearance is None:
            return
        self._canvas._require_open()
        drawn = appearance.snapshot()
        self._set_natural_size('width', drawn.width)
        self._set_natural_size('height', drawn.height)
        buffer = self._buffer
        if (buffer.width, buffer.height) != (drawn.width, drawn.height) or (
            self._alignment != TOP_LEFT
        ):
            # A box given a size of its own: the border goes around it and the text sits
            # inside it where the words that place the box say.
            drawn = appearance.snapshot(
                width=buffer.width, height=buffer.height, alignment=self._alignment
            )
        buffer.update(_core.Fill(' '), _core.Paste(drawn, mode='replace'))
        self._canvas._request_frame()

    @refuse_unknown_keywords
    def write(
        self,
        content: Content | Canvas[WrittenDepsT, WrittenStateT] | None = None,
        /,
        *,
        x: Axis = 'next',
        y: Axis = 'next',
        width: Axis | None = None,
        height: Axis | None = None,
        layer: int = 0,
        lock: bool = False,
        edges: EdgeBehavior | None = None,
        effects: Sequence[WritableEffectSpecification] = (),
        style: _core.Style | None = None,
        foreground: ColorValue | None = None,
        background: ColorValue | None = None,
        bold: bool = False,
        dim: bool = False,
        italic: bool = False,
        underline: bool = False,
        blink: bool = False,
        reverse: bool = False,
        hidden: bool = False,
        crossed_out: bool = False,
        font: FontValue | None = None,
        title: str | None = None,
        border: _core.BorderKind | bool | None = None,
        border_style: _core.Style | None = None,
        padding: Spacing | None = None,
        margin: Spacing | None = None,
        theme: ThemeName | None = None,
    ) -> Placement[DepsT, StateT]:
        """
        Add a child placement inside this placement.

        A child placement's ``x``, ``y``, ``width`` and ``height`` are measured relative to
        this placement's buffer, so ``track.write('█', x=(0, track.width - 1), y=0)`` moves
        inside ``track``. Children given no position go on the next line inside this
        placement, as [`Screen.write`][xnano.devices.Screen.write] puts them on a canvas. To change this placement with an operation, a style or an effect, use
        [`update`][xnano.layout.Placement.update].

        A box from [`box`][xnano.box] with a percentage, expression or state reference size is
        measured against this placement and drawn again when it changes size; see
        [`Screen.write`][xnano.devices.Screen.write] for how the look given here applies over
        the look of the box.

        Args:
            content: Child content to place inside this buffer.
            x: Column of the child's left edge, relative to this placement; ``'next'``, the
                default, follows what was written inside it before.
            y: Row of the child's top edge, relative to this placement; ``'next'``, the
                default, is the first row below what was written inside it before.
            width: Width of the child in cells.
            height: Height of the child in cells.
            layer: Layer ordering among siblings.
            lock: Lock dynamic axes to their initial values.
            edges: What the content does at the edges of its area: ``'clip'``, ``'stop'`` or
                ``'wrap'``; see [`Placement.edges`][xnano.layout.Placement.edges]. Left
                out, it follows what it is written on.
            effects: Effects to start on the child, as dictionaries with a ``kind`` key.
            style: Ready-made [`Style`][xnano.styles.Style] for text.
            foreground: Text foreground color.
            background: Text background color.
            bold: Whether text is bold.
            dim: Whether text is dimmed.
            italic: Whether text is italic.
            underline: Whether text is underlined.
            blink: Whether text blinks.
            reverse: Whether foreground and background are swapped.
            hidden: Whether text is hidden.
            crossed_out: Whether text is struck through.
            font: The font to write text in, as a [`Font`][xnano.styles.Font] or the name
                of one, such as ``'small'``. The text takes as many cells as the font is
                large, and keeps its colors and its place. Only text can have a font.
            title: Title for a box around text.
            border: The kind of border for a box around the content, a
                [`BorderKind`][xnano.styles.BorderKind] such as ``'plain'``, ``'rounded'``,
                ``'double'`` or ``'thick'``; ``True`` for ``'plain'`` and ``False`` for none.
            border_style: Style for the box's border.
            padding: Space between the border and the text; see
                [`Screen.write`][xnano.devices.Screen.write].
            margin: Space outside the box, in the same forms.
            theme: The name of a theme for this content, in place of the theme of the canvas;
                see [`ThemeName`][xnano.themes.ThemeName]. A theme gives text, borders and
                widgets its colors, unless they are given their own.
        """
        self._require_attached()
        if isinstance(content, Region):
            content._require_drawable('placement.write()')
            width, height = content._written_size(width, height)
        if edges is not None:
            edges = check_edges(edges)
        look = self._appearance
        if look is not None and self._decorated is None and self._has_frame(look):
            self._has_nested = True
            self._look_changed()
            self._flush_look()
        placement = self._canvas._place_on(
            self._content,
            content,
            parent_owner=cast('Placement[object, object]', self),
            x=x,
            y=y,
            width=width,
            height=height,
            layer=layer,
            lock=lock,
            style=style,
            foreground=foreground,
            background=background,
            bold=bold,
            dim=dim,
            italic=italic,
            underline=underline,
            blink=blink,
            reverse=reverse,
            hidden=hidden,
            crossed_out=crossed_out,
            font=font,
            title=title,
            border=border,
            border_style=border_style,
            padding=padding,
            margin=margin,
            theme=theme,
        )
        if effects:
            apply_effects(cast('Placement[object, object]', placement), effects)
        placement._take_edges(edges, content)
        return placement

    def update(
        self, *operations: _core.Operation | _core.Style
    ) -> Placement[DepsT, StateT]:
        """
        Change this placement's content with operations, styles or effects.

        Args:
            operations: What to apply, in order: an operation, a contextual operation, a style,
                or an effect such as ``Effect.dissolve(duration_milliseconds=500)``.

        Examples:
            ```python
            import xnano
            from xnano.operations import Effect

            with xnano.new(width=20, height=3) as canvas:
                title = canvas.screen.write('Welcome')
                title.update(Effect.dissolve(duration_milliseconds=500))
            ```
        """
        self._require_attached()
        for item in operations:
            if isinstance(item, ContextualOperation):
                cast('ContextualOperation[DepsT, StateT]', item).apply_to(self)
            elif isinstance(item, DynamicOperation):
                item.apply_to(cast('Placement[object, object]', self))
            elif isinstance(item, _core.Style):
                self._buffer.update(_core.ApplyStyle(item))
            else:
                self._buffer.update(item)
                if isinstance(item, (_core.Move, _core.Place)):
                    for axis in ('x', 'y'):
                        if axis in self._limits:
                            self._enforce(axis)
        return self

    def __or__(
        self, operation: _core.Operation | _core.Style
    ) -> Placement[DepsT, StateT]:
        """Apply ``operation`` to this placement and return ``self``."""
        return self.update(operation)

    def __ior__(
        self, operation: _core.Operation | _core.Style
    ) -> Placement[DepsT, StateT]:
        """Apply ``operation`` to this placement in place and return ``self``."""
        return self.update(operation)

    def remove(self) -> None:
        """Take the buffer off the canvas. Removing twice is harmless."""
        if self._removed:
            return
        self._removed = True
        # A look that was waiting to be drawn is dropped with the placement.
        self._look_is_dirty = False
        canvas = self._canvas
        if not canvas._is_closed:
            canvas._look_was_drawn(self)
        inner = canvas._canvas._flows.get(id(self._content))
        if inner is not None:
            # What was written in here goes with it, so its flow ends without moving any of it.
            inner.dissolve()
        with canvas._lock:
            nested = [
                other
                for other in canvas._placements
                if other._parent_owner is self
                or getattr(other._parent_owner, '_parent_placement', None) is self
            ]
        for other in nested:
            other.remove()
        follow = canvas._cursor_follow
        if (
            follow is not None
            and not canvas._is_closed
            and any(follow[0] is buffer for buffer in (self._buffer, self._content))
        ):
            # A cursor that followed this placement has nowhere to be once it is gone.
            canvas._cursor_source.position = None
            canvas._cursor_follow = None
        driver = self._driver
        if driver is not None:
            self._driver = None
            driver.close()
        self._cancel_hooks()
        effects = self._writable_effects
        if effects is not None:
            effects.clear()
        namespace = self._state_namespace
        if namespace is not None:
            self._state_namespace = None
            namespace._remove()
        with self._canvas._lock:
            self._bindings.clear()
            self._limits.clear()
        try:
            self._parent_buffer.detach(self._buffer)
        except ValueError:
            pass
        flow = self._flow
        if flow is not None:
            flow.remove(cast('Placement[object, object]', self))
        if self._is_fitted_canvas:
            self._is_fitted_canvas = False
            fitted = self._canvas._canvas._fitted_placements
            if self in fitted:
                fitted.remove(cast('Placement[object, object]', self))
        self._canvas._release(self)
        with canvas._lock:
            children = [
                child
                for child in canvas._children
                if child._parent_placement is self and not child._is_closed
            ]
        for child in children:
            # A canvas written into this placement is closed with it.
            child.close()

    def __repr__(self) -> str:
        state = 'removed' if self._removed else f'x={self.x}, y={self.y}'
        return f'Placement({state}, width={self.width}, height={self.height})'


def _wrapped(text: str | _core.StyledText, width: int) -> str | _core.StyledText:
    """
    The text with a line break where it wraps at ``width``, and no spaces at line ends.

    Styled text keeps the styles of its spans.
    """
    lines = _core.layout_text(str(text), width=width).lines
    if isinstance(text, str):
        return '\n'.join(line.text.rstrip() for line in lines)
    spans: list[_core.TextSpan] = []
    for index, line in enumerate(lines):
        if index:
            spans.append(_core.TextSpan('\n'))
        start = line.start_offset
        stop = start + len(line.text.rstrip())
        offset = 0
        for span in text.spans:
            end = offset + len(span.text)
            low, high = max(start, offset), min(stop, end)
            if low < high:
                part = span.text[low - offset : high - offset]
                spans.append(_core.TextSpan(part, style=span.style))
            offset = end
    return _core.StyledText(spans)
