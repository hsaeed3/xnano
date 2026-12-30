---
title: "Your First Program"
icon: "lucide/terminal"
---

# Your First Program

This program counts glasses of water. Each press of the space bar adds one glass,
and a bar shows the progress to a goal of 4 glasses.

1. Open the folder that you made in
   [Installation](install.md#3-make-a-folder-for-your-program){data-preview} in
   a text editor.
2. Make a file with the name `water.py`.
3. In each step, replace **all** the text in the file with the new code.
4. Run the file:

<!-- markdownlint-disable MD046 -->

=== "uv (recommended)"

    ```bash
    uv run python water.py
    ```

=== "pip"

    ```bash
    python water.py
    ```

## Step 1: Print text on a canvas

<!-- @code-block name="docs-first-print" type="image" height=3 -->
```python title="water.py"
import xnano

with xnano.new(width=32, height=2) as canvas:
    xnano.write('Water today', bold=True)
    xnano.write('glasses: 0')
    print(canvas.render(format='ansi'))
```

<comments>
<definition term="new" kind="function">Makes a canvas in memory.</definition>
<definition term="write" kind="method">Puts content on the canvas.</definition>
<definition term="render" kind="method">Gives the canvas as text.</definition>
</comments>

<!-- @code-block-asset name="docs-first-print" -->

![docs-first-print](../assets/examples/docs-first-print-light.png#only-light)
![docs-first-print](../assets/examples/docs-first-print-dark.png#only-dark)

<!-- /@code-block-asset -->

A **canvas** is a grid of cells. This one is 32 cells wide and 2 rows tall. Each
`write()` puts its text on the next row. `bold=True` makes the title bold.
`format='ansi'` includes the codes that make your terminal show bold text.

## Step 2: Keep the screen open

<!-- @code-block name="docs-first-open" type="image" height=4 -->
```python title="water.py"
import xnano

with xnano.open(height=4) as terminal:
    terminal.write('Water today', bold=True)
    terminal.write('glasses: 0')
    terminal.write('q quit', y='bottom', dim=True)
    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-first-open" -->

![docs-first-open](../assets/examples/docs-first-open-light.png#only-light)
![docs-first-open](../assets/examples/docs-first-open-dark.png#only-dark)

<!-- /@code-block-asset -->

- `xnano.open(height=4)` shows a canvas on 4 rows of your window. The code names
  it `terminal`.
- `y='bottom'` puts the hint line on the last row.
- `run()` keeps the program open. `stop_on='q'` ends it when you press ++q++.
  ++ctrl+c++ also ends it.

!!! tip "The canvas name"
    `as terminal` names the open canvas. `terminal.write()` puts content on it,
    and `terminal.run()` keeps it open. `xnano.write()` does the same work as
    `terminal.write()`.

## Step 3: Draw the count with a component

A **component** is content that you make from a function. Add the decorator, and
write the function in the same way as text.

<!-- @code-block name="docs-first-component" type="image" height=4 -->
```python title="water.py"
import xnano


@xnano.writable  # >> [component]
def total():
    return 'glasses: 0'


with xnano.open(height=4) as terminal:
    terminal.write('Water today', bold=True)
    terminal.write(total)
    terminal.write('q quit', y='bottom', dim=True)
    terminal.run(stop_on='q')
```

<comments>
<tag name="component" color="blue">
`@xnano.writable` says that this function makes content. xnano calls it for you.
</tag>
</comments>

<!-- @code-block-asset name="docs-first-component" -->

![docs-first-component](../assets/examples/docs-first-component-light.png#only-light)
![docs-first-component](../assets/examples/docs-first-component-dark.png#only-dark)

<!-- /@code-block-asset -->

## Step 4: Count key presses with a hook

A **hook** is a function that xnano calls when something happens. This program
needs one that counts key presses. The component then draws the count.

<!-- @code-block name="docs-first-count" type="gif" height=4
wait 0.8
press space
wait 0.5
press space
wait 0.5
press space
wait 1.4
-->
```python title="water.py"
import dataclasses

import xnano


@dataclasses.dataclass
class Water:
    glasses: int = 0


@xnano.writable
def total(context: xnano.Context) -> str:
    return f'glasses: {context.root.state.glasses}'  # >> [read]


with xnano.open(height=4, state=Water()) as terminal:
    terminal.write('Water today', bold=True)
    terminal.write(total)
    terminal.write('space drink · q quit', y='bottom', dim=True)

    @terminal.hook(on='key', keys='space')  # >> [hook]
    def drink(context: xnano.Context):
        context.root.state.glasses += 1

    terminal.run(stop_on='q')  # >> [attach]
```

<comments>
<tag name="read" color="blue">
The component now reads the count. It takes `context`, which xnano gives to it.
</tag>

<tag name="hook" color="pink">
This hook runs when you press the space bar. It changes the count and nothing
else.
</tag>

<tag name="attach" color="green">
`terminal.run()` keeps the program open and runs your hooks until you press
++q++.
</tag>
</comments>

<!-- @code-block-asset name="docs-first-count" -->

![docs-first-count](../assets/examples/docs-first-count-light.gif#only-light)
![docs-first-count](../assets/examples/docs-first-count-dark.gif#only-dark)

<!-- /@code-block-asset -->

- `Water` is a
  [**state**](core-concepts/input.md#keep-values-between-events-with-state){data-preview}
  class.
  `state=Water()` gives the canvas one object of it, with `glasses` at `0`.
- The hook changes `glasses`.
- xnano recorded that `total` reads `glasses`, so it calls `total` again. You
  write no code to update the screen.

## Step 5: Add a progress bar with a widget

A **widget** is ready-made content. A `Gauge` is a bar with a percentage. To draw
the count and the bar together, use a **renderable** component. It writes each
piece on its own `context.screen`.

<!-- @code-block name="docs-first-bar" type="gif" height=4
wait 0.8
press space
wait 0.5
press space
wait 0.5
press space
wait 1.4
-->
```python title="water.py"
import dataclasses

import xnano
from xnano.widgets import Gauge

GOAL = 4


@dataclasses.dataclass
class Water:
    glasses: int = 0


@xnano.renderable
def tracker(context: xnano.Context) -> None:
    glasses = context.root.state.glasses
    context.screen.write(f'glasses: {glasses}')
    context.screen.write(Gauge(min(glasses / GOAL, 1.0)), width=32)  # >> [bar]


with xnano.open(height=4, state=Water()) as terminal:
    terminal.write('Water today', bold=True)
    terminal.write(tracker)
    terminal.write('space drink · q quit', y='bottom', dim=True)

    @terminal.hook(on='key', keys='space')
    def drink(context: xnano.Context):
        context.root.state.glasses += 1

    terminal.run(stop_on='q')
```

<comments>
<tag name="bar" color="amber">
The number for a `Gauge` goes from 0 (empty) to 1 (full). `min()` stops it at
full.
</tag>
</comments>

<!-- @code-block-asset name="docs-first-bar" -->

![docs-first-bar](../assets/examples/docs-first-bar-light.gif#only-light)
![docs-first-bar](../assets/examples/docs-first-bar-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Step 6: Show a message when you reach the goal

The component chooses what to write. The hook starts an effect when you reach the
goal.

<!-- @code-block name="docs-first-goal" type="gif" height=4
wait 0.8
press space
wait 0.5
press space
wait 0.5
press space
wait 0.5
press space
wait 1.4
-->
```python title="water.py"
import dataclasses

import xnano
from xnano.widgets import Gauge

GOAL = 4


@dataclasses.dataclass
class Water:
    glasses: int = 0


@xnano.renderable
def tracker(context: xnano.Context) -> None:
    glasses = context.root.state.glasses
    if glasses < GOAL:
        context.screen.write(f'glasses: {glasses}')
    else:
        context.screen.write('Goal reached!', foreground='green')  # >> [done]
    context.screen.write(Gauge(min(glasses / GOAL, 1.0)), width=32)


with xnano.open(height=4, state=Water()) as terminal:
    terminal.write('Water today', bold=True)
    progress = terminal.write(tracker)  # >> [keep]
    terminal.write('space drink · q quit', y='bottom', dim=True)

    @terminal.hook(on='key', keys='space')
    def drink(context: xnano.Context):
        context.root.state.glasses += 1
        if context.root.state.glasses == GOAL:
            progress.fx.sweep_in(color='cyan', duration_milliseconds=600)  # >> [effect]

    terminal.run(stop_on='q')
```

<comments>
<tag name="done" color="green">
At the goal, the component writes a green message.
</tag>

<tag name="effect" color="purple">
An **effect** is a short animation. This one sweeps the component into view.
</tag>

<tag name="keep" color="blue">
`write()` returns a **placement**, the object that controls the content on the
screen. Keep it, so that the hook can start an effect on it.
</tag>
</comments>

<!-- @code-block-asset name="docs-first-goal" -->

![docs-first-goal](../assets/examples/docs-first-goal-light.gif#only-light)
![docs-first-goal](../assets/examples/docs-first-goal-dark.gif#only-dark)

<!-- /@code-block-asset -->

Next: [Writing Content](core-concepts/writing.md).
