---
title: "Overview"
icon: "lucide/compass"
---

# Overview

xnano is a Python library for terminal programs that stay open and respond to
input, such as file managers, system monitors and games. These programs are
called terminal user interfaces, or **TUIs**. xnano draws the screen, reads the
keys and the mouse, and can play sound. It is built on
[ratatui](https://ratatui.rs/), a Rust library for TUIs.

## An example

This program shows a lamp. The space bar turns the lamp on or off, and ++q++
stops the program.

<!-- @code-block name="docs-overview-hello" type="gif" height=4
wait 1.0
press space
wait 1.2
press space
wait 1.2
press space
wait 1.2
-->
```python
import dataclasses

import xnano


@dataclasses.dataclass
class Room:
    is_lit: bool = False


@xnano.writable
def lamp(context: xnano.Context) -> str:
    return '● on' if context.root.state.is_lit else '○ off'


with xnano.open(height=3, state=Room()) as terminal:
    terminal.write(lamp)
    terminal.write('space switch · q quit', y='bottom', dim=True)

    @terminal.hook(on='key', keys='space')
    def switch(context: xnano.Context):
        context.root.state.is_lit = not context.root.state.is_lit

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-overview-hello" -->

![docs-overview-hello](../assets/examples/docs-overview-hello-light.gif#only-light)
![docs-overview-hello](../assets/examples/docs-overview-hello-dark.gif#only-dark)

<!-- /@code-block-asset -->

An xnano program has these parts:

- **Canvas**: `xnano.open(height=3)` opens a grid of **cells**, three rows tall,
  below the shell prompt. Without `height`, the canvas fills the window.
- **Write**: `xnano.write()` puts content on the canvas.
- **Component**: `lamp` is content that you make from a function.
- **Hook**: `switch` runs when you press the space bar.
- **State**: `Room` holds the values that the program remembers. When `is_lit`
  changes, xnano calls `lamp` again.

`as terminal` names the open canvas. `terminal.run(stop_on='q')` waits for events
until you press ++q++.

## Parts of the library

| Part | Purpose |
| --- | --- |
| [Position](core-concepts/writing.md#place-content-at-a-column-and-row){data-preview} and [layers](core-concepts/layout.md#put-content-on-top-with-layer){data-preview} | Set where content goes and which content is on top |
| [Styles](core-concepts/styling.md#set-the-color-of-text){data-preview} | Set the colors and the text format |
| [Components](core-concepts/components.md#return-content-from-a-xnanowritable-component){data-preview} | Make your own content |
| [Hooks](core-concepts/input.md#add-a-hook-with-terminalhook-or-labelhook){data-preview} | React to the keyboard and the mouse |
| [Context](core-concepts/context.md#read-a-key-press-with-contextkeyboard){data-preview} | Find out where a function runs and what happened |
| [Time and effects](core-concepts/time.md#read-the-time-from-the-clock){data-preview} | Run a hook at a time interval, or play an effect, such as a fade |
| [Widgets](going-further/widgets.md#progress-bar-gauge){data-preview} | Draw tables, lists, charts and progress bars |
| [Pixel art](going-further/pixel-art.md#draw-a-picture-from-text-rows){data-preview} | Draw pictures, animations and game scenes in your code |
| [Images](going-further/images.md#load-an-image-file){data-preview} | Show image files |
| [Sound](going-further/sound.md#describe-a-note-with-xnanonote){data-preview} | Play notes and audio files, and read the microphone |
| [AI features](going-further/ai.md#choose-a-model-class-for-your-task){data-preview} | Let a language model work on a canvas |

Image files, sound and AI features need
[optional extras](install.md#install-images-sound-and-ai-extras){data-preview}.

Next: [Installation](install.md).
