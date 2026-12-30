---
title: "Writing Content"
icon: "lucide/pencil-line"
---

# Writing Content

In xnano, to **write** something means to put content on a grid of terminal
**cells**. Each cell can hold one character and its style, such as its color.

## The canvas that you write on

A **canvas** is the grid that you write on. The cells of a canvas are its
**screen**. There are two ways to make a canvas:

| Function | Result | Use |
| --- | --- | --- |
| `xnano.new()` | A canvas in memory | One frame, tests and notebooks |
| `xnano.open()` | A canvas in your window | Programs that react and change |

A canvas in memory shows nothing until you print it. The examples on this page
use one, so that each result stays in your terminal. To run an example, save it
in a file, such as `app.py`, and run `python app.py`.

`width` and `height` set the size of a canvas in cells:

```python
import xnano

canvas = xnano.new(width=20, height=3)
print(canvas.screen.width)
print(canvas.screen.height)
```

## `canvas.write()` and `xnano.write()`

You can call `write()` on a canvas that has a name, or call `xnano.write()`.
Both put the same content in the same place.

<!-- markdownlint-disable MD046 -->

=== "On the canvas"

    ```python
    import xnano

    with xnano.new(width=40, height=1) as canvas:
        canvas.write('Hello, World!')
        print(canvas.render(format='ansi'))
    ```

=== "With xnano.write"

    ```python
    import xnano

    with xnano.new(width=40, height=1) as canvas:
        xnano.write('Hello, World!')
        print(canvas.render(format='ansi'))
    ```

- `canvas.write()` says which canvas gets the content. Use it when a program has
  more than one canvas.
- `xnano.write()` writes on the **active** canvas, which is the canvas of the
  `with` block. Use it in your own functions, so that you do not pass the canvas
  to them.

A canvas that you make inside another `with` block does not become the active
canvas. Write on it by its name.

## Write a line of text

`write()` takes the content first. The simplest content is a string. The string
goes at the top left of an empty canvas, and `print()` of `canvas.render()` shows
the result.

`write()` also accepts a list, a [component](components.md), a
[widget](../going-further/widgets.md), an [image](../going-further/images.md) and
another canvas. The arguments on this page work with all of them.

<!-- @code-block name="docs-writing-text" type="image" height=3 -->
```python
import xnano

with xnano.new(width=40, height=1) as canvas:
    xnano.write('Hello, World!')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-writing-text" -->

![docs-writing-text](../../assets/examples/docs-writing-text-light.png#only-light)
![docs-writing-text](../../assets/examples/docs-writing-text-dark.png#only-dark)

<!-- /@code-block-asset -->

## Write several rows

When you give no position, each `write()` goes on the first row below the content
that you wrote before. Use this for lists, menus and forms, where the order of the
calls is the order on the screen.

<!-- @code-block name="docs-writing-rows" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    xnano.write('bread')
    xnano.write('milk')
    xnano.write('eggs')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-writing-rows" -->

![docs-writing-rows](../../assets/examples/docs-writing-rows-light.png#only-light)
![docs-writing-rows](../../assets/examples/docs-writing-rows-dark.png#only-dark)

<!-- /@code-block-asset -->

A list of strings is one piece of content, with one row for each item. You can
then style and move all the rows together.

<!-- @code-block name="docs-writing-list" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    xnano.write(['red', 'green', 'blue'])
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-writing-list" -->

![docs-writing-list](../../assets/examples/docs-writing-list-light.png#only-light)
![docs-writing-list](../../assets/examples/docs-writing-list-dark.png#only-dark)

<!-- /@code-block-asset -->

## Place content at a column and row

`x` is the column of the left edge of the content, and `y` is the row of its top
edge. Both start at `0`, at the top left of the canvas. In this example, the `@`
has six empty columns before it and one empty row above it.

Content that has its own `y` does not take a row. The next `write()` without a
position ignores it.

<!-- @code-block name="docs-writing-numbers" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    xnano.write('@', x=6, y=1)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-writing-numbers" -->

![docs-writing-numbers](../../assets/examples/docs-writing-numbers-light.png#only-light)
![docs-writing-numbers](../../assets/examples/docs-writing-numbers-dark.png#only-dark)

<!-- /@code-block-asset -->

## Place content with words such as `'center'`

A word places content without arithmetic. `x` takes `'left'`, `'center'` or
`'right'`. `y` takes `'top'`, `'center'` or `'bottom'`. xnano measures the content
and the canvas, so `'right'` puts the last character in the last column.

<!-- @code-block name="docs-writing-words" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    xnano.write('left', x='left', y='top')
    xnano.write('middle', x='center', y='center')
    xnano.write('right', x='right', y='bottom')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-writing-words" -->

![docs-writing-words](../../assets/examples/docs-writing-words-light.png#only-light)
![docs-writing-words](../../assets/examples/docs-writing-words-dark.png#only-dark)

<!-- /@code-block-asset -->

## Place content with a percentage

A percentage is a part of the canvas. `x='25%'` puts the left edge at one quarter
of the width. `width` and `height` take percentages too.

On a canvas from `xnano.open()`, xnano keeps words and percentages. When the size
of the window changes, the content moves with it. A number of cells does not
change.

<!-- @code-block name="docs-writing-percent" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    xnano.write('|', x='25%', y=1)
    xnano.write('|', x='75%', y=1)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-writing-percent" -->

![docs-writing-percent](../../assets/examples/docs-writing-percent-light.png#only-light)
![docs-writing-percent](../../assets/examples/docs-writing-percent-dark.png#only-dark)

<!-- /@code-block-asset -->

## Set the width and height of content

Content is as wide as it needs to be. `width` sets another size, and `height`
does the same for rows. Text that is wider than its `width` is cut off, and the
rest does not show.

<!-- @code-block name="docs-writing-width" type="image" height=3 -->
```python
import xnano

with xnano.new(width=40, height=1) as canvas:
    xnano.write('a very long sentence', width=11)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-writing-width" -->

![docs-writing-width](../../assets/examples/docs-writing-width-light.png#only-light)
![docs-writing-width](../../assets/examples/docs-writing-width-dark.png#only-dark)

<!-- /@code-block-asset -->

## Wrap long text onto more rows

To continue long text on the next row, write a
[`Paragraph`][xnano.widgets.Paragraph]{data-preview} widget with
`should_wrap=True`. Give it a `width` to say where each row ends, and a `height`
for the number of rows.

<!-- @code-block name="docs-writing-wrap" type="image" height=4 -->
```python
import xnano
from xnano.widgets import Paragraph

with xnano.new(width=40, height=3) as canvas:
    words = Paragraph('This sentence goes on to the next row.', should_wrap=True)
    xnano.write(words, width=16, height=3)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-writing-wrap" -->

![docs-writing-wrap](../../assets/examples/docs-writing-wrap-light.png#only-light)
![docs-writing-wrap](../../assets/examples/docs-writing-wrap-dark.png#only-dark)

<!-- /@code-block-asset -->

## Draw a border around content

`border` draws a box around content. Its value is `'plain'`, `'rounded'`,
`'double'` or `'thick'`. The border takes one cell on each side, so content with
a border is two columns wider and two rows taller.

<!-- @code-block name="docs-writing-border" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    xnano.write('hi', border='rounded')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-writing-border" -->

![docs-writing-border](../../assets/examples/docs-writing-border-light.png#only-light)
![docs-writing-border](../../assets/examples/docs-writing-border-dark.png#only-dark)

<!-- /@code-block-asset -->

## Put a title on a border

`title` puts a short name on the top border. If you give a title without a
border, xnano draws a plain border.

<!-- @code-block name="docs-writing-title" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    xnano.write('buy milk', border='rounded', title='note')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-writing-title" -->

![docs-writing-title](../../assets/examples/docs-writing-title-light.png#only-light)
![docs-writing-title](../../assets/examples/docs-writing-title-dark.png#only-dark)

<!-- /@code-block-asset -->

## Add padding inside a border

`padding` adds empty space between the border and the content. A number adds the
same space on each side. A dictionary sets `top`, `right`, `bottom`, `left`,
`horizontal` or `vertical`. A cell is about two times as tall as it is wide, so
two columns for each row look even.

<!-- @code-block name="docs-writing-padding" type="image" height=6 -->
```python
import xnano

with xnano.new(width=40, height=5) as canvas:
    xnano.write('room', border='rounded', padding={'horizontal': 2, 'vertical': 1})
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-writing-padding" -->

![docs-writing-padding](../../assets/examples/docs-writing-padding-light.png#only-light)
![docs-writing-padding](../../assets/examples/docs-writing-padding-dark.png#only-dark)

<!-- /@code-block-asset -->

Next: [Components](components.md).
