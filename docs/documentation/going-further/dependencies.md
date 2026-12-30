---
title: "Dependencies and Async Hooks"
icon: "lucide/plug"
---

# Dependencies and Async Hooks

A larger program uses objects such as a database, and does work that takes time.

## Share objects with hooks through dependencies

**Dependencies** are objects that every hook can use, such as a database.

<!-- @code-block name="docs-component-deps" type="image" height=3 -->
```python
import dataclasses

import xnano


@dataclasses.dataclass
class Settings:
    user: str


@xnano.writable
def greeting(context: xnano.Context[Settings]) -> str:
    return f'Hi, {context.deps.user}'


with xnano.new(width=20, height=1, deps=Settings(user='Ada')) as canvas:
    xnano.write(greeting)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-component-deps" -->

![docs-component-deps](../../assets/examples/docs-component-deps-light.png#only-light)
![docs-component-deps](../../assets/examples/docs-component-deps-dark.png#only-dark)

<!-- /@code-block-asset -->

## Do slow work in an `async def` hook

**A hook must be quick**, because the screen does not change while it runs. Write
slow work as an `async def` hook. The screen continues to change while that hook
waits.

`after=0.1` runs the hook one time, after 0.1 seconds.

<!-- @code-block name="docs-component-slow" type="gif" height=3
wait 2.8
-->
```python
import asyncio

import xnano


with xnano.open(height=1) as terminal:
    label = terminal.write('loading...')

    @terminal.hook(on='tick', after=0.1)
    async def load():
        await asyncio.sleep(1.5)
        label.text = 'loaded'

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-component-slow" -->

![docs-component-slow](../../assets/examples/docs-component-slow-light.gif#only-light)
![docs-component-slow](../../assets/examples/docs-component-slow-dark.gif#only-dark)

<!-- /@code-block-asset -->

!!! note "Canvases in memory"
    To use an `async def` hook on a canvas from `xnano.new()`, open the canvas
    with `async with` inside an `async` function. Outside one, give
    `realtime=True` to `xnano.new()`.

[`xnano.open_async()`][xnano.open_async]{data-preview} opens a terminal
from your own `async` program.

Next: [Pixel Art](pixel-art.md).

*[canvas]: The grid of cells that a program writes on.
