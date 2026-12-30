---
title: Context
icon: lucide/compass
---

# Context

xnano calls your
[hooks](input.md#add-a-hook-with-terminalhook-or-labelhook){data-preview} and
[components](components.md#return-content-from-a-xnanowritable-component){data-preview}
for you. Your code does not make the call, so it cannot pass them the key that
was pressed or the item that was clicked.

The **context** is how your function gets this information. It is an object that
xnano makes for each call and passes as the first argument. A context answers
three questions:

- What happened? For example, which key was pressed.
- Where does the function run? For example, on which placement.
- What else is in the program? For example, its state and its screen.

## Read a key press with `context.keyboard`

A hook for the keyboard reads `context.keyboard` to know which key was pressed.
In this program you type a name. One hook gets every key, so it asks the context
about each one.

<!-- @code-block name="docs-context-typing" type="gif" height=3
wait 0.6
type Adam
wait 0.8
press backspace
wait 1.2
-->
```python
import xnano


with xnano.open(height=2) as terminal:
    name = terminal.write('')
    terminal.write('type a name · enter quit', y='bottom', dim=True)

    @terminal.hook(on='key')
    def edit(context: xnano.Context):
        if context.keyboard.key == 'backspace':
            name.text = name.text[:-1]
        elif context.keyboard.text:  # >> [text]
            name.text += context.keyboard.text

    terminal.run(stop_on='enter')
```

<comments>
<tag name="text" color="blue">
`text` is the character that the key types. It is `None` for a key that types
nothing, such as an arrow key.
</tag>
</comments>

<!-- @code-block-asset name="docs-context-typing" -->

![docs-context-typing](../../assets/examples/docs-context-typing-light.gif#only-light)
![docs-context-typing](../../assets/examples/docs-context-typing-dark.gif#only-dark)

<!-- /@code-block-asset -->

You do not call `edit()`, and you do not make the context. Add the parameter, and
xnano passes the context at each key press.

`context.keyboard` describes a key press or a paste, and `context.mouse` describes
a mouse event. Their event values are `None` when something else happened. For
example, `context.mouse.position` is `None` in a hook for a key.

A hook that does the same thing each time needs no information. Write it without
the parameter, for example `def reset():`.

## Change the clicked placement with `context.target`

`context.target` is the placement that a hook is attached to. When you attach one
hook to many placements, the target is the one that was clicked.

You need the target in a list that you write with a loop, because its items have
no names of their own.

<!-- @code-block name="docs-context-target" type="gif" height=5
wait 0.6
click 3 0
wait 0.7
click 3 2
wait 0.7
click 3 0
wait 1.2
-->
```python
import xnano


def switch(context: xnano.Context):
    item = context.target  # the item that was clicked
    mark = '○' if item.text.startswith('●') else '●'
    item.text = mark + item.text[1:]


with xnano.open(height=5, mouse=True) as terminal:
    for name in ['bread', 'milk', 'eggs']:
        item = terminal.write(f'○ {name}')
        item.hook(switch, on="mouse.kind == 'press'")

    terminal.write('click an item · q quit', y='bottom', dim=True)
    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-context-target" -->

![docs-context-target](../../assets/examples/docs-context-target-light.gif#only-light)
![docs-context-target](../../assets/examples/docs-context-target-dark.gif#only-dark)

<!-- /@code-block-asset -->

If you attach the hook to the canvas, `context.target` is the canvas.

## Find the clicked cell with `context.local()`

`context.local()` tells a mouse hook which cell of a placement was clicked.
`context.mouse.position` counts cells from the top left of the screen, and
`local()` counts them from the top left of the placement.

In this rating, the stars start at column 8. A click on the third star is at
column 10 of the screen, which is column 2 of the stars.

<!-- @code-block name="docs-context-local" type="gif" height=3
wait 0.6
click 10 0
wait 0.9
click 12 0
wait 0.9
click 8 0
wait 1.2
-->
```python
import xnano


with xnano.open(height=2, mouse=True) as terminal:
    terminal.write('rating', x=0, y=0)
    stars = terminal.write('☆☆☆☆☆', x=8, y=0)
    terminal.write('click a star · q quit', y='bottom', dim=True)

    @stars.hook(on="mouse.kind == 'press'")
    def rate(context: xnano.Context):
        column = context.local(context.mouse.position).x
        context.target.text = '★' * (column + 1) + '☆' * (4 - column)

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-context-local" -->

![docs-context-local](../../assets/examples/docs-context-local-light.gif#only-light)
![docs-context-local](../../assets/examples/docs-context-local-dark.gif#only-dark)

<!-- /@code-block-asset -->

If the hook moves its target, use `context.parent.local()`. The **parent** is what
holds the target: another placement, or the screen. The parent does not move with
the target. The knob in
[Move content with a mouse drag](input.md#move-content-with-a-mouse-drag){data-preview}
works this way.

## Use the canvas in a function outside the `with` block

A function outside the `with` block, or in another file, cannot use names such as
`terminal`. If the function is a hook or a component, the context gives it the
canvas and all that belongs to the canvas.

<!-- @code-block name="docs-context-program" type="gif" height=5
wait 0.6
press n
wait 0.6
press n
wait 0.6
press n
wait 1.2
-->
```python
import dataclasses

import xnano


@dataclasses.dataclass
class Notes:
    count: int = 0


def add_note(context: xnano.Context):
    notes = context.root.state  # the object given with state=
    notes.count += 1
    context.screen.write(f'note {notes.count}')


with xnano.open(height=5, state=Notes()) as terminal:
    terminal.hook(add_note, on='key', keys='n')
    terminal.write('n new note · q quit', y='bottom', dim=True)
    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-context-program" -->

![docs-context-program](../../assets/examples/docs-context-program-light.gif#only-light)
![docs-context-program](../../assets/examples/docs-context-program-dark.gif#only-dark)

<!-- /@code-block-asset -->

| To do this | Use |
| --- | --- |
| Read or change the [state](input.md#keep-values-between-events-with-state){data-preview} | `context.root.state` |
| Write new content | `context.screen.write()` |
| Stop the program | `context.root.stop()` |
| Read the [clock](time.md#read-the-time-from-the-clock){data-preview} | `context.clock` |
| Play a [sound](../going-further/sound.md#play-a-sound){data-preview} | `context.speaker.play()` |
| Use a database or another [dependency](../going-further/dependencies.md#share-objects-with-hooks-through-dependencies){data-preview} | `context.deps` |

`context.root` is the canvas that you opened. `context.canvas` is the same canvas.

## Fit a component to the screen with `context.parent`

A component reads `context.parent.width` to know how many columns it can fill. The
**parent** is the screen or the placement that the component is written in.

This heading draws a line up to the right edge, so it fits a canvas of any width.

<!-- @code-block name="docs-context-parent" type="image" height=5 -->
```python
import xnano


@xnano.writable
def heading(context: xnano.Context, title: str) -> str:
    line = '─' * (context.parent.width - len(title) - 1)
    return f'{title} {line}'


with xnano.new(width=30, height=4) as canvas:
    xnano.write(heading(title='Today'))
    xnano.write('water the plants')
    xnano.write(heading(title='Tomorrow'))
    xnano.write('buy milk')
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-context-parent" -->

![docs-context-parent](../../assets/examples/docs-context-parent-light.png#only-light)
![docs-context-parent](../../assets/examples/docs-context-parent-dark.png#only-dark)

<!-- /@code-block-asset -->

Do not use `context.size` for this. `context.size` is the size of the placement
that shows the component, and that placement gets its size from the text that you
return. If you give `width=` to `write()`, the width is known, and
`context.size.width` is that width.

## Compare the context of a hook and a component

A hook and a component get the same type of context, but some of its members have
different values. A hook runs because something happened. A component runs because
xnano needs its content.

| Member | In a hook | In a component |
| --- | --- | --- |
| `context.target` | The placement or canvas that you attached the hook to | The placement that shows the component |
| `context.parent` | What holds the target | What holds the target |
| `context.screen` | The screen of the canvas | The screen of the canvas. In a [renderable](components.md#draw-several-pieces-with-a-xnanorenderable-component){data-preview}, its own screen |
| `context.keyboard`, `context.mouse` | The event that called the hook | The event that made the component run again, if there was one |

## Update a component when the state or the screen changes

A component runs again when a value that it read from the context changes. You
write the component one time, and you do not call it again.

This bar reads the state and the width of its parent. It runs again when either
one changes.

<!-- @code-block name="docs-context-rerun" type="gif" height=3
wait 0.6
press space
wait 0.6
press space
wait 0.6
press space
wait 1.2
-->
```python
import dataclasses

import xnano


@dataclasses.dataclass
class Water:
    glasses: int = 0


@xnano.writable
def bar(context: xnano.Context) -> str:
    width = context.parent.width
    filled = width * context.root.state.glasses // 8
    return '█' * filled + '░' * (width - filled)


def drink(context: xnano.Context):
    if context.root.state.glasses < 8:
        context.root.state.glasses += 1


with xnano.open(height=2, state=Water()) as terminal:
    terminal.write(bar)
    terminal.write('space drink a glass · q quit', y='bottom', dim=True)
    terminal.hook(drink, on='key', keys='space')
    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-context-rerun" -->

![docs-context-rerun](../../assets/examples/docs-context-rerun-light.gif#only-light)
![docs-context-rerun](../../assets/examples/docs-context-rerun-dark.gif#only-dark)

<!-- /@code-block-asset -->

| The component reads | It runs again |
| --- | --- |
| A value of `context.root.state` | When that value changes |
| `context.parent`, `context.size` | When the canvas changes size |
| `context.clock` | On each frame |
| `context.keyboard.key` | At each key press |
| `context.mouse.position` | At each mouse event on the component |

!!! warning "Keep values in the state"
    xnano does not see a change to an ordinary Python variable, so the component
    does not run again. A key is also not kept: `context.keyboard.key` is `None`
    when the component runs again for another reason. To keep a value, use a hook
    that saves it in the state.

## Ask a question in a hook with `context = yield`

A hook can ask a question and wait for the answer with `context = yield`. The hook
stops at `yield` and continues at its next event. One context describes one event,
so `yield` gives the hook a new context.

<!-- @code-block name="docs-context-wait" type="gif" height=3
wait 0.6
press d
wait 1.0
press n
wait 1.0
press d
wait 1.0
press y
wait 1.2
-->
```python
import xnano


with xnano.open(height=2) as terminal:
    message = terminal.write('photo.png')
    terminal.write('d delete · q quit', y='bottom', dim=True)

    @terminal.hook(on='key')
    def delete(context: xnano.Context):
        if context.keyboard.key != 'd':
            return
        message.text = 'delete photo.png? y or n'
        context = yield  # >> [answer]
        if context.keyboard.key == 'y':
            message.text = 'deleted'
        else:
            message.text = 'photo.png'

    terminal.run(stop_on='q')
```

<comments>
<tag name="answer" color="green">
Save the new context in the same name. The old one still describes the `d` key.
</tag>
</comments>

<!-- @code-block-asset name="docs-context-wait" -->

![docs-context-wait](../../assets/examples/docs-context-wait-light.gif#only-light)
![docs-context-wait](../../assets/examples/docs-context-wait-dark.gif#only-dark)

<!-- /@code-block-asset -->

An [`async def` hook](../going-further/dependencies.md#do-slow-work-in-an-async-def-hook){data-preview}
is different. It keeps one context, which describes the event that started the
hook, also after an `await`.

## Read the arguments of a clicked component

A [component hook](input.md#give-a-component-its-own-hooks){data-preview} can read
the arguments that you gave to the component. xnano passes them in a second
context, after the usual one.

This menu shows only names. The hook gets the price from the arguments.

<!-- @code-block name="docs-context-component" type="gif" height=5
wait 0.6
click 2 0
wait 0.8
click 2 1
wait 0.8
click 2 1
wait 1.2
-->
```python
import dataclasses

import xnano
from xnano.components import ComponentContext


@dataclasses.dataclass
class Order:
    total: int = 0


@xnano.writable
def drink(context: xnano.Context, name: str, price: int) -> str:
    return f'[ {name} ]'


@drink.hook(on="mouse.kind == 'press'")
def buy(context: xnano.Context, component: ComponentContext):
    context.root.state.total += component.arguments['price']


@xnano.writable
def total(context: xnano.Context) -> str:
    return f'total: {context.root.state.total}'


with xnano.open(height=5, mouse=True, state=Order()) as terminal:
    terminal.write(drink(name='tea', price=2))
    terminal.write(drink(name='coffee', price=3))
    terminal.write(total)
    terminal.write('click a drink · q quit', y='bottom', dim=True)
    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-context-component" -->

![docs-context-component](../../assets/examples/docs-context-component-light.gif#only-light)
![docs-context-component](../../assets/examples/docs-context-component-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Write a hook or a component without a context

A hook or a component that does not use the context can leave the parameter out.
`@xnano.renderable` always needs the context, because it draws on
`context.screen`.

| Function | Parameters |
| --- | --- |
| Hook | None, or `context` |
| Component hook | None, `context`, or `context` and `component` |
| `@xnano.writable`, `@xnano.playable` | None, or `context` and then your own |
| `@xnano.renderable` | `context` and then your own |
| Method `__xnano_write__` of a class | `self` and `context` |

A component with parameters of its own must take the context first. xnano always
passes the context to the first parameter, whatever its name is.

## Add types for the state and the dependencies

`xnano.Context[Dependencies, State]` tells your editor the types of `context.deps`
and `context.root.state`, so that it can complete their names. If a program has no
dependencies, write `None` first. A type checker needs these types to check code
that reads the state.

```python
import dataclasses

import xnano


@dataclasses.dataclass
class Game:
    score: int = 0


@xnano.writable
def score(context: xnano.Context[None, Game]) -> str:
    return f'score {context.root.state.score}'


with xnano.new(width=20, height=1, state=Game(score=3)) as canvas:
    xnano.write(score)
    print(canvas.render())
```

## Members of `xnano.Context`

`xnano.Context` has these members:

| Member | Value |
| --- | --- |
| `keyboard`, `mouse` | The key press, paste or mouse event |
| `event` | The full event, or `None` |
| `target` | The placement or canvas that the function runs on |
| `parent` | The placement or screen that holds the target |
| `size` | The size of the target in cells, without its border and padding |
| `local(point)` | A cell of the screen, counted from the top left of the target |
| `root`, `canvas` | The canvas that you opened |
| `deps` | The dependencies |
| `screen`, `clock`, `speaker`, `microphone` | The devices of the canvas |
| `fx` | The [effects](time.md#animate-content-with-an-effect){data-preview} of the target |
| `hook` | The hook that runs. `context.hook.remove()` stops it |
| `plugin.state` | Values that belong to one hook on one target only |

The API reference describes each member of
[`xnano.Context`][xnano.hooks.Context]{data-preview}.

Next: [Layout and Layers](layout.md).

*[canvas]: The grid of cells that a program writes on.
*[placement]: The object that controls content on a canvas.
*[frame]: One drawing of the whole screen.
