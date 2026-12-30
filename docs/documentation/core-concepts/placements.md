---
title: "Changing Content"
icon: "lucide/refresh-cw"
---

# Changing Content

`write()` returns a **placement**. A placement is the object that stands for one
piece of content on the canvas. It holds the text, the style, the position and
the size of that content.

Keep the placement in a variable. When you change it, the content changes. On an
open terminal you see the change at once. You do not clear the screen or write
the content again.

```python
import xnano

with xnano.new(width=20, height=1) as canvas:
    label = xnano.write('loading')  # keep the placement
    label.text = 'ready'  # change what you wrote
```

A [hook](input.md) usually makes the change, when a key is pressed or time
passes. The examples on this page make the change immediately, so that the
picture shows the result.

## Change the text of written content

Set `text` to replace the words. The placement becomes wider or narrower to fit
the new text, unless you gave it a size. You can also read `text` back, to decide
what to show next.

<!-- @code-block name="docs-change-text" type="image" height=3 -->
```python
import xnano

with xnano.new(width=40, height=1) as canvas:
    label = xnano.write('loading')
    label.text = 'ready'
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-change-text" -->

![docs-change-text](../../assets/examples/docs-change-text-light.png#only-light)
![docs-change-text](../../assets/examples/docs-change-text-dark.png#only-dark)

<!-- /@code-block-asset -->

## Change the colors of written content

`color.fg` is the color of the text, and `color.bg` is the color behind it. Both
take a color name, a hex string or three numbers. `'reset'` returns to the color
of the terminal.

`bold()`, `dim()`, `italic()`, `underline()` and `reverse()` turn on one text
format each. Give `False` to turn it off, as in `label.bold(False)`.

<!-- @code-block name="docs-change-color" type="image" height=3 -->
```python
import xnano

with xnano.new(width=40, height=1) as canvas:
    label = xnano.write('ready')
    label.color.fg = 'green'
    label.bold()
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-change-color" -->

![docs-change-color](../../assets/examples/docs-change-color-light.png#only-light)
![docs-change-color](../../assets/examples/docs-change-color-dark.png#only-dark)

<!-- /@code-block-asset -->

## Move written content

- `move(columns, rows)` moves content from its current position. A negative number
  moves it left or up.
- `up()`, `down()`, `left()` and `right()` move it in one direction.
- `x` and `y` set an [exact position](writing.md#place-content-at-a-column-and-row){data-preview}.

Use `move()` for steps, such as a game piece that follows the arrow keys. Use
`x` and `y` when you know where the content must go.

<!-- @code-block name="docs-change-move" type="image" height=3 -->
```python
import xnano

with xnano.new(width=40, height=2) as canvas:
    star = xnano.write('*')
    star.move(8, 1)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-change-move" -->

![docs-change-move](../../assets/examples/docs-change-move-light.png#only-light)
![docs-change-move](../../assets/examples/docs-change-move-dark.png#only-dark)

<!-- /@code-block-asset -->

## Hide and show content

`is_visible = False` hides content, and `True` shows it again. The placement stays
on the canvas and keeps its row, so nothing else moves. Use it for content that
comes and goes, such as a warning.

<!-- @code-block name="docs-change-hide" type="image" height=3 -->
```python
import xnano

with xnano.new(width=40, height=2) as canvas:
    secret = xnano.write('secret')
    xnano.write('public')
    secret.is_visible = False
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-change-hide" -->

![docs-change-hide](../../assets/examples/docs-change-hide-light.png#only-light)
![docs-change-hide](../../assets/examples/docs-change-hide-dark.png#only-dark)

<!-- /@code-block-asset -->

## Remove content from the canvas

`remove()` takes content off the canvas. You cannot show it again. Content that
you wrote after it without a position moves up. A second call to `remove()` does
nothing.

<!-- @code-block name="docs-change-remove" type="image" height=3 -->
```python
import xnano

with xnano.new(width=40, height=2) as canvas:
    draft = xnano.write('draft')
    xnano.write('final')
    draft.remove()
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-change-remove" -->

![docs-change-remove](../../assets/examples/docs-change-remove-light.png#only-light)
![docs-change-remove](../../assets/examples/docs-change-remove-dark.png#only-dark)

<!-- /@code-block-asset -->

## Place content next to other content

`write()` returns a placement, and a placement knows where it is. `x`, `y`, `width`
and `height` are numbers of cells, and two more values help you to place content
next to it:

- `right_edge` is the first column after a placement. `right_edge + 1` leaves one
  empty column.
- `bottom_edge` is the first row below a placement.

<!-- @code-block name="docs-change-edge" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    card = xnano.write('card', border='rounded')
    xnano.write('next to it', x=card.right_edge + 1, y=1)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-change-edge" -->

![docs-change-edge](../../assets/examples/docs-change-edge-light.png#only-light)
![docs-change-edge](../../assets/examples/docs-change-edge-dark.png#only-dark)

<!-- /@code-block-asset -->

## Change the size and border of content

You can change `width`, `height`, `border` and `padding` after you write. A
border and padding go around the content, so the placement grows by the cells
that they take.

```python
import xnano

with xnano.new(width=20, height=5) as canvas:
    card = xnano.write('card')
    assert (card.width, card.height) == (4, 1)

    card.border = 'rounded'
    assert (card.width, card.height) == (6, 3)
```

## Write content inside other content

A placement has a `write()` method too. The content goes inside it, and its
position is relative to the placement. When you move the outer placement, the
inner content moves with it.

```python
import xnano

with xnano.new(width=30, height=4) as canvas:
    track = xnano.write('.' * 20)
    marker = track.write('#', x=3, y=0)
    track.move(5, 1)
    print(canvas.render())
```

## Check if two pieces of content overlap

`overlaps()` is `True` when two placements share a cell. `assert` stops the
program if the statement after it is not true. This example prints nothing,
because both statements are true.

```python
import xnano

with xnano.new(width=20, height=3) as canvas:
    ball = xnano.write('o', x=5, y=0)
    floor = xnano.write('_____', x=3, y=2)
    assert not floor.overlaps(ball)
    ball.down(2)
    assert floor.overlaps(ball)
```

Next: [Time and Effects](time.md).

*[canvas]: The grid of cells that a program writes on.
*[cell]: One character position on the screen, with its style.
