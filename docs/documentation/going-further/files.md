---
title: "Reading Files"
icon: "lucide/book-open"
---

# Reading Files

The `xnano` command shows the content of a file:

```bash
xnano README.md
```

In a terminal, the file opens in a **viewer**. In a pipe, xnano prints plain text.

| File type | Output |
| --- | --- |
| Markdown | Headings, lists, code, tables, links and pictures |
| JSON | Indented data with colors |
| `.csv` and `.tsv` | A table with a header that stays in view |
| PDF | The text of each page (`pip install "xnano[pdf]"`) |
| A picture | The picture (`pip install "xnano[image]"`) |
| A sound | Its length, and ++space++ plays it (`pip install "xnano[audio]"`) |
| Other text | The text with line numbers |

## Keys of the file viewer

The viewer that the `xnano` command opens has these keys.

| Key | Action |
| --- | --- |
| ++arrow-up++ ++arrow-down++ | Move one line |
| ++space++ | Move one page. For a sound, play or stop it |
| ++slash++ | Find text. `n` and `N` move between matches |
| `o` | List the headings |
| `r` | Show the source or the layout |
| ++esc++ | Clear a search, or leave |
| ++q++ | Leave |

Some keys, such as `o` and `r`, work only for some kinds of file.

## Open the file viewer from Python

`xnano.view()` opens the viewer from a program:

```python
import xnano

xnano.view('README.md', theme='xnano-night')
```

`xnano.from_markdown()` makes content that you can write on a canvas:

```python
import xnano

with xnano.new(width=40, height=6) as canvas:
    xnano.write(xnano.from_markdown('# Notes\n\nA **bold** word.', width=40))
    print(canvas.render())
```

The themes of the viewer are the same as the themes of a canvas. See
[Styling](../core-concepts/styling.md#color-a-whole-canvas-with-a-theme){data-preview}.

Next: [Testing](testing.md).

*[canvas]: The grid of cells that a program writes on.
