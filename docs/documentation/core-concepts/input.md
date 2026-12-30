---
title: "Hooks"
icon: "lucide/keyboard"
---

# Hooks

A **hook** is a function that xnano calls when something happens. Components draw
content. Hooks react, and change it.

## Add a hook with `@terminal.hook` or `@label.hook`

A hook is a function with a decorator above it. `@terminal.hook` attaches the
function to the canvas, and `@label.hook` attaches it to one placement. `on=` says
which event calls it.

```python
import xnano

with xnano.open(height=2) as terminal:
    label = terminal.write('hello')

    @terminal.hook(on='key', keys='space')
    def highlight():
        label.color.fg = 'green'

    terminal.run(stop_on='q')
```

- Use `@terminal.hook` for keys, time and other events of the whole program.
- Use `@label.hook` for a mouse event on one placement.
- A hook that needs information about the event takes a `context`. A hook that
  does not need it takes no arguments.
- `terminal.run()` keeps the program open and runs your hooks until a key of
  `stop_on` is pressed.

| `on=` | Event |
| --- | --- |
| `'key'` | A key press |
| `'mouse'`, `'drag'`, `'scroll'` | Mouse input |
| `'paste'` | Pasted text |
| `'tick'`, `'frame'` | A [time](time.md#run-a-hook-again-and-again-with-every){data-preview} interval or a frame |

## Read any key that is pressed

A hook with `on='key'` runs for every key.

- `context.keyboard.key` is the name of the key, such as `'a'`, `'enter'`,
  `'escape'`, `'up'` or `'f1'`. It does not include ++ctrl++ or ++shift++.
- `context.keyboard.binding` includes them, for example `'ctrl+s'`.

<!-- @code-block name="docs-input-any" type="gif" height=3
wait 0.8
press a
wait 0.6
press up
wait 0.6
press space
wait 1.0
-->
```python
import xnano


with xnano.open(height=2) as terminal:
    label = terminal.write('press a key')
    terminal.write('q quit', y='bottom', dim=True)

    @terminal.hook(on='key')
    def show(context: xnano.Context):
        label.text = context.keyboard.key

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-input-any" -->

![docs-input-any](../../assets/examples/docs-input-any-light.gif#only-light)
![docs-input-any](../../assets/examples/docs-input-any-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Run a hook for one key with `keys=`

`keys=` limits a key hook to the keys that you name. It takes one name, such as
`'space'` or `'ctrl+s'`, or a list of names.

<!-- @code-block name="docs-input-one" type="gif" height=3
wait 0.8
press space
wait 0.8
press space
wait 0.8
-->
```python
import xnano


with xnano.open(height=2) as terminal:
    light = terminal.write('○ off')
    terminal.write('space switch · q quit', y='bottom', dim=True)

    @terminal.hook(on='key', keys='space')
    def switch():
        light.text = '● on' if light.text == '○ off' else '○ off'

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-input-one" -->

![docs-input-one](../../assets/examples/docs-input-one-light.gif#only-light)
![docs-input-one](../../assets/examples/docs-input-one-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Move content with the arrow keys

`direction()` turns the arrow keys, or `w`, `a`, `s` and `d`, into one step.
`edges='stop'` keeps content inside the screen.

<!-- @code-block name="docs-input-arrows" type="gif" height=4
wait 0.6
press right right right right right right
wait 0.3
press down
wait 0.3
press left left left
wait 0.8
-->
```python
import xnano


with xnano.open(height=4, edges='stop') as terminal:
    dot = terminal.write('●', x=2, y=1)
    terminal.write('arrows move · q quit', y='bottom', dim=True)

    @terminal.hook(on='key')
    def move(context: xnano.Context):
        columns, rows = context.keyboard.direction()
        dot.move(columns, rows)

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-input-arrows" -->

![docs-input-arrows](../../assets/examples/docs-input-arrows-light.gif#only-light)
![docs-input-arrows](../../assets/examples/docs-input-arrows-dark.gif#only-dark)

<!-- /@code-block-asset -->

## React to a mouse click

Mouse input is off by default. To turn it on, give `mouse=True` to
`xnano.open()`.

A hook on a placement runs only for mouse events on that placement, so any
content can be a button.

<!-- @code-block name="docs-input-click" type="gif" height=4
wait 0.8
click 3 1
wait 1.4
-->
```python
import xnano


with xnano.open(height=4, mouse=True) as terminal:
    button = terminal.write('click me', border='rounded')
    terminal.write('q quit', y='bottom', dim=True)

    @button.hook(on="mouse.kind == 'press'")
    def press():
        button.text = 'thanks!'

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-input-click" -->

![docs-input-click](../../assets/examples/docs-input-click-light.gif#only-light)
![docs-input-click](../../assets/examples/docs-input-click-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Move content with a mouse drag

A drag starts when you press the mouse button on a placement and move the pointer.
In this hook, the `while` loop runs as long as you hold the button. Each turn moves
the knob to the column of the pointer.

<!-- @code-block name="docs-input-drag" type="gif" height=3
wait 0.6
drag 0 0 18 0
wait 0.6
drag 18 0 6 0
wait 1.0
-->
```python
import xnano


with xnano.open(height=3, mouse=True) as terminal:
    terminal.write('─' * 24, y=0, dim=True)
    knob = terminal.write('●', x=(0, 23), y=0)  # >> [range]
    terminal.write('drag the knob · q quit', y='bottom', dim=True)

    @knob.hook(on='drag')
    def slide(context: xnano.Context):
        while context.mouse.is_down:
            knob.x = context.parent.local(context.mouse.position).x
            context = yield  # >> [wait]

    terminal.run(stop_on='q')
```

<comments>
<tag name="range" color="blue">
`x=(0, 23)` keeps the knob on its track.
</tag>

<tag name="wait" color="green">
Each `yield` waits for the next movement while you hold the button.
</tag>
</comments>

<!-- @code-block-asset name="docs-input-drag" -->

![docs-input-drag](../../assets/examples/docs-input-drag-light.gif#only-light)
![docs-input-drag](../../assets/examples/docs-input-drag-dark.gif#only-dark)

<!-- /@code-block-asset -->

For the mouse wheel, give `scroll=True` and use `on='scroll'`.

## React to pasted text

A hook with `on='paste'` receives all the pasted text at once.

```python
import xnano


with xnano.open(height=2) as terminal:
    label = terminal.write('paste some text')

    @terminal.hook(on='paste')
    def count(context: xnano.Context):
        label.text = f'{len(context.keyboard.pasted)} characters'

    terminal.run(stop_on='q')
```

## Set the keys that stop a program

- `stop_on=` sets the keys that stop the program.
- `end_on=` sets the keys that end one `run()`. The screen stays open for the next
  step.

By default, ++ctrl+c++ also stops the program. If the program does not stop, wait
one second and press ++ctrl+c++ again.

```python
import xnano

with xnano.open(height=2) as terminal:
    label = terminal.write('press enter')
    terminal.run(stop_on='q', end_on='enter')

    if terminal.is_running:
        label.text = 'press q'
        terminal.run(stop_on='q')
```

A hook can also call `context.canvas.stop()`, or remove itself with
`context.hook.remove()`.

!!! note "`alt` keys can look like `escape`"
    Some terminals report ++alt++ with a key as ++escape++ and then the key. If
    your program uses ++escape++ or ++alt++, give `keyboard='disambiguated'` to
    `xnano.open()`.

## Keep values between events with state

**State** holds the values that your program remembers. Describe them in a
dataclass, and give one object to the canvas with `state=`. Hooks change the
values and components draw them. Both use `context.root.state`.

<!-- @code-block name="docs-component-state" type="gif" height=3
wait 0.8
press space
wait 0.6
press space
wait 0.6
press space
wait 1.0
-->
```python
import dataclasses

import xnano


@dataclasses.dataclass
class Game:
    score: int = 0


@xnano.writable
def score(context: xnano.Context) -> str:
    return f'score {context.root.state.score}'  # >> [read]


with xnano.open(height=3, state=Game()) as terminal:
    terminal.write(score)  # >> [write]
    terminal.write('space score · q quit', y='bottom', dim=True)

    @terminal.hook(on='key', keys='space')
    def add(context: xnano.Context):
        context.root.state.score += 10  # >> [change]

    terminal.run(stop_on='q')
```

<comments>
<tag name="read" color="blue">
The component reads `score`. xnano records that it did.
</tag>

<tag name="write" color="pink">
Write the component one time.
</tag>

<tag name="change" color="green">
The hook changes `score`. xnano runs the component again. No code updates the
screen.
</tag>
</comments>

<!-- @code-block-asset name="docs-component-state" -->

![docs-component-state](../../assets/examples/docs-component-state-light.gif#only-light)
![docs-component-state](../../assets/examples/docs-component-state-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Give a component its own hooks

A component can have hooks of its own. `component.hook()` adds the hook to each
place where you write that component. The function receives a second context,
which tells it the arguments of the component.

<!-- @code-block name="docs-component-hook" type="gif" height=4
wait 0.8
click 3 0
wait 0.9
click 3 1
wait 1.0
-->
```python
import xnano
from xnano.components import ComponentContext


@xnano.writable
def choice(context: xnano.Context, drink: str = 'water') -> str:
    return f'[ {drink} ]'


@choice.hook(on="mouse.kind == 'press'")
def pick(context: xnano.Context, component: ComponentContext):
    message.text = f'you picked {component.arguments["drink"]}'


with xnano.open(height=4, mouse=True) as terminal:
    terminal.write(choice(drink='tea'), y=0)
    terminal.write(choice(drink='coffee'), y=1)
    message = terminal.write('click a drink', y=3, width=24)
    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-component-hook" -->

![docs-component-hook](../../assets/examples/docs-component-hook-light.gif#only-light)
![docs-component-hook](../../assets/examples/docs-component-hook-dark.gif#only-dark)

<!-- /@code-block-asset -->

The hook runs only for a click inside the component that the mouse is on.

## Call `run()` and `hook()` without the name `terminal`

Most programs name the canvas with `with xnano.open() as terminal:` and call
`terminal.run()` and `@terminal.hook`. Two other forms are for special cases.

### Get the open canvas with `xnano.active()`

`xnano.active()` returns the canvas that is open now. Use it in code that does not
have the name, such as a function in another file:

```python
import xnano


def wait_for_quit() -> None:
    xnano.active().run(stop_on='q')  # the same call as terminal.run(stop_on='q')


with xnano.open(height=1) as terminal:
    xnano.write('press q')
    wait_for_quit()
```

`xnano` has no `run()` function. Call `run()` on the canvas.

### Attach one hook to several placements with `@xnano.hook`

`@xnano.hook` makes a hook that is not attached to anything. `|` attaches it. Use
this to define a hook once and attach it to several placements:

```python
import xnano


@xnano.hook(on="mouse.kind == 'press'")
def mark(context: xnano.Context):
    context.target.color.fg = 'green'


with xnano.open(height=3, mouse=True) as terminal:
    first = terminal.write('tea')
    second = terminal.write('coffee')
    first | mark
    second | mark
    terminal.run(stop_on='q')
```

`context.target` is the placement that the hook is attached to.

## Where `print()` output goes

While a terminal is open, xnano keeps the text of `print()` and `logging`, and
prints it after the program ends. To read it earlier, call
`take_captured_pieces()`.

```python
import xnano


with xnano.open(height=3) as terminal:
    log = terminal.write('')

    @terminal.hook(on='tick', every=0.1)
    def show(context: xnano.Context):
        for piece in context.screen.output.take_captured_pieces():
            log.text += piece.text

    print('hello from print')
    terminal.run(stop_on='q')
```

!!! warning "Printing on Windows"
    On Windows, xnano does not keep printed text. Do not print while a terminal is
    open.

Next: [Context](context.md).
