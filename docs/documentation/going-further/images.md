---
title: "Images"
icon: "lucide/image"
---

# Images

xnano shows image files on a canvas. An image is content, so you give it to
`write()`. Images need the `image`
[extra](../install.md#install-images-sound-and-ai-extras){data-preview}:

```bash
pip install "xnano[image]"
```

xnano draws an image with colored half blocks. Each cell shows two pixels, one
above the other. This works in every terminal that has colors. To draw a picture
in your code, see [Pixel Art](pixel-art.md).

## Load an image file

`xnano.load_image()` takes the path of a file and returns an `Image`. For your
own file, write `xnano.load_image('photo.png', width=40)`.

The examples on this page use a picture that comes with xnano, so the code finds
it in the xnano folder.

<!-- @code-block name="docs-image-load" type="image" height=13 -->
```python
import pathlib

import xnano

path = pathlib.Path(xnano.__file__).parent / 'assets' / 'dusk.png'
picture = xnano.load_image(path, width=40)

with xnano.new(width=40, height=12) as canvas:
    xnano.write(picture)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-image-load" -->

![docs-image-load](../../assets/examples/docs-image-load-light.png#only-light)
![docs-image-load](../../assets/examples/docs-image-load-dark.png#only-dark)

<!-- /@code-block-asset -->

`load_image()` accepts:

- a path to a PNG, JPEG, GIF, WebP or XNI file. XNI is the image format of
  xnano.
- the `bytes` of such a file, for example from a download.
- a `TerminalImage` that you [edited](#edit-the-pixels-of-an-image) or
  [made](#make-an-image-from-pixels).

The file is read one time, when you call `load_image()`. Load an image before
the program draws, not in a hook that runs often.

## Set the size of an image

`width` and `height` count in cells. Give one of them, and xnano calculates the
other from the shape of the picture. You can give them to `load_image()` or to
`write()`. The value in `write()` has priority.

| Arguments | Size of the image |
| --- | --- |
| None | One column for each pixel. A large image becomes smaller to fit the canvas. |
| `width=40` | 40 columns, and a height that fits |
| `height=10` | 10 rows, and a width that fits |
| `width='50%'` | Half of the canvas |
| `width=ParentWidth // 4` | The number of columns that the expression gives. Import `ParentWidth` from `xnano.expressions`. |
| `width=(10, 40)` | Its own size, but not less than 10 columns and not more than 40 |
| `width=40, height=10` | A box of 40 by 10 cells. See [Fit](#fit-an-image-into-a-box-with-fit). |

An image without a size, or with a percentage, changes when the window changes.
An image with an expression or a range changes when their values change.
`lock=True` keeps the size that the image has when you write it.

## Fit an image into a box with `fit=`

When you give an image a `width` and a `height`, the picture and the box can have
different shapes. `fit=` sets what xnano does.

| `fit=` | Result |
| --- | --- |
| `'contain'` (default) | Shows the full picture, with margins |
| `'cover'` | Fills the box, and cuts off the parts that do not fit |
| `'stretch'` | Fills the box, and changes the shape of the picture |
| `'crop'` | Does not change the size of the picture. Shows its center. |
| `'smart'` | Uses `'cover'` when the shapes are almost the same, and `'contain'` when they are not |

<!-- @code-block name="docs-image-fit" type="image" height=9 -->
```python
import pathlib

import xnano

path = pathlib.Path(xnano.__file__).parent / 'assets' / 'dusk.png'

with xnano.new(width=70, height=8, layout='row') as canvas:
    for fit in ('contain', 'cover', 'stretch', 'crop'):
        picture = xnano.load_image(path, width=16, height=8, fit=fit)
        xnano.write(picture, border='plain', title=fit)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-image-fit" -->

![docs-image-fit](../../assets/examples/docs-image-fit-light.png#only-light)
![docs-image-fit](../../assets/examples/docs-image-fit-dark.png#only-dark)

<!-- /@code-block-asset -->

`background=` sets the color of the margins. The default is black.

## Show content through a transparent image

Transparent pixels show the content below the image. Use `layer=` to put the
image on top of other content. When a pixel is only partly transparent, xnano
mixes it with the color in `background=`.

<!-- @code-block name="docs-image-transparent" type="image" height=5 -->
```python
import xnano
from xnano_image import TerminalImage

CLEAR = (0, 0, 0, 0)
GOLD = (242, 165, 65, 255)


def pixel(x: int, y: int) -> tuple[int, int, int, int]:
    distance = ((x - 3.5) ** 2 + (y - 3.5) ** 2) ** 0.5
    return GOLD if 1.5 < distance < 4 else CLEAR


data = bytes(value for y in range(8) for x in range(8) for value in pixel(x, y))
ring = xnano.load_image(TerminalImage.from_rgba(8, 8, data))

with xnano.new(width=30, height=4) as canvas:
    xnano.write(['/' * 30] * 4, x=0, y=0, foreground='blue')
    xnano.write(ring, x=11, y=0, layer=1)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-image-transparent" -->

![docs-image-transparent](../../assets/examples/docs-image-transparent-light.png#only-light)
![docs-image-transparent](../../assets/examples/docs-image-transparent-dark.png#only-dark)

<!-- /@code-block-asset -->

## Keep a resized image sharp or smooth

`resampling_filter=` sets how xnano calculates colors when the size of an image
changes.

| `resampling_filter=` | Result |
| --- | --- |
| `'nearest'` | Sharp pixels. Use it for pixel art. |
| `'bilinear'` | Smooth |
| `'catmull_rom'` | Smooth, with sharper edges |
| `'lanczos3'` | Smooth, with the sharpest edges. Use it for photos. |

Without this argument, xnano uses `'nearest'` when it enlarges a picture of 512
pixels or less on each side, and `'lanczos3'` for all other images.

<!-- @code-block name="docs-image-filter" type="image" height=7 -->
```python
import xnano
from xnano_image import TerminalImage

colors = [(240, 80, 80), (250, 200, 80), (80, 200, 120), (80, 120, 240)]
data = b''.join(bytes((*colors[(x + y) % 4], 255)) for y in range(4) for x in range(4))
small = TerminalImage.from_rgba(4, 4, data)

with xnano.new(width=40, height=6) as canvas:
    for x, name in ((0, 'nearest'), (14, 'lanczos3')):
        picture = xnano.load_image(small, width=12, resampling_filter=name)
        xnano.write(picture, x=x, y=0)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-image-filter" -->

![docs-image-filter](../../assets/examples/docs-image-filter-light.png#only-light)
![docs-image-filter](../../assets/examples/docs-image-filter-dark.png#only-dark)

<!-- /@code-block-asset -->

## Put text on an image

Put the text on a higher `layer` than the image. The background of the text
covers the picture.

<!-- @code-block name="docs-image-caption" type="image" height=13 -->
```python
import pathlib

import xnano

path = pathlib.Path(xnano.__file__).parent / 'assets' / 'dusk.png'

with xnano.new(width=40, height=12) as canvas:
    xnano.write(xnano.load_image(path, width=40), x=0, y=0)
    xnano.write(' dusk ', x=2, y=10, layer=1, foreground='#ffffff', background='#000000')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-image-caption" -->

![docs-image-caption](../../assets/examples/docs-image-caption-light.png#only-light)
![docs-image-caption](../../assets/examples/docs-image-caption-dark.png#only-dark)

<!-- /@code-block-asset -->

## Play an animated image

An animated GIF or WebP plays when you write it, and starts again after the last
frame. You do not need a hook.

- `speed=2.0` plays it two times as fast, and `speed=0.5` at half the speed.
- `terminal.clock.pause()` stops the animation with everything else that moves.
  `terminal.clock.resume()` continues it.

This example makes its own animation from several images of the same size:

<!-- @code-block name="docs-image-animated" type="gif" height=5
wait 3.0
-->
```python
import xnano
from xnano_image import TerminalImage


def frame(step: int) -> TerminalImage:
    data = bytearray()
    for y in range(8):
        for x in range(24):
            is_lit = (x - step) % 24 < 6
            data += bytes((80, 200, 220, 255) if is_lit else (30, 40, 60, 255))
    return TerminalImage.from_rgba(24, 8, bytes(data))


movie = TerminalImage.from_frames([frame(step) for step in range(24)])
movie = movie.with_frames_per_second(12)

with xnano.open(height=5) as terminal:
    terminal.write(xnano.load_image(movie, speed=1.5))
    terminal.write('space pause · q quit', y='bottom', dim=True)

    @terminal.hook(on='key', keys='space')
    def switch():
        if terminal.clock.is_paused:
            terminal.clock.resume()
        else:
            terminal.clock.pause()

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-image-animated" -->

![docs-image-animated](../../assets/examples/docs-image-animated-light.gif#only-light)
![docs-image-animated](../../assets/examples/docs-image-animated-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Show a different image when state changes

To show a different image, return it from a
[component](../core-concepts/components.md){data-preview} that reads the
[state](../core-concepts/input.md#keep-values-between-events-with-state){data-preview}.
When a hook changes the
state, xnano draws the new image.

<!-- @code-block name="docs-image-change" type="gif" height=9
wait 0.8
press right
wait 0.8
press right
wait 0.8
press right
wait 0.8
-->
```python
import dataclasses
import pathlib

import xnano

path = pathlib.Path(xnano.__file__).parent / 'assets' / 'dusk.png'
photo = xnano.load_image(path).decoded
VIEWS = [photo, photo.crop(0, 0, 136, 80), photo.crop(136, 80, 136, 80)]


@dataclasses.dataclass
class Gallery:
    index: int = 0


@xnano.writable
def current(context: xnano.Context) -> xnano.Image:
    return xnano.load_image(VIEWS[context.root.state.index])


with xnano.open(height=9, state=Gallery()) as terminal:
    terminal.write(current, width=27, height=8)
    terminal.write('→ next · q quit', y='bottom', dim=True)

    @terminal.hook(on='key', keys='right')
    def show_next(context: xnano.Context):
        state = context.root.state
        state.index = (state.index + 1) % len(VIEWS)

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-image-change" -->

![docs-image-change](../../assets/examples/docs-image-change-light.gif#only-light)
![docs-image-change](../../assets/examples/docs-image-change-dark.gif#only-dark)

<!-- /@code-block-asset -->

The image keeps the `width` and the `height` that you made it with.

## Edit the pixels of an image

`Image` has two parts: the picture, and how to show it. The picture is in
`image.decoded`. It is a
[`TerminalImage`][xnano_image.TerminalImage]{data-preview}, which has methods to
edit it. Each method returns a new picture and does not change the first one.
Give the result to `load_image()`.

<!-- @code-block name="docs-image-edit" type="image" height=9 -->
```python
import pathlib

import xnano

path = pathlib.Path(xnano.__file__).parent / 'assets' / 'dusk.png'
photo = xnano.load_image(path).decoded

edited = {
    'crop': photo.crop(100, 60, 80, 48),
    'quantize': photo.quantize(4),
    'resize': photo.resize(12, 7),
}

with xnano.new(width=80, height=8, layout='row') as canvas:
    for name, picture in edited.items():
        image = xnano.load_image(picture, width=22, height=8, fit='stretch')
        xnano.write(image, border='plain', title=name)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-image-edit" -->

![docs-image-edit](../../assets/examples/docs-image-edit-light.png#only-light)
![docs-image-edit](../../assets/examples/docs-image-edit-dark.png#only-dark)

<!-- /@code-block-asset -->

These methods count in pixels:

| Method | Result |
| --- | --- |
| `resize(width, height)` | Changes the size |
| `scale(0.5)` | Multiplies both sides |
| `crop(left, top, width, height)` | Keeps one rectangle |
| `focal_crop(width, height, scale=1.0)` | Scales the picture, then keeps the center. `left=` and `top=` choose a different part. |
| `fit_to_canvas(width, height)` | Adds a margin or cuts the edges, and does not scale |
| `flatten((255, 255, 255))` | Replaces transparency with a color |
| `quantize(16)` | Reduces the number of colors, from `2` to `256`. `should_dither=True` mixes them with dots. |

These methods change an animation:

| Method | Result |
| --- | --- |
| `with_frames_per_second(12)` | Shows each frame for the same time |
| `with_speed(2.0)` | Plays faster or slower |
| `first_frames(10)` | Keeps the start |
| `still_frame(0)` | Keeps one frame |
| `TerminalImage.from_frames([...])` | Joins images into one animation |

To read a picture, use `width`, `height`, `frame_count`,
`duration_milliseconds`, `is_animated`, `is_opaque` and `to_rgba()`.

## Make an image from pixels

`TerminalImage.from_rgba()` makes an image from bytes. Each pixel is four bytes:
red, green, blue and alpha. Rows follow each other from the top. Use it for data
from a camera, a plot library or your own code.

`pixels` of [pixel art](pixel-art.md) has the same format, so you can turn art
into an image and make it larger:

<!-- @code-block name="docs-image-pixels" type="image" height=9 -->
```python
import xnano
from xnano_image import TerminalImage

art = xnano.pixel_art(['.R.R.', 'RRRRR', 'RRRRR', '.RRR.', '..R..'], 'R=#e03040')
heart = TerminalImage.from_rgba(art.width, art.height, art.pixels)

with xnano.new(width=20, height=8) as canvas:
    xnano.write(xnano.load_image(heart, width=15))
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-image-pixels" -->

![docs-image-pixels](../../assets/examples/docs-image-pixels-light.png#only-light)
![docs-image-pixels](../../assets/examples/docs-image-pixels-dark.png#only-dark)

<!-- /@code-block-asset -->

`xnano.pixel_art(image)` does the opposite. It makes art from an image, which
you can [add to a
world](pixel-art.md#build-a-scene-from-pieces-of-art){data-preview} or move with
a [camera](pixel-art.md#follow-art-with-a-camera){data-preview}. It uses the first
frame of an animation, and keeps one art pixel for each image pixel. Make a
large image smaller first:

```python
import pathlib

import xnano

path = pathlib.Path(xnano.__file__).parent / 'assets' / 'dusk.png'
photo = xnano.load_image(path).decoded

world = xnano.pixel_art(photo.scale(0.5))
world.add(xnano.pixel_art(['RR', 'RR'], 'R=red'), x=20, y=60)
```

## Print an image without a canvas

You do not need a canvas to print an image. `xnano.region()` draws the image,
and `render()` returns it as text with colors.

```python
import pathlib

import xnano

path = pathlib.Path(xnano.__file__).parent / 'assets' / 'dusk.png'
picture = xnano.load_image(path, width=40)
print(xnano.region(picture).render(format='ansi'))
```

## Save an image to a file

`save()` writes a file. The end of the name sets the format: `.png` for one
frame, or `.gif` for an animation. `encode('png')`, `encode('gif')` and
`to_xni()` return the bytes. XNI files have at most 256 colors.

A canvas can also become a PNG, with everything that is on it. Use
`canvas.render(format='png')`.

```python
import pathlib
import tempfile

import xnano

path = pathlib.Path(xnano.__file__).parent / 'assets' / 'dusk.png'
folder = pathlib.Path(tempfile.gettempdir())

photo = xnano.load_image(path).decoded
photo.scale(0.5).save(folder / 'small.png')
(folder / 'small.xni').write_bytes(photo.scale(0.5).to_xni(colors=32))

with xnano.new(width=40, height=12) as canvas:
    xnano.write(xnano.load_image(path, width=40))
    (folder / 'screen.png').write_bytes(canvas.render(format='png'))
```

## Errors from loading an image

Loading an image can raise these errors.

| Error | Cause |
| --- | --- |
| `ImportError` | The `image` extra is not installed |
| `FileNotFoundError` | No file exists at the path |
| `xnano_image.TerminalImageError` | The file is not an image that xnano can read. This is a `ValueError`. |

Next: [Sound](sound.md).

*[canvas]: The grid of cells that a program writes on.
*[cell]: One character position on the screen, with its style.
*[hook]: A function that xnano calls when an event occurs.
