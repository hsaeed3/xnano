---
title: "Testing"
icon: "lucide/flask-conical"
---

# Testing

You can test a program without a terminal. `xnano.new()` makes a canvas in
memory with the same screen, keys, mouse and clock as a real one. A test writes,
presses keys, moves the clock and reads the screen.

## Structure a program so that a test can run it

Put the code that builds the screen in a function that takes a canvas.

```python title="counter.py"
import xnano


def build() -> None:
    xnano.write('count 0')  # writes on the open canvas
    xnano.write('q quit', y='bottom', dim=True)


if __name__ == '__main__':
    with xnano.open(height=3) as terminal:
        build()
        terminal.run(stop_on='q')
```

Save the program as `counter.py`. The test imports `build`, makes a canvas in
memory and reads the screen.

```python
import xnano

from counter import build

with xnano.new(width=24, height=3) as canvas:
    build()
    assert canvas.render().splitlines()[0] == 'count 0'
```

## Press keys and click in a test

A test sends key and mouse events to a canvas in memory:

1. `Event.key_press()` makes a key event, and `Event.mouse_event()` makes a mouse
   event.
2. `canvas.push()` adds the event to the canvas.
3. `canvas.deliver_events()` runs the hooks for it.

```python
import xnano
from xnano.events import Event


with xnano.new(width=24, height=1) as canvas:
    label = xnano.write('off')

    @canvas.hook(on='key', keys='space')
    def toggle():
        label.text = 'on'

    canvas.push(Event.key_press('space'))
    canvas.deliver_events()
    assert label.text == 'on'
```

## Move the clock in a test

The [clock](../core-concepts/time.md#read-the-time-from-the-clock){data-preview}
of a canvas in memory
moves **only when you move it**, so a test does not wait.

```python
import xnano


@xnano.writable
def elapsed(context: xnano.Context) -> str:
    return f'{round(context.clock.elapsed_seconds)} s'


with xnano.new(width=24, height=1) as canvas:
    xnano.write(elapsed)
    canvas.clock.sleep(3)
    assert canvas.render() == '3 s'
```

## Test colors, images and sound

`render()` gives only characters. To check other output, use these:

| Output | Code |
| --- | --- |
| The color of a placement | `label.color.fg` |
| An image of the frame | `canvas.render(format='png')` |
| The sound that the canvas played | `canvas.speaker.render()` |

A canvas in memory has no sound device, so it records the sound.

Next: [AI Features](ai.md).

*[placement]: The object that controls content on a canvas.
*[hooks]: Functions that xnano calls when an event occurs.
*[frame]: One complete drawing of the screen.
