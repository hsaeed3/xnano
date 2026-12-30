---
title: "AI Features"
icon: "lucide/sparkles"
---

# AI Features

[`xnano.ai`][xnano.ai]{data-preview} lets a language model work on a canvas.
Install it with `pip install "xnano[ai]"`. It needs **Python 3.11 or newer**.

## Choose a model class for your task

| Model class | Task |
| --- | --- |
| `ChoiceModel`, `JudgeModel` | Picks an option, or judges a statement |
| `StateModel` | Moves your state to the next value |
| `TextModel` | Writes and streams text |
| `ArtModel` | Makes and edits pixel art |
| `ComponentModel` | Writes a component as a program |
| `MusicModel` | Writes melodies |

## Try AI features without an account

A **scripted model** gives answers that you write in the code, so it needs no
account and no network. These models are in `xnano.ai.testing`. In this example,
`@hero.hook` attaches the hook to one placement.

```python
import xnano
from xnano.ai import ChoiceModel
from xnano.ai.testing import ScriptedDecisionModel
from xnano.events import Event

pick = ChoiceModel(ScriptedDecisionModel({'response': 'wave'}))


with xnano.new(width=20, height=2) as canvas:
    hero = xnano.write('hero')

    @hero.hook(on='key', keys='enter')
    def react(context: xnano.Context) -> None:
        decision = pick.choose(context, {'wave': 'greet the player', 'hide': 'run away'})
        hero.text = f'hero: {decision.choice}'

    canvas.push(Event.key_press('enter'))
    canvas.clock.step()
    print(canvas.render())
```

To use a real model, give a model name in place of the scripted model. The
[`xnano.ai`][xnano.ai]{data-preview} reference lists the names and the settings.

## Run model code in a sandbox

Code that a model writes runs in a
[sandbox](../../api-reference/xnano/sandbox.md#xnano.sandbox){data-preview}. The
code can draw on the canvas. It **cannot** read your files, use the network or
reach your program.

The sandbox needs Monty, which `xnano[ai]` includes. `xnano[monty]` installs it
alone.

*[canvas]: The grid of cells that a program writes on.
*[placement]: The object that controls content on a canvas.
*[hook]: A function that xnano calls when an event occurs.
