---
title: "xnano"
icon: "fontawesome/solid/x"
hide:
  - footer
---

# xnano

<!-- The homepage's runnable example, shown after the features: the homepage
     template places what is between the two markers. It needs no files, so it
     runs as written in a terminal and in the browser with Pyodide. Until a
     visitor runs it, the page shows the output saved in
     docs/assets/home/hero-example.ansi, which tests/test_readme_examples.py
     keeps in step with the code. -->
<!-- xn-hero-example -->

```pyodide install="xnano"
import xnano
from xnano.styles import Style
from xnano.widgets import Gauge, Sparkline

requests = [3, 4, 6, 5, 7, 9, 8, 6, 7, 9, 10, 8, 6, 7] * 3
sparkline = Sparkline(requests, style=Style('cyan'))
gauge = Gauge(0.62, label='62% of 512 GB', gauge_style=Style('green'))

# a canvas draws in memory, so this runs in a terminal and in a browser
with xnano.new(width=44, height=7) as canvas:
    screen = canvas.screen
    screen.write('xnano', bold=True, foreground='magenta')
    screen.write('● online', x='right', y=0, foreground='green')
    screen.write(
        sparkline, width='100%', height=4, border='rounded', title='requests'
    )
    screen.write(gauge, width='100%', y='bottom')
    print(screen.render(format='ansi'))
```

<!-- /xn-hero-example -->

<!-- The homepage's examples, in the order they appear. Each one's text is
     markdown; figure="left" or "right" puts its animation on that side, and
     light and dark name the files shown in each color scheme. -->
<!-- markdownlint-disable MD013 -->
<features>
<feature title="Git Client" figure="right" light="assets/home/examples/git-client-light.gif" dark="assets/home/examples/git-client-dark.gif" alt="A git client in the terminal. It shows the changed files and the diff of the chosen file, then the commit graph, then the branches.">
    A [git client](https://github.com/hsaeed3/xnano-examples/tree/main/xnano-git-client) that shows changed files, diffs, the commit graph and branches. It stages files, writes commits and pushes them. [Hooks](documentation/core-concepts/input.md) receive the keys, the mouse and pasted text. The program draws its panels into a [`Buffer`](api-reference/xnano/buffers.md), a grid of styled cells, and writes the buffer to the screen.
</feature>

<feature title="Block Game" figure="left" light="assets/home/examples/craft-light.gif" dark="assets/home/examples/craft-dark.gif" alt="Xnano Craft, a 3D block game in the terminal. The player walks toward a lit log cabin while the sky changes from sunset to night.">
    [Xnano Craft](https://github.com/hsaeed3/xnano-examples/tree/main/xnano-craft) is a 3D game in which the player digs, builds and crafts. The game calculates each picture with NumPy and converts it to colored characters. xnano draws those characters, reads the keys and the mouse, and plays the sounds. The recording shows a walk to a cabin at sunset.
</feature>

<feature title="Step Sequencer" figure="right" light="assets/home/examples/beat-maker-light.gif" dark="assets/home/examples/beat-maker-dark.gif" alt="A step sequencer in the terminal. A pattern plays across eight rows of pads, then a panel of knobs opens and the filter knob turns.">
    A [step sequencer](https://github.com/hsaeed3/xnano-examples/tree/main/xnano-beat-maker) with eight tracks of sixteen steps. [`xnano-audio`](documentation/going-further/sound.md) makes the drum, bass and piano notes, and adds the filter, delay and reverb that the knobs control. The beat clock of the canvas sets the time at which each note starts.
</feature>

<feature title="System Monitor" figure="left" light="assets/home/examples/system-monitor-light.gif" dark="assets/home/examples/system-monitor-dark.gif" alt="A system monitor in the terminal. Processor, memory and network panels update above a list of processes, which changes to a tree and then shows the details of one process.">
    A [system monitor](https://github.com/hsaeed3/xnano-examples/tree/main/xnano-system-monitor) that shows processor, memory, network, disk and process data. It reads the data with `psutil` on a separate thread. A [hook](documentation/core-concepts/time.md) runs on each frame and draws new values when they arrive. Other hooks sort, search and select processes with the keys or the mouse.
</feature>

<feature title="AI Widgets" figure="right" light="assets/home/ai-light.gif" dark="assets/home/ai-dark.gif" alt="A request for a now playing card is typed into an xnano program. The program that a model wrote appears beside the card that it draws. A second request turns the card pink.">
    This program sends a request to a language model with `ComponentModel` from [`xnano.ai`](api-reference/xnano/ai.md). The model answers with a short program that draws a widget. The program runs in a [sandbox](api-reference/xnano/sandbox.md), which can draw on the canvas but cannot reach files, the network or the rest of your code. The recording replays saved answers from Claude Haiku 4.5.
</feature>
</features>
<!-- markdownlint-enable MD013 -->
