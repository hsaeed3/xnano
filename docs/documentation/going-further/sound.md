---
title: "Sound"
icon: "lucide/music"
---

# Sound

xnano plays notes, melodies and sound files through the **speaker** of a canvas,
and measures sound with its **microphone**. Sound needs the `audio`
[extra](../install.md#install-images-sound-and-ai-extras){data-preview}:

```bash
pip install "xnano[audio]"
```

## Play a sound

`speaker.play()` plays a sound and returns immediately. The program continues
while the sound plays. Two sounds that you play at the same time mix.

```python
import xnano

with xnano.open(height=2) as terminal:
    terminal.write('space plays a note · q quit')

    @terminal.hook(on='key', keys='space')
    def ring(context: xnano.Context):
        if context.speaker.is_available:
            context.speaker.play('C5', instrument='bell')

    terminal.run(stop_on='q')
```

- Use `terminal.speaker` in the program, and `context.speaker` in a hook or a
  component.
- `xnano.play()` is a shorter form. It uses the canvas that is open.

!!! note "Computers without sound"
    A server or a remote shell can have no sound device. `speaker.play()` then
    raises `TerminalAudioUnavailableError`. Check `speaker.is_available` before
    you play.

`play()` accepts many kinds of sound:

| Sound | Example |
| --- | --- |
| A note name | `'C4'`, `'F#3'`, `'Bb5'` |
| A MIDI number, from `0` to `127` | `60`, which is the same as `'C4'` |
| A frequency | `440.0` or `'440hz'` |
| A [note or a chord](#describe-a-note-with-xnanonote) | `xnano.Note('C4', beats=2)` |
| A [melody](#write-a-melody-as-text) | `'C4 E4 G4:2'` |
| A [sound file](#play-a-sound-file) | `xnano.load_audio('door.wav')` |
| A [component](#make-a-sound-component) | A function with `@xnano.playable` |
| The name of a [registered sound](#use-a-sound-again-by-name) | `'door'` |
| A list of these | `['C4', 'E4', chord]`, one after the other |

## Describe a note with `xnano.Note`

`xnano.Note` is one note and how it sounds. A note is a value. You can make it
at the top of a file and play it later.

```python
import xnano

bell = xnano.Note('C5', beats=0.5, instrument='bell')
chord = xnano.Note(('C4', 'E4', 'G4'), beats=2, instrument='electric_piano')

with xnano.open(height=1) as terminal:
    terminal.write('q quit')
    if terminal.speaker.is_available:
        terminal.speaker.play([bell, bell, chord])
    terminal.run(stop_on='q')
```

| Argument | Meaning | Default |
| --- | --- | --- |
| `pitch` | A note name, a MIDI number, or a tuple of them for a chord | Required |
| `beats` | How long to hold the note. See [Tempo](#set-the-tempo-in-beats-per-minute). | `1.0` |
| `instrument` | An [instrument](#choose-an-instrument) | `'piano'` |
| `velocity` | How hard to play the note, from `0.0` to `1.0` | `0.8` |
| `effects` | [Sound effects](#add-echo-and-other-sound-effects) | None |
| `symbol` | A [name](#use-a-sound-again-by-name) for the note | None |

A note name is a letter, then `#` or `b` if necessary, then an octave. `C4` is
the C in the middle of a piano.

This program is a small piano. The hook finds the note for the key:

<!-- @code-block name="docs-sound-piano" type="gif" height=6
wait 0.6
press a
wait 0.5
press d
wait 0.5
press g
wait 1.2
-->
```python
import xnano

NOTES = {'a': 'C4', 's': 'D4', 'd': 'E4', 'f': 'F4', 'g': 'G4', 'h': 'A4'}

with xnano.open(height=5) as terminal:
    keys = {}
    for column, (key, note) in enumerate(NOTES.items()):
        keys[key] = terminal.write(
            f' {key} \n{note}', x=column * 6, y=0, border='rounded'
        )
    terminal.write('a s d f g h play · q quit', y='bottom', dim=True)

    @terminal.hook(on='key', keys=list(NOTES))
    def play(context: xnano.Context):
        key = context.keyboard.key
        keys[key].fx.fade_from(foreground='cyan', duration_milliseconds=300)
        if context.speaker.is_available:
            context.speaker.play(NOTES[key], beats=0.5)

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-sound-piano" -->

![docs-sound-piano](../../assets/examples/docs-sound-piano-light.gif#only-light)
![docs-sound-piano](../../assets/examples/docs-sound-piano-dark.gif#only-dark)

<!-- /@code-block-asset -->

## Write a melody as text

A melody is text with a space between the notes.

| Text | Result |
| --- | --- |
| `E4` | Holds the note for one beat |
| `E4:2`, `E4:0.5` | Holds the note for two beats, or half a beat |
| `rest`, `rest:2` | Adds a silence. `-` is the same as `rest`. |
| `C4+E4+G4` | Plays the notes together |

You can put `|` between bars to make the text easier to read. It makes no sound.

```python
import xnano

with xnano.open(height=1) as terminal:
    terminal.write('q quit')
    if terminal.speaker.is_available:
        terminal.speaker.play('C4 D4 E4:2 | rest C4+E4+G4:2', instrument='marimba')
    terminal.run(stop_on='q')
```

Text uses the tempo of the canvas. `xnano.audio.Melody` has its own tempo,
`bpm`, and you can read its notes. This example draws a melody. Each column is a
quarter of a beat, and each row is one pitch:

<!-- @code-block name="docs-sound-melody" type="image" height=9 -->
```python
import xnano
from xnano.audio import Melody

melody = Melody('C4 D4 E4 F4 G4:2 E4+G4:2', bpm=100)
notes = melody.score.notes
highest = max(note.pitch for note in notes)

with xnano.new(width=40, height=8) as canvas:
    for note in notes:
        xnano.write(
            note.name.ljust(round(note.duration_beats * 4) - 1),
            x=round(note.start_beats * 4),
            y=highest - note.pitch,
            foreground='cyan',
            reverse=True,
        )
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-sound-melody" -->

![docs-sound-melody](../../assets/examples/docs-sound-melody-light.png#only-light)
![docs-sound-melody](../../assets/examples/docs-sound-melody-dark.png#only-dark)

<!-- /@code-block-asset -->

- `melody.length_beats` and `melody.duration_seconds` are its length.
- `melody.score` has methods that return a changed melody, such as
  `transposed(12)`, `repeated(2)`, `followed_by(other)` and
  `layered_with(other)`. Give the result to `play()`. All methods are in
  [`TerminalMelody`][xnano_audio.TerminalMelody]{data-preview}.

## Choose an instrument

`instrument=` takes one of these names. xnano makes the sounds itself, so there
are no files to install.

| Group | Names |
| --- | --- |
| Keys | `piano`, `electric_piano`, `organ` |
| Bells and bars | `bell`, `marimba` |
| Strings | `guitar`, `electric_guitar`, `pluck`, `bass`, `strings` |
| Synthesizers | `synth`, `pad` |
| Waves | `sine`, `square`, `saw`, `triangle` |
| Drums | `kick`, `snare`, `hihat`, `open_hat`, `clap`, `tom`, `cowbell` |

A drum has its own length, so `beats` does not make it longer. The list
`xnano.audio.instrument_names()` has all the names. This program plays each one:

```python
import itertools

import xnano
from xnano.audio import instrument_names

names = itertools.cycle(instrument_names())

with xnano.open(height=2) as terminal:
    label = terminal.write('space next instrument · q quit')

    @terminal.hook(on='key', keys='space')
    def play_next(context: xnano.Context):
        label.text = next(names)
        if context.speaker.is_available:
            context.speaker.play('C4 E4 G4', instrument=label.text, beats=0.5)

    terminal.run(stop_on='q')
```

## Set the volume and left or right position

These arguments of `play()` change one sound:

| Argument | Meaning | Default |
| --- | --- | --- |
| `volume` | How loud, from `0.0` to `1.0` | `1.0` |
| `pan` | From `-1.0` (left) to `1.0` (right) | `0.0` |
| `beats`, `instrument`, `velocity`, `effects` | Replace the same value of a `Note` | |
| `at_beat` | Waits for a [beat](#start-a-sound-exactly-on-a-beat) | Starts now |

```python
import xnano

with xnano.open(height=1) as terminal:
    terminal.write('← left · → right · q quit')

    @terminal.hook(on='key', keys=['left', 'right'])
    def play(context: xnano.Context):
        side = -1.0 if context.keyboard.key == 'left' else 1.0
        if context.speaker.is_available:
            context.speaker.play('A4', instrument='pluck', volume=0.6, pan=side)

    terminal.run(stop_on='q')
```

`volume` makes the finished sound quieter. `velocity` changes how the instrument
is played: with some instruments, such as `piano`, a high velocity also sounds
brighter.

## Add echo and other sound effects

A **sound effect** changes how a sound is heard, for example with an echo. You
can add it in two places.

`speaker.fx` changes every sound that you play after it. `speaker.fx.clear()`
removes the effects. A sound that already plays does not change.

```python
import xnano

with xnano.open(height=1) as terminal:
    terminal.write('q quit')
    terminal.speaker.fx.low_pass(cutoff=900)
    terminal.speaker.fx.reverb(room=0.9, mix=0.5)
    if terminal.speaker.is_available:
        terminal.speaker.play('C4 G4 C5', instrument='synth')
    terminal.run(stop_on='q')
```

`effects=` changes one note or one call. Each effect is a dictionary, and `kind`
is `audio.` and the name of the effect. The order is important: the second
effect changes the result of the first.

```python
import xnano

echo = {'kind': 'audio.delay', 'time_milliseconds': 300, 'feedback': 0.5}
ping = xnano.Note('E5', beats=0.25, instrument='bell', effects=[echo])

with xnano.open(height=1) as terminal:
    terminal.write('q quit')
    if terminal.speaker.is_available:
        terminal.speaker.play(ping)
    terminal.run(stop_on='q')
```

| Effect | Result | Arguments and defaults |
| --- | --- | --- |
| `reverb` | Sounds as if in a room | `room=0.5`, `damping=0.5`, `mix=0.25` |
| `delay` | Repeats as an echo | `time_milliseconds=250`, `feedback=0.4`, `mix=0.35` |
| `low_pass` | Removes high sound | `cutoff=1200` in hertz, `resonance=0.707` |
| `high_pass` | Removes low sound | `cutoff=400` in hertz, `resonance=0.707` |
| `distortion` | Sounds rough | `drive=4.0` |
| `tremolo` | Changes the volume up and down | `rate_hertz=5.0`, `depth=0.5` |
| `bit_crush` | Sounds like an old computer | `bits=8`, `downsample=4` |

`mix` is the amount of the effect in the result, from `0.0` to `1.0`. In a hook,
`context.fx` adds an effect to the sounds that this hook plays.

## Play a sound file

`xnano.load_audio()` reads WAV, MP3, FLAC, Ogg Vorbis and MP4/AAC files. For
your own file, write `xnano.load_audio('door.wav')`. It also accepts the `bytes`
of a file.

The result is an `Audio` value. xnano changes stereo to mono, and keeps the
whole sound in memory. Load a file before the program draws, not in a hook.

| Name | Value |
| --- | --- |
| `audio.duration_milliseconds` | The length |
| `audio.peak` | The loudest sample. `0.0` is silence. |
| `audio.sample_rate` | The number of samples in one second |
| `audio.samples()` | The samples as a list of numbers, from `-1.0` to `1.0` |

### Use a sound again by name

`symbol=` registers a sound under a name. Then `play('door')` plays it from
every part of the program. `load_audio()`, `Note`, `Melody` and
`Audio.from_samples()` all take `symbol=`.

```python
import xnano

xnano.Note('C2', instrument='kick', symbol='door')

with xnano.open(height=1) as terminal:
    terminal.write('q quit')
    if terminal.speaker.is_available:
        terminal.speaker.play('door')
    terminal.run(stop_on='q')
```

## Make a sound from numbers

`Audio.from_samples()` makes a sound from numbers. A **sample** is one number
from `-1.0` to `1.0`, and one second has 44100 of them. This example makes a
tone that falls, and draws it with a
[sparkline](widgets.md#small-chart-sparkline){data-preview}:

<!-- @code-block name="docs-sound-samples" type="image" height=5 -->
```python
import math

import xnano
from xnano.widgets import Sparkline

RATE = 44100
samples = [
    math.sin(2 * math.pi * 440 * index / RATE) * (1 - index / RATE)
    for index in range(RATE)
]
tone = xnano.Audio.from_samples(samples, symbol='falling')
levels = tone.terminal_sound.envelope(40)

with xnano.new(width=40, height=4) as canvas:
    xnano.write(Sparkline([round(level * 100) for level in levels]), width=40, height=4)
    print(canvas.render(format='ansi'))
```

<!-- @code-block-asset name="docs-sound-samples" -->

![docs-sound-samples](../../assets/examples/docs-sound-samples-light.png#only-light)
![docs-sound-samples](../../assets/examples/docs-sound-samples-dark.png#only-dark)

<!-- /@code-block-asset -->

`tone.terminal_sound` has the methods to edit a sound. `envelope(40)` returns 40
loudness values for a drawing. `with_effects()` returns a sound with effects,
and `TerminalSound.mix()` puts sounds on top of each other. To cut or reverse a
sound, change the list of samples.

```python
import xnano
from xnano_audio import TerminalAudioEffect, TerminalSound, render_note

low = render_note('bass', 'C2', duration_milliseconds=800)
high = render_note('bell', 'G5').with_effects([TerminalAudioEffect.reverb(room=0.8)])

# each layer is a sound, its start in seconds and its volume
mixed = xnano.Audio(
    TerminalSound.mix([(low, 0.0, 1.0), (high, 0.25, 0.5)], duration_seconds=1.5)
)
backward = xnano.Audio.from_samples(mixed.samples()[::-1])
```

`render_note()` makes the sound of one note. It does not play it.

## Stop a sound that is playing

`speaker.play()` returns a handle, which can stop the sound.

- `handle.is_finished` tells you if the sound is over.
- `handle.remove()` cancels a sound that waits for its
  [beat](#start-a-sound-exactly-on-a-beat), and stops a [sound component](#make-a-sound-component)
  that repeats.

On an open terminal, a sound that has started always plays to its end. To pause,
stop or fade a long recording, use [a recording that you can
control](#pause-and-fade-a-long-recording).

## Set the tempo in beats per minute

A **beat** is the unit of time for music. `bpm` is the number of beats in one
minute. The default is `120`, so one beat is half a second. Give `bpm=` to
`xnano.open()`, or set `terminal.clock.bpm` while the program runs.

`on='beat'` runs a hook on each beat, and `every=0.5` runs it two times in each
beat. This drum machine plays one column of its pattern each time:

<!-- @code-block name="docs-sound-drums" type="gif" height=6
wait 4.0
-->
```python
import itertools

import xnano

PATTERN = {
    'kick': 'x...x...',
    'snare': '..x...x.',
    'hihat': 'xxxxxxxx',
}
steps = itertools.cycle(range(8))

with xnano.open(height=5, bpm=100) as terminal:
    for row, (name, line) in enumerate(PATTERN.items(), start=1):
        terminal.write(f'{name:<8}{line}', y=row)
    marker = terminal.write('▼', x=8, y=0, foreground='yellow')

    @terminal.hook(on='beat', every=0.5)
    def play_step(context: xnano.Context):
        step = next(steps)
        marker.x = 8 + step
        for name, line in PATTERN.items():
            if line[step] == 'x' and context.speaker.is_available:
                context.speaker.play('C3', instrument=name)

    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-sound-drums" -->

![docs-sound-drums](../../assets/examples/docs-sound-drums-light.gif#only-light)
![docs-sound-drums](../../assets/examples/docs-sound-drums-dark.gif#only-dark)

<!-- /@code-block-asset -->

### Start a sound exactly on a beat

A hook runs when a frame is drawn, so its sound can be some milliseconds late.
For exact timing, play the sound early and give it `at_beat=`. The sound device
then starts the sound on that beat.

`at_beat` counts on the **beat clock**, `terminal.clock.beats`. The clock starts
at beat `0` when you call `start()`, or when you first use `at_beat`.

<!-- @code-block name="docs-sound-beats" type="gif" height=4
wait 4.0
-->
```python
import xnano

with xnano.open(height=2, bpm=90) as terminal:
    beats = terminal.clock.beats
    terminal.write('●', x=(beats.position % 4) * 8, foreground='cyan')
    terminal.write('|       |       |       |', y=1, dim=True)
    beats.start()

    if terminal.speaker.is_available:
        for beat in range(16):
            pitch = 'C5' if beat % 4 == 0 else 'C4'
            terminal.speaker.play(pitch, instrument='marimba', at_beat=beat)
    terminal.run(stop_on='q')
```

<!-- @code-block-asset name="docs-sound-beats" -->

![docs-sound-beats](../../assets/examples/docs-sound-beats-light.gif#only-light)
![docs-sound-beats](../../assets/examples/docs-sound-beats-dark.gif#only-dark)

<!-- /@code-block-asset -->

- `beats.position` is an
  [expression](../core-concepts/time.md#move-content-with-a-clock-expression){data-preview},
  so the dot
  moves without a hook.
- `beats.pause()` stops the beat clock, and `beats.resume()` continues it.
- `beats.stop()` returns it to beat `0`.

## Make a sound component

`@xnano.playable` makes a component from a function that returns a sound. It can
take arguments, in the same way as a [component that
draws](../core-concepts/components.md#give-arguments-to-a-component){data-preview}.
Use it for
sounds that you calculate.

```python
import xnano


@xnano.playable
def arpeggio(context: xnano.Context, root: int = 60) -> list[xnano.Note]:
    return [xnano.Note(root + step, beats=0.25) for step in (0, 4, 7, 12)]


with xnano.open(height=1) as terminal:
    terminal.write('q quit')
    if terminal.speaker.is_available:
        terminal.speaker.play(arpeggio(root=67))
    terminal.run(stop_on='q')
```

If the function reads a value that changes, such as the time or the
[state](../core-concepts/input.md#keep-values-between-events-with-state){data-preview},
xnano calls it again on
a beat after the change, and plays the new result. `handle.remove()` stops this.
A function that reads nothing plays one time.

In this example, the function reads `root`. Each press of ++space++ changes
`root`, and the new note plays on the next beat:

```python
import dataclasses

import xnano


@dataclasses.dataclass
class Song:
    root: int = 48


@xnano.playable
def bass_note(context: xnano.Context) -> xnano.Note:
    return xnano.Note(context.root.state.root, instrument='bass')


with xnano.open(height=1, state=Song()) as terminal:
    terminal.write('space next note · q quit')
    if terminal.speaker.is_available:
        terminal.speaker.play(bass_note)

    @terminal.hook(on='key', keys='space')
    def climb(context: xnano.Context):
        state = context.root.state
        state.root = 48 + (state.root - 46) % 12

    terminal.run(stop_on='q')
```

A `@xnano.renderable` component can draw and play. It uses `context.screen` for
the drawing and `context.speaker` for the sound.

## Read the level of the microphone

`microphone.level` is how loud the room is, from `0.0` to `1.0`. It is an
[expression](../core-concepts/time.md#move-content-with-a-clock-expression){data-preview},
so content can
follow it without a hook:

```python
import xnano

with xnano.open(height=2) as terminal:
    terminal.write('speak · q quit', dim=True)
    level = terminal.microphone.level
    terminal.write('█' * 40, y=1, width=level * 40 + 1, foreground='green')
    terminal.run(stop_on='q')
```

`level_history(40)` returns the last 40 levels, the oldest first. This component
draws them:

```python
import xnano
from xnano.widgets import Sparkline


@xnano.writable
def history(context: xnano.Context) -> Sparkline:
    levels = context.microphone.level_history(40)
    return Sparkline([round(level * 100) for level in levels])


with xnano.open(height=3) as terminal:
    terminal.write(history, width=40, height=3)
    terminal.run(stop_on='q')
```

| Name | Value |
| --- | --- |
| `microphone.is_open` | If the microphone is in use |
| `microphone.sample_rate` | The samples in one second, or `None` without a microphone |
| `microphone.channels` | The number of channels, or `None` without a microphone |

xnano opens the microphone when the program first reads one of these values,
except `is_open`. Your system can ask for permission for the terminal
application. Without a microphone or permission, the level stays at `0`. xnano
measures how loud the sound is. It does not record it.

## Record sound to a file without a speaker

A canvas from `xnano.new()` makes no noise. It records what you play, and
`speaker.render()` returns the recording as `Audio`. Use it to save music to a
file, or to test sound.

The clock of this canvas moves only when you call `clock.step()`. Move it by the
length of the music, then render:

```python
import array
import pathlib
import tempfile
import wave

import xnano

path = pathlib.Path(tempfile.gettempdir()) / 'song.wav'

with xnano.new(width=1, height=1, bpm=120) as canvas:
    canvas.speaker.play('C4 E4 G4 C5:2', instrument='electric_piano')
    canvas.clock.step(delta_seconds=3.0)
    song = canvas.speaker.render()

samples = array.array('h', [round(sample * 32767) for sample in song.samples()])
with wave.open(str(path), 'wb') as file:
    file.setnchannels(1)
    file.setsampwidth(2)
    file.setframerate(song.sample_rate)
    file.writeframes(samples.tobytes())

print(xnano.load_audio(path).duration_milliseconds)  # 3000.0
```

Each call to `render()` returns the sound since the previous call. The recording
is mono, so it does not include `pan`. On an open terminal, `render()` raises a
`TerminalError`.

## Play a sound without a canvas

With no open canvas, `xnano.play()` uses the speaker of the computer at 120
beats per minute. The sound stops when the program ends, so wait for it:

```py
import time

import xnano

handle = xnano.play('C4 E4 G4:2')
while not handle.is_finished:
    time.sleep(0.05)
```

## Pause and fade a long recording

`load_audio()` keeps the whole file in memory. For background music,
`xnano_audio` can read the file while it plays. You can then pause it, stop it
or change its volume.

```py
import xnano
from xnano_audio import TerminalAudioStream, TerminalStreamingAudioPlayer

with TerminalStreamingAudioPlayer() as player, xnano.open(height=1) as terminal:
    music = player.play_stream(TerminalAudioStream.open('song.mp3'), volume=0.5)
    terminal.write('space pause · f fade out · q quit')

    @terminal.hook(on='key', keys='space')
    def switch():
        if music.is_paused:
            music.resume()
        else:
            music.pause()

    @terminal.hook(on='key', keys='f')
    def fade():
        music.stop(fade_seconds=2.0)

    terminal.run(stop_on='q')
```

`music.volume` and `music.pan` can change while the music plays.
`player.crossfade(first, second, seconds=3.0)` changes from one recording to
another.

All classes are in [`xnano.audio`][xnano.audio]{data-preview} and
[`xnano_audio`][xnano_audio]{data-preview}.

Next: [Reading Files](files.md).

*[canvas]: The grid of cells that a program writes on.
*[hook]: A function that xnano calls when an event occurs.
*[frame]: One complete drawing of the screen.
