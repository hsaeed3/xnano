"""
tests.test_readme_examples

Every Python block of the README and of the pages under ``docs/`` that teach the API runs.

The blocks open the screen and wait for a key, so the test swaps those calls (and ``xnano.iter``)
for a canvas without a screen that moves five frames, and runs the rest as written. A
``pyodide`` block runs in the browser as well, and the homepage shows the saved output of its
first one until a visitor runs it, so that output must be what the block prints.
"""

from __future__ import annotations

import contextvars
import os
import pathlib
import re
import sys
import textwrap
import types

import pytest

import xnano
from xnano.canvas import Canvas

REPOSITORY = pathlib.Path(__file__).resolve().parent.parent
PAGES = (
    REPOSITORY / 'README.md',
    REPOSITORY / 'docs' / 'index.md',
    *sorted((REPOSITORY / 'docs' / 'documentation').rglob('*.md')),
)
BLOCK = re.compile(
    r'^ *```(?:python(?: [^\n]*)?|pyodide[^\n]*)\n(.*?)^ *```',
    re.MULTILINE | re.DOTALL,
)
HOMEPAGE_EXAMPLE = re.compile(
    r'^<!-- xn-hero-example -->\n+```pyodide[^\n]*\n(.*?)^```', re.MULTILINE | re.DOTALL
)
HOMEPAGE_EXAMPLE_OUTPUT = REPOSITORY / 'docs' / 'assets' / 'home' / 'hero-example.ansi'
"""The output the homepage shows for its first example until a visitor runs it."""


def blocks() -> list[tuple[str, int, str]]:
    found = []
    for page in PAGES:
        text = page.read_text(encoding='utf-8')
        for number, match in enumerate(BLOCK.finditer(text), 1):
            found.append(
                (
                    page.relative_to(REPOSITORY).as_posix(),
                    number,
                    textwrap.dedent(match.group(1)),  # a block inside a tab is indented
                )
            )
    return found


CASES = blocks()
NAMED_FILE = re.compile(
    r'^```python title="(\w+)\.py"[^\n]*\n(.*?)^```', re.MULTILINE | re.DOTALL
)
"""A block that a page tells the reader to save under a file name."""


def test_the_readme_has_examples():
    assert 'README.md' in {name for name, _, _ in CASES}
    assert len(CASES) >= 9


@pytest.mark.parametrize(
    ('name', 'number', 'source'),
    CASES,
    ids=[f'{name}-{number}' for name, number, _ in CASES],
)
def test_a_block_runs(name, number, source, monkeypatch, capsys, tmp_path):
    # A later block of a page can import a file that an earlier block of it names.
    page = (REPOSITORY / name).read_text(encoding='utf-8')
    for file_name, saved in NAMED_FILE.findall(page):
        (tmp_path / f'{file_name}.py').write_text(saved, encoding='utf-8')
        monkeypatch.delitem(sys.modules, file_name, raising=False)
    monkeypatch.syspath_prepend(str(tmp_path))
    if 'xnano.ai' in source:
        # `xnano.ai` needs the `ai` extra, which needs Python 3.11 or newer.
        if sys.version_info < (3, 11):
            pytest.skip('xnano.ai needs Python 3.11 or newer')
        pytest.importorskip('pydantic_ai')

    def screenless(*arguments: object, **keywords: object) -> Canvas:
        # A live terminal runs `async def` hooks on its own loop. A canvas without a screen
        # runs them only with a clock that moves by itself.
        if 'async def' in source:
            keywords.setdefault('realtime', True)
        return xnano.new(*arguments, **keywords)  # type: ignore[arg-type]

    def stay_on_the_canvas(self: Canvas, **settings: object) -> Canvas:
        return self

    def move_five_frames(
        self: Canvas, *, stop_on: object = None, end_on: object = None
    ) -> None:
        for _ in self.iter(frames=5):
            pass

    def five_screenless_frames(
        *arguments: object,
        frames: object = None,
        seconds: object = None,
        stop_on: object = None,
        **keywords: object,
    ) -> object:
        with xnano.new(*arguments, **keywords) as canvas:  # type: ignore[arg-type]
            yield from canvas.iter(frames=5)

    monkeypatch.setattr(xnano, 'open', screenless)
    monkeypatch.setattr(xnano, 'iter', five_screenless_frames)
    monkeypatch.setattr(Canvas, 'open', stay_on_the_canvas)
    monkeypatch.setattr(Canvas, 'run', move_five_frames)
    # `@dataclass` looks its class's module up in `sys.modules`, so the block gets one.
    module = types.ModuleType('__docs__')
    monkeypatch.setitem(sys.modules, '__docs__', module)
    # `xnano.new()` makes its canvas the active one until it is closed, so each block runs in a
    # context of its own: a canvas a block leaves open never reaches the tests after it.
    contextvars.copy_context().run(
        exec,
        compile(source, f'{name} block {number}', 'exec'),
        module.__dict__,
    )
    capsys.readouterr()


def test_the_homepage_shows_what_its_first_example_prints(capsys):
    homepage = REPOSITORY / 'docs' / 'index.md'
    example = HOMEPAGE_EXAMPLE.search(homepage.read_text(encoding='utf-8'))
    assert example is not None, (
        'docs/index.md has no first example between the <!-- xn-hero-example --> markers. '
        'Put a ```pyodide block there, or update this test.'
    )
    contextvars.copy_context().run(
        exec,
        compile(example.group(1), 'docs/index.md homepage example', 'exec'),
        {'__name__': '__docs__'},
    )
    printed = capsys.readouterr().out
    if os.environ.get('XNANO_UPDATE_HOMEPAGE_OUTPUT'):
        HOMEPAGE_EXAMPLE_OUTPUT.write_text(printed, encoding='utf-8')
    assert HOMEPAGE_EXAMPLE_OUTPUT.read_text(encoding='utf-8') == printed, (
        'docs/assets/home/hero-example.ansi is not what the homepage example prints, so the '
        'homepage would show an output its code no longer makes. Save the new output with: '
        'XNANO_UPDATE_HOMEPAGE_OUTPUT=1 uv run pytest tests/test_readme_examples.py -k homepage'
    )
