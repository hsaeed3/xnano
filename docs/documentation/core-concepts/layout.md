---
title: "Layout and Layers"
icon: "lucide/layout-dashboard"
---

# Layout and Layers

A **layout** sets where content goes when you do not give a position. Without
`layout=`, each `write()` goes on the next row.

## Place content side by side with `layout='row'`

`layout='row'` puts content from left to right, and gives each piece an equal
part. `width='100%'` makes a piece fill its part.

<!-- @code-block name="docs-layout-row" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3, layout='row') as canvas:
    xnano.write('one', border='rounded', width='100%')
    xnano.write('two', border='rounded', width='100%')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-layout-row" -->

![docs-layout-row](../../assets/examples/docs-layout-row-light.png#only-light)
![docs-layout-row](../../assets/examples/docs-layout-row-dark.png#only-dark)

<!-- /@code-block-asset -->

## Place content top to bottom with `layout='column'`

`layout='column'` puts content from top to bottom.

<!-- @code-block name="docs-layout-column" type="image" height=7 -->
```python
import xnano

with xnano.new(width=20, height=6, layout='column') as canvas:
    xnano.write('top', border='rounded', width='100%', height='100%')
    xnano.write('bottom', border='rounded', width='100%', height='100%')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-layout-column" -->

![docs-layout-column](../../assets/examples/docs-layout-column-light.png#only-light)
![docs-layout-column](../../assets/examples/docs-layout-column-dark.png#only-dark)

<!-- /@code-block-asset -->

## Group content in a nested canvas

A second canvas groups content. Its `'50%'` means half of the outer canvas.

<!-- @code-block name="docs-layout-inside" type="image" height=5 -->
```python
import xnano

with xnano.new(width=40, height=4) as window:
    with xnano.new(width='50%', height=2) as pets:
        pets.write('cat')
        pets.write('dog')
    xnano.write(pets, x='center', border='rounded', title='pets')  # >> [show]
    print(window.render(format='ansi'))
```

<comments>
<tag name="show" color="pink">
The inner canvas shows only after you write it on the outer canvas.
</tag>
</comments>

<!-- @code-block-asset name="docs-layout-inside" -->

![docs-layout-inside](../../assets/examples/docs-layout-inside-light.png#only-light)
![docs-layout-inside](../../assets/examples/docs-layout-inside-dark.png#only-dark)

<!-- /@code-block-asset -->

## Put content on top with `layer=`

A **layer** is a number that sets which content is on top when two pieces use the
same cells:

- The piece with the higher `layer` is on top. The default is `0`.
- On the same layer, the piece that you write last is on top.

<!-- @code-block name="docs-layout-layers" type="image" height=4 -->
```python
import xnano

with xnano.new(width=40, height=3) as canvas:
    xnano.write('............', layer=0)
    xnano.write(' top ', x=3, y=0, background='blue', foreground='white', layer=1)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-layout-layers" -->

![docs-layout-layers](../../assets/examples/docs-layout-layers-light.png#only-light)
![docs-layout-layers](../../assets/examples/docs-layout-layers-dark.png#only-dark)

<!-- /@code-block-asset -->

Next: [Styling](styling.md).

*[cells]: Character positions on the screen, each with a style.
