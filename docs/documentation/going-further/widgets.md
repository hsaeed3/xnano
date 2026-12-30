---
title: "Widgets"
icon: "lucide/chart-column"
---

# Widgets

A **widget** is ready-made content. You `write()` it like text. All widgets are
in [`xnano.widgets`][xnano.widgets]{data-preview}.

The widgets come from [Ratatui](https://ratatui.rs), a Rust library for terminal
programs. xnano gives them a Python interface. Each section below links to the
original widget. The Ratatui
[widget guide](https://ratatui.rs/concepts/widgets/) explains them further.

## Progress bar: `Gauge`

A `Gauge` is a bar that fills from `0` to `1`.

Ratatui original: [`Gauge`][ratatui-gauge] ([examples][gauge-examples]).

<!-- @code-block name="docs-widget-gauge" type="image" height=3 -->
```python
import xnano
from xnano.widgets import Gauge

with xnano.new(width=40, height=1) as canvas:
    xnano.write(Gauge(0.4, label='40%'), width='100%')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-widget-gauge" -->

![docs-widget-gauge](../../assets/examples/docs-widget-gauge-light.png#only-light)
![docs-widget-gauge](../../assets/examples/docs-widget-gauge-dark.png#only-dark)

<!-- /@code-block-asset -->

## Thin progress bar: `LineGauge`

A `LineGauge` is a gauge that is a thin line.

Ratatui original: [`LineGauge`][ratatui-linegauge] ([examples][gauge-examples]).

<!-- @code-block name="docs-widget-line" type="image" height=3 -->
```python
import xnano
from xnano.widgets import LineGauge

with xnano.new(width=40, height=1) as canvas:
    xnano.write(LineGauge(0.7, label='copy'), width='100%')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-widget-line" -->

![docs-widget-line](../../assets/examples/docs-widget-line-light.png#only-light)
![docs-widget-line](../../assets/examples/docs-widget-line-dark.png#only-dark)

<!-- /@code-block-asset -->

## Small chart: `Sparkline`

A `Sparkline` is a small chart of a list of numbers.

Ratatui original: [`Sparkline`][ratatui-sparkline] ([examples][sparkline-examples]).

<!-- @code-block name="docs-widget-spark" type="image" height=4 -->
```python
import xnano
from xnano.widgets import Sparkline

with xnano.new(width=40, height=3) as canvas:
    xnano.write(Sparkline([1, 3, 2, 6, 4, 8, 5, 9] * 3), width=24, height=3)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-widget-spark" -->

![docs-widget-spark](../../assets/examples/docs-widget-spark-light.png#only-light)
![docs-widget-spark](../../assets/examples/docs-widget-spark-dark.png#only-dark)

<!-- /@code-block-asset -->

## Bar chart: `BarChart`

A `BarChart` draws one bar with a label for each number.

Ratatui original: [`BarChart`][ratatui-barchart], [`Bar`][ratatui-bar] ([examples][barchart-examples]).

<!-- @code-block name="docs-widget-bars" type="image" height=7 -->
```python
import xnano
from xnano.widgets import Bar, BarChart

with xnano.new(width=40, height=6) as canvas:
    days = [Bar(3, label='mon'), Bar(7, label='tue'), Bar(5, label='wed')]
    xnano.write(BarChart(days, bar_width=5), width='100%', height=6)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-widget-bars" -->

![docs-widget-bars](../../assets/examples/docs-widget-bars-light.png#only-light)
![docs-widget-bars](../../assets/examples/docs-widget-bars-dark.png#only-dark)

<!-- /@code-block-asset -->

## Rows and columns: `Table`

A `Table` shows text in rows and columns.

Ratatui original: [`Table`][ratatui-table], [`Row`][ratatui-row],
[`Cell`][ratatui-cell] ([examples][table-examples]).

<!-- @code-block name="docs-widget-table" type="image" height=4 -->
```python
import xnano
from xnano.widgets import Table

with xnano.new(width=40, height=3) as canvas:
    xnano.write(Table([['apple', '3'], ['pear', '5'], ['fig', '2']]), width=20)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-widget-table" -->

![docs-widget-table](../../assets/examples/docs-widget-table-light.png#only-light)
![docs-widget-table](../../assets/examples/docs-widget-table-dark.png#only-dark)

<!-- /@code-block-asset -->

## List with a marked item: `List`

A `List` shows one item on each row. `selected` is the number of the marked item,
from `0`.

Ratatui original: [`List`][ratatui-list] ([examples][list-examples]).

<!-- @code-block name="docs-widget-list" type="image" height=4 -->
```python
import xnano
from xnano.widgets import ItemList

with xnano.new(width=40, height=3) as canvas:
    xnano.write(ItemList(['open', 'save', 'close'], selected=1, highlight_symbol='› '))
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-widget-list" -->

![docs-widget-list](../../assets/examples/docs-widget-list-light.png#only-light)
![docs-widget-list](../../assets/examples/docs-widget-list-dark.png#only-dark)

<!-- /@code-block-asset -->

## Row of tabs: `Tabs`

`Tabs` shows names on one row. `selected` is the number of the marked name, from
`0`.

Ratatui original: [`Tabs`][ratatui-tabs] ([examples][tabs-examples]).

<!-- @code-block name="docs-widget-tabs" type="image" height=3 -->
```python
import xnano
from xnano.styles import Style
from xnano.widgets import Tabs

with xnano.new(width=40, height=1) as canvas:
    tabs = Tabs(
        ['files', 'search', 'help'],
        selected=1,
        highlight_style=Style(reverse=True),
    )
    xnano.write(tabs, width='100%')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-widget-tabs" -->

![docs-widget-tabs](../../assets/examples/docs-widget-tabs-light.png#only-light)
![docs-widget-tabs](../../assets/examples/docs-widget-tabs-dark.png#only-dark)

<!-- /@code-block-asset -->

## Change the value of a widget

When you change a value of a widget, the next frame shows the new value.

<!-- @code-block name="docs-widget-choose" type="gif" height=4
wait 0.8
press down
wait 0.6
press down
wait 0.6
press up
wait 0.8
-->
```python
import xnano
from xnano.widgets import ItemList


with xnano.open(height=4) as terminal:
    menu = ItemList(['tea', 'coffee', 'juice'], selected=0, highlight_symbol='› ')
    placement = terminal.write(menu, height=3)
    terminal.write('↑ ↓ choose · q quit', y='bottom', dim=True)

    @terminal.hook(on='key', keys=['up', 'down'])
    def choose(context: xnano.Context):
        step = 1 if context.keyboard.key == 'down' else -1
        menu.selected = (menu.selected + step) % 3

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-widget-choose" -->

![docs-widget-choose](../../assets/examples/docs-widget-choose-light.gif#only-light)
![docs-widget-choose](../../assets/examples/docs-widget-choose-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Charts, calendars and other widgets

These widgets are also in `xnano.widgets`.

| xnano | Content | Ratatui original |
| --- | --- | --- |
| `Chart` | Line and scatter plots | [`Chart`][ratatui-chart] ([examples][chart-examples]) |
| `ChartAxis` | One axis of a chart | [`Axis`][ratatui-axis] ([examples][chart-examples]) |
| `ChartDataset` | One series of a chart | [`Dataset`][ratatui-dataset] ([examples][chart-examples]) |
| `Calendar` | A month with marked dates | [`Monthly`][ratatui-monthly] ([examples][calendar-examples]) |
| `Scrollbar` | Your position in long content | [`Scrollbar`][ratatui-scrollbar] ([examples][scrollbar-examples]) |
| `Paragraph` | Text that wraps and scrolls | [`Paragraph`][ratatui-paragraph] ([examples][paragraph-examples]) |
| `Block` | A border with a title | [`Block`][ratatui-block] ([examples][block-examples]) |
| `Figure` | Lines, shapes and maps | [`Canvas`][ratatui-canvas] ([examples][canvas-examples]) |

`ItemList` also has `select_next()`, which stops at the last item.

`Widget`, the base class in `xnano.widgets`, is part of xnano and not of Ratatui.

Next: [Dependencies and Async Hooks](dependencies.md).

[ratatui-gauge]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Gauge.html
[ratatui-linegauge]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.LineGauge.html
[ratatui-sparkline]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Sparkline.html
[ratatui-barchart]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.BarChart.html
[ratatui-bar]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Bar.html
[ratatui-table]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Table.html
[ratatui-row]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Row.html
[ratatui-cell]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Cell.html
[ratatui-list]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.List.html
[ratatui-tabs]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Tabs.html
[ratatui-chart]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Chart.html
[ratatui-axis]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Axis.html
[ratatui-dataset]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Dataset.html
[ratatui-monthly]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/calendar/struct.Monthly.html
[ratatui-scrollbar]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Scrollbar.html
[ratatui-paragraph]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Paragraph.html
[ratatui-block]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/struct.Block.html
[ratatui-canvas]: https://docs.rs/ratatui/0.30.0/ratatui/widgets/canvas/struct.Canvas.html
[gauge-examples]: https://ratatui.rs/examples/widgets/gauge/
[sparkline-examples]: https://ratatui.rs/examples/widgets/sparkline/
[barchart-examples]: https://ratatui.rs/examples/widgets/barchart/
[table-examples]: https://ratatui.rs/examples/widgets/table/
[list-examples]: https://ratatui.rs/examples/widgets/list/
[tabs-examples]: https://ratatui.rs/examples/widgets/tabs/
[chart-examples]: https://ratatui.rs/examples/widgets/chart/
[calendar-examples]: https://ratatui.rs/examples/widgets/calendar/
[scrollbar-examples]: https://ratatui.rs/examples/widgets/scrollbar/
[paragraph-examples]: https://ratatui.rs/examples/widgets/paragraph/
[block-examples]: https://ratatui.rs/examples/widgets/block/
[canvas-examples]: https://ratatui.rs/examples/widgets/canvas/

*[frame]: One complete drawing of the screen.
