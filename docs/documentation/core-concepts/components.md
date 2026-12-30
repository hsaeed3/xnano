---
title: "Components"
icon: "lucide/puzzle"
---

# Components

A **component** is content that you make. Write a function, add a decorator, and
give the function to `xnano.write()`, in the same way as text. xnano calls the
function for you.

## Return content from a `@xnano.writable` component

`@xnano.writable` makes a component from a function that **returns** content.

<!-- @code-block name="docs-component-first" type="image" height=3 -->
```python
import xnano


@xnano.writable
def greeting():
    return 'hello'


with xnano.new(width=20, height=1) as canvas:
    xnano.write(greeting)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-component-first" -->

![docs-component-first](../../assets/examples/docs-component-first-light.png#only-light)
![docs-component-first](../../assets/examples/docs-component-first-dark.png#only-dark)

<!-- /@code-block-asset -->

The function can return all content that `write()` accepts: text, a list, a
[widget](../going-further/widgets.md) or an image.

## Give arguments to a component

A component function can take your own arguments. Its first parameter is then `context`,
which xnano gives to it. You give the other arguments when you write the component.

<!-- @code-block name="docs-component-writable" type="image" height=3 -->
```python
import xnano


@xnano.writable
def stars(context: xnano.Context, count: int = 1) -> str:
    return '★' * count + '☆' * (5 - count)


with xnano.new(width=20, height=2) as canvas:
    xnano.write(stars(count=2))
    xnano.write(stars(count=4))
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-component-writable" -->

![docs-component-writable](../../assets/examples/docs-component-writable-light.png#only-light)
![docs-component-writable](../../assets/examples/docs-component-writable-dark.png#only-dark)

<!-- /@code-block-asset -->

- `stars(count=2)` does not run the function. It makes a component with that
  value.
- `xnano.write(stars)`, without parentheses, uses the default values.

## Draw several pieces with a `@xnano.renderable` component

`@xnano.renderable` makes a component with a screen of its own. The function
returns nothing. It writes many pieces on `context.screen`, each with its own
style and position.

<!-- @code-block name="docs-component-renderable" type="image" height=4 -->
```python
import xnano


@xnano.renderable
def contact(context: xnano.Context, name: str = 'Ada') -> None:
    context.screen.write(name, bold=True)
    context.screen.write('● online', foreground='green')


with xnano.new(width=30, height=4, layout='row') as canvas:
    xnano.write(contact(name='Sam'), border='rounded')
    xnano.write(contact(name='Kim'), border='rounded')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-component-renderable" -->

![docs-component-renderable](../../assets/examples/docs-component-renderable-light.png#only-light)
![docs-component-renderable](../../assets/examples/docs-component-renderable-dark.png#only-dark)

<!-- /@code-block-asset -->

## Components redraw when their values change

xnano records the values that a component reads. When one of them changes, xnano
calls the component function again. A component that reads the clock changes on
each frame:

<!-- @code-block name="docs-component-clock" type="gif" height=3
wait 3.2
-->
```python
import xnano


@xnano.writable
def uptime(context: xnano.Context) -> str:
    return f'running for {context.clock.elapsed_seconds:.0f} seconds'


with xnano.open(height=1) as terminal:
    terminal.write(uptime)
    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-component-clock" -->

![docs-component-clock](../../assets/examples/docs-component-clock-light.gif#only-light)
![docs-component-clock](../../assets/examples/docs-component-clock-dark.gif#only-dark)

<!-- /@code-block-asset -->

To change a component when a person presses a key, use a
[hook](input.md#keep-values-between-events-with-state){data-preview}.

## Make a sound with a `@xnano.playable` component

`@xnano.playable` makes a component from a function that returns notes.
`speaker.play()` plays the component.

```python
import xnano


@xnano.playable
def chime(context: xnano.Context, note: str = 'C5') -> xnano.Note:
    return xnano.Note(note, beats=0.5)


with xnano.open(height=1) as terminal:
    terminal.write('q quit')
    if terminal.speaker.is_available:
        xnano.play(chime(note='E5'))
    terminal.run(stop_on='q')
```

Next: [Hooks](input.md).

*[canvas]: The grid of cells that a program writes on.
*[frame]: One drawing of the whole screen.
