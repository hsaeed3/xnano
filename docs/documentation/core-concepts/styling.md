---
title: "Styling"
icon: "lucide/palette"
---

# Styling

A **style** sets the colors and the text format of content.

## Set the color of text

`foreground=` sets the color of text. It takes a color name.

<!-- @code-block name="docs-styling-named" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    xnano.write('saved', foreground='green')
    xnano.write('disk almost full', foreground='yellow')
    xnano.write('failed', foreground='red')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-styling-named" -->

![docs-styling-named](../../assets/examples/docs-styling-named-light.png#only-light)
![docs-styling-named](../../assets/examples/docs-styling-named-dark.png#only-dark)

<!-- /@code-block-asset -->

| Group | Names |
| --- | --- |
| Neutral | `black`, `dark_gray`, `gray`, `white` |
| Normal | `red`, `green`, `yellow`, `blue`, `magenta`, `cyan` |
| Light | `light_red`, `light_green`, `light_yellow`, `light_blue`, `light_magenta`, `light_cyan` |
| Terminal default | `reset` |

## Set the color behind text

`background=` sets the color behind text.

<!-- @code-block name="docs-styling-behind" type="image" height=3 -->
```python
import xnano

with xnano.new(width=40, height=1) as canvas:
    xnano.write(' new ', foreground='black', background='cyan')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-styling-behind" -->

![docs-styling-behind](../../assets/examples/docs-styling-behind-light.png#only-light)
![docs-styling-behind](../../assets/examples/docs-styling-behind-dark.png#only-dark)

<!-- /@code-block-asset -->

## Use an exact RGB or hex color

A color can also be a hex string or three numbers from `0` to `255`.

<!-- @code-block name="docs-styling-exact" type="image" height=3 -->
```python
import xnano

with xnano.new(width=40, height=2) as canvas:
    xnano.write('a hex string', foreground='#e8768a')
    xnano.write('three numbers', foreground=(148, 108, 230))
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-styling-exact" -->

![docs-styling-exact](../../assets/examples/docs-styling-exact-light.png#only-light)
![docs-styling-exact](../../assets/examples/docs-styling-exact-dark.png#only-dark)

<!-- /@code-block-asset -->

Write an exact color as a hex string, such as `'#e8768a'`, or as three numbers
from 0 to 255.

!!! warning "Exact colors do not follow the terminal"
    A named color follows the colors of the terminal. An exact color does not, so
    it can be hard to read on a light or a dark background.

## Make text bold or dim

`bold=True` makes text heavier. `dim=True` makes it fainter.

<!-- @code-block name="docs-styling-weight" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    xnano.write('Title', bold=True)
    xnano.write('content')
    xnano.write('hint', dim=True)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-styling-weight" -->

![docs-styling-weight](../../assets/examples/docs-styling-weight-light.png#only-light)
![docs-styling-weight](../../assets/examples/docs-styling-weight-dark.png#only-dark)

<!-- /@code-block-asset -->

Use `bold` for titles and `dim` for hints.

## Underline, reverse or cross out text

`write()` has one argument for each of these text styles.

<!-- @code-block name="docs-styling-lines" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    xnano.write('underline', underline=True)
    xnano.write('reverse', reverse=True)
    xnano.write('crossed out', crossed_out=True)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-styling-lines" -->

![docs-styling-lines](../../assets/examples/docs-styling-lines-light.png#only-light)
![docs-styling-lines](../../assets/examples/docs-styling-lines-dark.png#only-dark)

<!-- /@code-block-asset -->

There are also `italic`, `blink` and `hidden`.

## Use one style for several pieces of text

A `Style` keeps colors and text styles together. Its first value is the text
color. Give it to `write()` with `style=`.

<!-- @code-block name="docs-styling-reuse" type="image" height=3 -->
```python
import xnano
from xnano.styles import Style

with xnano.new(width=40, height=2) as canvas:
    warning = Style('yellow', bold=True)
    xnano.write('low battery', style=warning)
    xnano.write('low storage', style=warning)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-styling-reuse" -->

![docs-styling-reuse](../../assets/examples/docs-styling-reuse-light.png#only-light)
![docs-styling-reuse](../../assets/examples/docs-styling-reuse-dark.png#only-dark)

<!-- /@code-block-asset -->

## Set the color of a border

`border_style` colors the border only. The text keeps its own color.

<!-- @code-block name="docs-styling-edge" type="image" height=4 -->
```python
import xnano
from xnano.styles import Style

with xnano.new(width=40, height=3) as canvas:
    xnano.write('ready', border='rounded', border_style=Style('green'))
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-styling-edge" -->

![docs-styling-edge](../../assets/examples/docs-styling-edge-light.png#only-light)
![docs-styling-edge](../../assets/examples/docs-styling-edge-dark.png#only-dark)

<!-- /@code-block-asset -->

## Draw large text with a font

A **font** draws each character over several rows. `font` is `'small'` or
`'large'`. `xnano.Font.from_file()` reads FIGlet and BDF font files.

<!-- @code-block name="docs-styling-font" type="image" height=5 -->
```python
import xnano

with xnano.new(width=40, height=4) as canvas:
    xnano.write('42', font='small', foreground='cyan')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-styling-font" -->

![docs-styling-font](../../assets/examples/docs-styling-font-light.png#only-light)
![docs-styling-font](../../assets/examples/docs-styling-font-dark.png#only-dark)

<!-- /@code-block-asset -->

## Color a whole canvas with a theme

A **theme** gives a whole canvas its colors. Some names are `'dracula'`,
`'monokai'`, `'xnano-night'` and `'github-light'`.

<!-- @code-block name="docs-styling-theme" type="image" height=4 -->
```python
import xnano

with xnano.new(width=24, height=3, theme='dracula') as canvas:
    xnano.write('Title', bold=True)
    xnano.write('content')
    xnano.write('hint', dim=True)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-styling-theme" -->

![docs-styling-theme](../../assets/examples/docs-styling-theme-light.png#only-light)
![docs-styling-theme](../../assets/examples/docs-styling-theme-dark.png#only-dark)

<!-- /@code-block-asset -->

Without a theme, xnano uses the colors of the terminal. See
[`ThemeName`][xnano.themes.ThemeName]{data-preview} for all the themes.

## Show a state without relying on color

**Do not use color alone to show a state.** Add a word or a symbol, such as
`● online` or `▲ slow`.

Next: [Changing Content](placements.md).

*[canvas]: The grid of cells that a program writes on.
