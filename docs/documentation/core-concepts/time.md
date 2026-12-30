---
title: "Time and Effects"
icon: "lucide/timer"
---

# Time and Effects

Hooks can run at a time interval, and effects animate content.

## Read the time from the clock

Every canvas has a **clock**. It counts the seconds since the canvas started.

- `clock.pause()` stops the clock.
- `clock.resume()` starts it again.

## Run a hook again and again with `every=`

`every=` is a number of seconds. The [hook](input.md#hooks){data-preview} runs
again each time they pass. `context.clock.elapsed_seconds` is the time since the
program started. It does not count the time that the clock was paused.

<!-- @code-block name="docs-time-every" type="gif" height=3
wait 4.2
-->
```python
import xnano


with xnano.open(height=1) as terminal:
    label = terminal.write('0')

    @terminal.hook(on='tick', every=1.0)
    def count(context: xnano.Context):
        label.text = str(round(context.clock.elapsed_seconds))

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-time-every" -->

![docs-time-every](../../assets/examples/docs-time-every-light.gif#only-light)
![docs-time-every](../../assets/examples/docs-time-every-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Run a hook once after a delay with `after=`

`after=` is a number of seconds. A hook with `on='tick'` and `after=` runs one time,
when they have passed.

<!-- @code-block name="docs-time-after" type="gif" height=3
wait 3.2
-->
```python
import xnano


with xnano.open(height=1) as terminal:
    label = terminal.write('wait...')

    @terminal.hook(on='tick', after=2.0)
    def finish():
        label.text = 'done'

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-time-after" -->

![docs-time-after](../../assets/examples/docs-time-after-light.gif#only-light)
![docs-time-after](../../assets/examples/docs-time-after-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Move content with a clock expression

An **expression** is a value that xnano calculates again each time it draws the
screen. `terminal.clock * 10` is an expression, so the position changes without a
hook.

<!-- @code-block name="docs-time-moving" type="gif" height=3
wait 3.5
-->
```python
import xnano

with xnano.open(height=1) as terminal:
    terminal.write('→', x=(terminal.clock * 10) % 30)  # >> [math]
    terminal.run(stop_on='q')
```

<comments>
<tag name="math" color="amber">
The arrow moves 10 cells each second. `% 30` sends it back to column 0 after
column 29.
</tag>
</comments>

<!-- @code-block-asset name="docs-time-moving" -->

![docs-time-moving](../../assets/examples/docs-time-moving-light.gif#only-light)
![docs-time-moving](../../assets/examples/docs-time-moving-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Animate content with an effect

An **effect** is a short animation. Start one from the `fx` of a placement.
`duration_milliseconds=800` makes it last 0.8 seconds. These examples repeat
every 1.5 seconds so that you can watch.

### Fade content in

`fade_from()` starts at one color and changes to the colors of the content.

<!-- @code-block name="docs-time-fade" type="gif" height=3
wait 4.0
-->
```python
import xnano


with xnano.open(height=3) as terminal:
    card = terminal.write('hello there', border='rounded')

    @terminal.hook(on='tick', every=1.5)
    def play():
        card.fx.fade_from(foreground='black', duration_milliseconds=800)

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-time-fade" -->

![docs-time-fade](../../assets/examples/docs-time-fade-light.gif#only-light)
![docs-time-fade](../../assets/examples/docs-time-fade-dark.gif#only-dark)

<!-- /@code-block-asset -->

### Sweep content into view

`sweep_in()` moves a band of color across and shows the content behind it.

<!-- @code-block name="docs-time-sweep" type="gif" height=3
wait 4.0
-->
```python
import xnano


with xnano.open(height=3) as terminal:
    card = terminal.write('hello there', border='rounded')

    @terminal.hook(on='tick', every=1.5)
    def play():
        card.fx.sweep_in(color='cyan', duration_milliseconds=800)

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-time-sweep" -->

![docs-time-sweep](../../assets/examples/docs-time-sweep-light.gif#only-light)
![docs-time-sweep](../../assets/examples/docs-time-sweep-dark.gif#only-dark)

<!-- /@code-block-asset -->

### Build content cell by cell

`coalesce()` shows the content cell by cell.

<!-- @code-block name="docs-time-coalesce" type="gif" height=3
wait 4.0
-->
```python
import xnano


with xnano.open(height=3) as terminal:
    card = terminal.write('hello there', border='rounded')

    @terminal.hook(on='tick', every=1.5)
    def play():
        card.fx.coalesce(duration_milliseconds=800)

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-time-coalesce" -->

![docs-time-coalesce](../../assets/examples/docs-time-coalesce-light.gif#only-light)
![docs-time-coalesce](../../assets/examples/docs-time-coalesce-dark.gif#only-dark)

<!-- /@code-block-asset -->

### Other effects

These effects are also on the `fx` of a placement.

| Effect | Result |
| --- | --- |
| `fade_from`, `fade_to` | Starts at a color, or ends at a color |
| `dissolve`, `coalesce` | Takes content apart, or puts it together |
| `sweep_in`, `sweep_out` | Shows or hides behind a band of color |
| `slide_in`, `slide_out` | Moves content in or out |
| `hsl_shift`, `lighten`, `darken`, `saturate` | Changes the colors |

`terminal.fx` puts an effect on the whole canvas. All effects are in
[`xnano.effects`][xnano.effects]{data-preview}.

To stop an effect early, call `cancel()` on the value that the effect method
returns.

!!! tip "Effect length"
    Use an effect to show that something changed. When a key press starts the
    effect, make it last 150 to 300 milliseconds.

Next: [Widgets](../going-further/widgets.md).

*[cell]: One character position on the screen, with its style.
*[placement]: The object that controls content on a canvas.
