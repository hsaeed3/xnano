---
title: "Pixel Art"
icon: "lucide/grid-2x2"
---

# Pixel Art

**Pixel art** is a picture that you write as text, with one character for each
pixel. `xnano.pixel_art()` turns the text into **art**. Art is content: you give
it to `write()`, in the same way as text or a component.

Pixel art needs no extra. To show a PNG or a GIF file, see [Images](images.md).

## Draw a picture from text rows

Give `pixel_art()` the rows of the picture and a **palette**. The palette gives
each character a color.

<!-- @code-block name="docs-pixel-first" type="image" height=5 -->
```python
import xnano

ghost = xnano.pixel_art(
    """
    ..PPPP..
    .PPPPPP.
    PWWPPWWP
    PWKPPWKP
    PPPPPPPP
    PPPPPPPP
    PPPPPPPP
    P.PP.PP.
    """,
    palette='P=#b48ef7 W=white K=black',
)

with xnano.new(width=40, height=4) as canvas:
    xnano.write(ghost)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-pixel-first" -->

![docs-pixel-first](../../assets/examples/docs-pixel-first-light.png#only-light)
![docs-pixel-first](../../assets/examples/docs-pixel-first-dark.png#only-dark)

<!-- /@code-block-asset -->

- A cell holds two pixels, one above the other. The ghost is 8 by 8 pixels, so
  it takes 8 columns and 4 rows.
- Every row must have the same number of characters.
- xnano removes the indentation, and the empty lines above and below the
  picture.
- Rows can also be a list: `['PP', 'PP']`. A picture of one row must be a list.

## Choose the colors with a palette

The palette of `pixel_art()` is a string or a dictionary.

| Palette | Use it when |
| --- | --- |
| `'P=#b48ef7 W=white'` | The colors are names or hex strings. A space separates the entries. |
| `{'P': '#b48ef7', 'W': (255, 255, 255)}` | The colors come from variables, or are three numbers. |

A character that is not in the palette is a transparent pixel. This page uses
`.`, but a space also works.

The same rows with a different palette make a different picture. This
[component](../core-concepts/components.md#give-arguments-to-a-component){data-preview}
takes the
color as an argument:

<!-- @code-block name="docs-pixel-palette" type="image" height=5 -->
```python
import xnano

GHOST = [
    '..PPPP..',
    '.PPPPPP.',
    'PWWPPWWP',
    'PWKPPWKP',
    'PPPPPPPP',
    'PPPPPPPP',
    'PPPPPPPP',
    'P.PP.PP.',
]


@xnano.writable
def ghost(context: xnano.Context, color: str = '#b48ef7'):
    return xnano.pixel_art(GHOST, {'P': color, 'W': 'white', 'K': 'black'})


with xnano.new(width=40, height=4) as canvas:
    xnano.write(ghost, x=0, y=0)
    xnano.write(ghost(color='#f0719b'), x=10, y=0)
    xnano.write(ghost(color='#4fc1e9'), x=20, y=0)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-pixel-palette" -->

![docs-pixel-palette](../../assets/examples/docs-pixel-palette-light.png#only-light)
![docs-pixel-palette](../../assets/examples/docs-pixel-palette-dark.png#only-dark)

<!-- /@code-block-asset -->

## Fill the transparent pixels of art

Transparent pixels of art show the content below it. `background=` fills them with
a color. In this example, both ghosts are on top of a pattern:

<!-- @code-block name="docs-pixel-background" type="image" height=5 -->
```python
import xnano

GHOST = """
..PPPP..
.PPPPPP.
PWWPPWWP
PWKPPWKP
PPPPPPPP
PPPPPPPP
PPPPPPPP
P.PP.PP.
"""
PALETTE = 'P=#b48ef7 W=white K=black'

with xnano.new(width=28, height=4) as canvas:
    xnano.write(['/' * 28] * 4, x=0, y=0, foreground='blue')
    xnano.write(xnano.pixel_art(GHOST, PALETTE), x=4, y=0, layer=1)
    xnano.write(xnano.pixel_art(GHOST, PALETTE, background='#2a2140'), x=16, y=0, layer=1)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-pixel-background" -->

![docs-pixel-background](../../assets/examples/docs-pixel-background-light.png#only-light)
![docs-pixel-background](../../assets/examples/docs-pixel-background-dark.png#only-dark)

<!-- /@code-block-asset -->

A cell shows the content below only when both of its pixels are transparent.
When one of them has a color, the art replaces the character in that cell.

## Place and size pixel art

`x`, `y`, `layer`, `border` and the other arguments of
[`write()`](../core-concepts/writing.md#place-content-at-a-column-and-row){data-preview}
work
with art. They count in cells, not in pixels.

`width` and `height` do not scale the art. They set the size of the area that
shows it. A larger area puts the art in the center, and a smaller area shows a
part of it.

To make art larger, repeat its characters and its rows:

<!-- @code-block name="docs-pixel-scale" type="image" height=9 -->
```python
import xnano

HEART = ['.R.R.', 'RRRRR', 'RRRRR', '.RRR.', '..R..']


def enlarge(rows: list[str], times: int) -> list[str]:
    wide = [''.join(pixel * times for pixel in row) for row in rows]
    return [row for row in wide for _ in range(times)]


with xnano.new(width=40, height=8) as canvas:
    for times, x in ((1, 0), (2, 7), (3, 19)):
        heart = xnano.pixel_art(enlarge(HEART, times), 'R=#e03040')
        xnano.write(heart, x=x, y=0)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-pixel-scale" -->

![docs-pixel-scale](../../assets/examples/docs-pixel-scale-light.png#only-light)
![docs-pixel-scale](../../assets/examples/docs-pixel-scale-dark.png#only-dark)

<!-- /@code-block-asset -->

## Put more pixels in each cell

Two arguments of `pixel_art()` change how many pixels a cell holds.

| Argument | Pixels in a cell | Colors in a cell | Use it for |
| --- | --- | --- | --- |
| `encoding='half_blocks'` (default) | 1 wide, 2 high | 2 | Characters, icons and scenes |
| `encoding='braille'` | 2 wide, 4 high | 1 | Small, detailed shapes and lines |
| `borders=True` | 1 | 1 | Large shapes with a line around each color |

This example calculates the rows of a ring, then draws the same rows in the
three ways:

<!-- @code-block name="docs-pixel-resolution" type="image" height=13 -->
```python
import xnano

SIZE = 12
CENTER = (SIZE - 1) / 2


def pixel(x: int, y: int) -> str:
    distance = ((x - CENTER) ** 2 + (y - CENTER) ** 2) ** 0.5
    return 'O' if 2.5 < distance < 6 else '.'


ring = [''.join(pixel(x, y) for x in range(SIZE)) for y in range(SIZE)]

with xnano.new(width=50, height=12) as canvas:
    xnano.write(xnano.pixel_art(ring, 'O=#f2a541'), x=0, y=0)
    xnano.write(xnano.pixel_art(ring, 'O=#f2a541', encoding='braille'), x=16, y=0)
    xnano.write(xnano.pixel_art(ring, 'O=#f2a541', borders=True), x=26, y=0)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-pixel-resolution" -->

![docs-pixel-resolution](../../assets/examples/docs-pixel-resolution-light.png#only-light)
![docs-pixel-resolution](../../assets/examples/docs-pixel-resolution-dark.png#only-dark)

<!-- /@code-block-asset -->

## Change the pixels of art

`replace()` gives art new rows. The art stays in its position, and the canvas
shows the new pixels on the next frame. To make an animation, replace the rows
at a time interval:

<!-- @code-block name="docs-pixel-animate" type="gif" height=5
wait 3.0
-->
```python
import itertools

import xnano

BODY = """
..PPPP..
.PPPPPP.
PWWPPWWP
PWKPPWKP
PPPPPPPP
PPPPPPPP
PPPPPPPP
"""
PALETTE = 'P=#b48ef7 W=white K=black'
FRAMES = itertools.cycle([BODY + '.PP.PP.P', BODY + 'P.PP.PP.'])

with xnano.open(height=4) as terminal:
    ghost = xnano.pixel_art(next(FRAMES), PALETTE)
    terminal.write(ghost, x=(terminal.clock * 6) % 40)

    @terminal.hook(on='tick', every=0.25)
    def animate():
        ghost.replace(next(FRAMES), PALETTE)

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-pixel-animate" -->

![docs-pixel-animate](../../assets/examples/docs-pixel-animate-light.gif#only-light)
![docs-pixel-animate](../../assets/examples/docs-pixel-animate-dark.gif#only-dark)

<!-- /@code-block-asset -->

If the new rows have a different size, the area on the canvas does not change.
Give `write()` a `width` and a `height` that fit the largest picture.

You can also read art:

| Name | Value |
| --- | --- |
| `art.width`, `art.height` | The size in pixels |
| `art.pixel(x, y)` | The red, green, blue and alpha of one pixel, from `0` to `255`. An alpha of `0` is transparent. |
| `art.pixels` | All pixels as bytes, four for each pixel |
| `art.background` | The background color, or `None`. You can set it. |

## Build a scene from pieces of art

Art can hold other art. Use one large piece of art as the **world**, then
`add()` the smaller pieces to it. Pass `None` instead of rows to make an empty
world of a given size.

<!-- @code-block name="docs-pixel-scene" type="image" height=9 -->
```python
import xnano

MOON = ['.YYY.', 'YYYYY', 'YYYYY', 'YYYYY', '.YYY.']
TREE = ['..G..', '.GGG.', '.GGG.', 'GGGGG', '..B..', '..B..']

world = xnano.pixel_art(None, width=48, height=16, background='#16213e')
world.add(xnano.pixel_art(['#' * 48] * 3, '#=#2c5530'), x=0, y=13)
world.add(xnano.pixel_art(MOON, 'Y=#f6e7a1'), x=38, y=2)

for x in (4, 12, 17):
    tree = xnano.pixel_art(TREE, 'G=#3fa34d B=#8a5a2b')
    world.add(tree, x=x, y=8, layer=1)

with xnano.new(width=48, height=8) as canvas:
    xnano.write(world)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-pixel-scene" -->

![docs-pixel-scene](../../assets/examples/docs-pixel-scene-light.png#only-light)
![docs-pixel-scene](../../assets/examples/docs-pixel-scene-dark.png#only-dark)

<!-- /@code-block-asset -->

In a world, `x` and `y` count in pixels. `add()` returns the art that you gave
it. Change these values at any time, and the world is drawn again:

| Name | Purpose |
| --- | --- |
| `x`, `y` | The position in the world, in pixels |
| `layer` | Art with a higher layer is on top |
| `is_visible` | `False` hides the art |
| `anchor` | The pixel of the art that is at `x` and `y`. The default, `(0, 0)`, is the top left pixel. |
| `remove()` | Takes the art out of the world |

Each piece of art can be in one world only. For three trees, make three pieces
of art. `world.children` lists the art in a world.

## Move art in a scene

`move(x, y)` moves art in its world, in pixels. `up()`, `down()`, `left()` and
`right()` move it in one direction.

Art stops at the edge of the world. It also stops at art that you added with
`is_solid=True`. Use this for walls and floors in a game.

<!-- @code-block name="docs-pixel-move" type="gif" height=7
wait 0.6
press right right right right right right right right right right right right
wait 0.4
press down down down down down
wait 0.3
press right right right right right right right right right right
wait 0.8
-->
```python
import xnano

world = xnano.pixel_art(None, width=40, height=12, background='#16213e')
wall = xnano.pixel_art(['##'] * 7, '#=#7a869a')
world.add(wall, x=14, y=0, is_solid=True)
hero = world.add(xnano.pixel_art(['RR', 'RR'], 'R=#f0719b'), x=3, y=3, anchor=(1, 1))

with xnano.open(height=7) as terminal:
    terminal.write(world, x=0, y=0)
    terminal.write('arrows move · q quit', y='bottom', dim=True)

    @terminal.hook(on='key')
    def walk(context: xnano.Context):
        columns, rows = context.keyboard.direction()
        hero.move(columns, rows)

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-pixel-move" -->

![docs-pixel-move](../../assets/examples/docs-pixel-move-light.gif#only-light)
![docs-pixel-move](../../assets/examples/docs-pixel-move-dark.gif#only-dark)

<!-- /@code-block-asset -->

- Only the anchor pixel can hit a wall. For a person, set the anchor to the
  feet.
- `move()` returns how far the art went, for example `(1.0, 0.0)`. When
  something blocks the art, the value is `0.0`.
- `world.is_solid(x, y)` tells you if a pixel blocks movement.
- `world.solid_map` is a second way to block pixels. It takes one byte for each
  pixel, row after row. A byte that is not `0` is solid.

!!! note "Two kinds of movement"
    `hero.move()` counts pixels in the world. `placement.move()` moves the whole
    picture on the canvas, and counts cells.

## Follow art with a camera

A world can be larger than the screen. Its **camera** sets which part you see.
Give `write()` a size for the visible area, and call `camera.follow()` to keep
one piece of art in the center.

<!-- @code-block name="docs-pixel-camera" type="gif" height=6
wait 4.0
-->
```python
import xnano

TREE = ['..G..', '.GGG.', '.GGG.', 'GGGGG', '..B..', '..B..']

world = xnano.pixel_art(None, width=200, height=10, background='#16213e')
world.add(xnano.pixel_art(['#' * 200] * 2, '#=#2c5530'), y=8)
for x in range(4, 200, 13):
    world.add(xnano.pixel_art(TREE, 'G=#3fa34d B=#8a5a2b'), x=x, y=3)

hero = world.add(xnano.pixel_art(['RR', 'RR'], 'R=#f0719b'), x=20, y=6, layer=1)
world.camera.follow(hero)

with xnano.open(height=5) as terminal:
    terminal.write(world, width=40, height=5)

    @terminal.hook(on='tick', every=0.05)
    def run():
        hero.right()

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-pixel-camera" -->

![docs-pixel-camera](../../assets/examples/docs-pixel-camera-light.gif#only-light)
![docs-pixel-camera](../../assets/examples/docs-pixel-camera-dark.gif#only-dark)

<!-- /@code-block-asset -->

The camera stops at the edges of the world. To move it yourself, set
`world.camera.x` and `world.camera.y`, in pixels. They have an effect only when
the camera does not follow art. `camera.follow(None)` stops following.

`world.world_for_cell(x, y)` changes a cell of the visible area into a pixel of
the world. Use it to find the pixel below the mouse.

## Draw single pixels with a region

Use a **region** when a program calculates the picture, or when a person draws
it. A region is a rectangle of cells that you can change one by one. Its
`half_blocks` view counts in pixels, and its `braille` view counts in dots.

`xnano.box()` makes an empty region. `shade()` calls your function for each
pixel. The function returns a color, or `None` to leave the pixel empty.

<!-- @code-block name="docs-pixel-shade" type="image" height=5 -->
```python
import math

import xnano

sky = xnano.box(24, 4)
sky.half_blocks.shade(lambda x, y: (40 + x * 8, 60, 220 - y * 18))

wave = xnano.box(24, 4)
for x in range(48):
    wave.braille[x, round(7.5 + 7 * math.sin(x / 5))] = xnano.Color('green')

with xnano.new(width=52, height=4) as canvas:
    xnano.write(sky, x=0, y=0)
    xnano.write(wave, x=28, y=0)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-pixel-shade" -->

![docs-pixel-shade](../../assets/examples/docs-pixel-shade-light.png#only-light)
![docs-pixel-shade](../../assets/examples/docs-pixel-shade-dark.png#only-dark)

<!-- /@code-block-asset -->

| Code | Result |
| --- | --- |
| `pixels[3, 1] = xnano.Color('red')` | Colors one pixel |
| `pixels[0:4, 0:2] = (255, 0, 0)` | Colors a rectangle |
| `pixels[3, 1].foreground` | Reads the color of a pixel |
| `pixels.width`, `pixels.height` | The size in pixels or dots |

A string is never a color here, because a region also accepts text. Use
`xnano.Color('red')` or three numbers.

Content on a canvas has a region too. This program changes the region of a
placement when you drag the mouse:

<!-- @code-block name="docs-pixel-paint" type="gif" height=7
wait 0.6
drag 4 1 16 4
wait 0.3
drag 16 4 30 1
wait 1.0
-->
```python
import xnano

with xnano.open(height=7, mouse=True) as terminal:
    paper = terminal.write(xnano.box(40, 6, background='#22283a'), x=0, y=0)
    terminal.write('drag to draw · q quit', y='bottom', dim=True)

    @paper.hook(on='mouse')
    def draw(context: xnano.Context):
        if context.mouse.is_down:
            cell = paper.local(context.mouse.position)
            x, y = paper.region.half_blocks.pixel_for_cell(cell.x, cell.y)
            paper.region.half_blocks[x, y] = xnano.Color('yellow')

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-pixel-paint" -->

![docs-pixel-paint](../../assets/examples/docs-pixel-paint-light.gif#only-light)
![docs-pixel-paint](../../assets/examples/docs-pixel-paint-dark.gif#only-dark)

<!-- /@code-block-asset -->

The mouse reports cells. `pixel_for_cell()` gives a pixel of that cell, and
`cell_for_pixel()` does the opposite.

## Draw a cell with a character using `xnano.Pixel`

`xnano.Pixel` is one cell: a character, a `foreground` and a `background`. Use
it for maps and boards where each cell shows a symbol. Write it as content, or
put it in a region. In a rectangle, it fills every cell.

<!-- @code-block name="docs-pixel-cells" type="image" height=5 -->
```python
import xnano

wall = xnano.Pixel('shade_medium', foreground='blue')
player = xnano.Pixel('@', foreground='yellow')
gem = xnano.Pixel('diamond', foreground='cyan')

room = xnano.box(20, 4)
room[0:20, 0:1] = wall
room[0:20, 3:4] = wall
room[4, 1] = player
room[15, 2] = gem

with xnano.new(width=40, height=4) as canvas:
    xnano.write(room)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-pixel-cells" -->

![docs-pixel-cells](../../assets/examples/docs-pixel-cells-light.png#only-light)
![docs-pixel-cells](../../assets/examples/docs-pixel-cells-dark.png#only-dark)

<!-- /@code-block-asset -->

The first argument is one character, or one of these names:

| Group | Names |
| --- | --- |
| Blocks | `block`, `half_top`, `half_bottom`, `shade_light`, `shade_medium`, `shade_dark` |
| Shapes | `circle`, `circle_outline`, `dot`, `diamond`, `star`, `check`, `cross` |
| Arrows | `arrow_up`, `arrow_down`, `arrow_left`, `arrow_right` |
| Lines | `line_horizontal`, `line_vertical` |
| Corners | `corner_top_left_rounded`, `corner_top_left_square`, and the same for `top_right`, `bottom_left` and `bottom_right` |

`room[4, 1]` without `=` returns the `Pixel` in that cell.

## Use art again by name

`symbol=` registers art under a name. `pixel_art()` with that name returns a new
copy, so you can add the same picture to a world many times.

```python
import xnano

xnano.pixel_art(['.G.', 'GGG', '.B.'], 'G=#3fa34d B=#8a5a2b', symbol='bush')

world = xnano.pixel_art(None, width=30, height=6)
for x in (2, 10, 21):
    world.add(xnano.pixel_art('bush'), x=x, y=3)
```

A `Pixel` also takes `symbol=`. After `xnano.Pixel('#', symbol='wall')`,
`xnano.Pixel('wall')` returns the same character and colors.

## Animate pixel art with effects

`effects=` starts
[effects](../core-concepts/time.md#animate-content-with-an-effect){data-preview}
when
you write the art. Each effect is a dictionary, and `kind` is `effect.` and the
name of the effect. You can also start an effect later, from the `fx` of the
placement.

<!-- @code-block name="docs-pixel-effects" type="gif" height=4
wait 3.4
-->
```python
import xnano

HEART = ['.R.R.', 'RRRRR', 'RRRRR', '.RRR.', '..R..']
appear = {'kind': 'effect.coalesce', 'duration_milliseconds': 1000}

with xnano.open(height=3) as terminal:
    heart = terminal.write(xnano.pixel_art(HEART, 'R=#e03040', effects=[appear]))

    @terminal.hook(on='tick', after=2.0)
    def flash():
        heart.fx.fade_from(foreground='white', duration_milliseconds=600)

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-pixel-effects" -->

![docs-pixel-effects](../../assets/examples/docs-pixel-effects-light.gif#only-light)
![docs-pixel-effects](../../assets/examples/docs-pixel-effects-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Print or save pixel art

`art.render(format='ansi')` returns the art as text with colors. Print it in a
program that has no canvas.

To save a picture, render a canvas as a PNG. The picture shows the cells of the
canvas, so each pixel of the art becomes a block. This needs no extra.

```python
import pathlib
import tempfile

import xnano

heart = xnano.pixel_art(['.R.R.', 'RRRRR', '.RRR.', '..R..'], 'R=#e03040')
print(heart.render(format='ansi'))

path = pathlib.Path(tempfile.gettempdir()) / 'heart.png'
with xnano.new(heart, width=5, height=2) as canvas:
    path.write_bytes(canvas.render(format='png'))
```

To save one image pixel for each pixel of the art, see [Make an image from
pixels](images.md#make-an-image-from-pixels){data-preview}.

All classes are in [`xnano.art`][xnano.art]{data-preview}.

Next: [Images](images.md).

*[canvas]: The grid of cells that a program writes on.
*[cell]: One character position on the screen, with its style.
*[placement]: The object that controls content on a canvas.
*[frame]: One complete drawing of the screen.
