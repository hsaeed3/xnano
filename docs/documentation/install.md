---
title: "Installation"
icon: "lucide/package"
---

# Installation

## 1. Open a terminal window

| System | Steps |
| --- | --- |
| macOS | Press ++cmd+space++, type `Terminal`, then press ++enter++. |
| Windows | Press ++win++, type `Terminal`, then press ++enter++. |
| Linux | Press ++ctrl+alt+t++, or find **Terminal** in your programs. |

To run a command, type it, then press ++enter++.

## 2. Check your Python version

xnano needs **Python 3.10 to 3.15**. Run this command:

<!-- markdownlint-disable MD046 -->

=== "macOS and Linux"

    ```bash
    python3 --version
    ```

=== "Windows"

    ```bash
    py --version
    ```

The command prints a version number, for example `Python 3.13.2`.

If you do not have Python, or your number is too low, get it from
[python.org](https://www.python.org/downloads/).

## 3. Make a folder for your program

Make a folder for your program:

```bash
mkdir my-app
```

Move into the folder:

```bash
cd my-app
```

## 4. Install xnano

=== "uv (recommended)"

    [uv](https://docs.astral.sh/uv/) is a tool that manages Python projects.
    [Install uv](https://docs.astral.sh/uv/getting-started/installation/) first.

    Make a project in the folder:

    ```bash
    uv init
    ```

    Install xnano:

    ```bash
    uv add xnano
    ```

    Run your programs with `uv run python your_program.py`.

=== "pip"

    Make a **virtual environment**. It keeps the packages of this folder apart
    from the rest of your computer.

    === "macOS and Linux"

        ```bash
        python3 -m venv .venv
        ```

    === "Windows"

        ```bash
        py -m venv .venv
        ```

    Turn on the environment:

    === "macOS and Linux"

        ```bash
        source .venv/bin/activate
        ```

    === "Windows"

        ```bash
        .venv\Scripts\activate
        ```

    !!! note "New terminals"

        Turn on the environment again each time you open a new terminal.

    Install xnano:

    ```bash
    pip install xnano
    ```

    Run your programs with `python your_program.py`.

## 5. Run the xnano demo

xnano includes a demo program. Make your window at least 80 columns wide and 24
rows tall. Then start the demo:

=== "uv (recommended)"

    ```bash
    uv run python -m xnano
    ```

=== "pip"

    ```bash
    python -m xnano
    ```

The demo fills the window. Press a key to leave the opening screen.

| Key | Action |
| --- | --- |
| Arrow keys | Move between pages |
| ++q++ | Stop the demo |
| ++ctrl+c++ | Stop a program that does not stop with ++q++ |

## Install images, sound and AI extras

Some features need a second package. An **extra** installs it together with
xnano. Install only the extras that you use.

| Extra | Feature | Command |
| --- | --- | --- |
| `image` | Pictures from PNG, JPEG, GIF and WebP files | `pip install "xnano[image]"` |
| `audio` | Notes, melodies, audio files and the microphone | `pip install "xnano[audio]"` |
| `pdf` | Reading PDF files with `xnano FILE` | `pip install "xnano[pdf]"` |
| `ai` | Language models that work on a canvas (Python 3.11+) | `pip install "xnano[ai]"` |

With uv, write `uv add` in place of `pip install`. To install two extras
together, name both: `pip install "xnano[image,audio]"`.

If your program needs an extra that is not installed, xnano raises an
`ImportError`. The message gives you the command that installs it.

## Systems that xnano runs on

- **Linux**: x86_64 and aarch64.
- **macOS**: Intel and Apple silicon.
- **Windows**: x86_64.
- **Web browser**: with [Pyodide](https://pyodide.org/). A browser has no
  terminal, so a canvas draws in memory. Images and sound are not available.

## Fix an installation problem

| Problem | Solution |
| --- | --- |
| `command not found: python3` or `Python was not found` | Install Python, then open a new terminal. |
| `running scripts is disabled` (PowerShell) | Run `Set-ExecutionPolicy -Scope Process RemoteSigned`, then turn on the environment again. |
| `venv` fails on Debian or Ubuntu | Run `sudo apt install python3-venv`. |
| `No module named 'xnano'` | Turn on your virtual environment, or use `uv run`. |
| The demo says the window is too small | Make the window larger. |
| No sound plays | Make sure that the computer has a sound device. Linux also needs the ALSA library (`libasound`). See [Sound](going-further/sound.md). |

Next: [Your First Program](first-program.md).

*[canvas]: The grid of cells that a program writes on.
