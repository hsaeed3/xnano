// Code comments: mark lines of a code block with `# >> [name]`, and explain them in a
// `<comments>` element written right after the block.
//
//     ```python
//     picture = xnano.load_image('dusk.png', width='100%')  # >> [image]
//     with xnano.open() as terminal:  # >> [terminal]
//         terminal.screen.write(picture)  # >> [terminal]
//     ```
//
//     <comments>
//     <definition term="load_image" kind="function">Reads PNG, JPEG, GIF, WebP and XNI files.</definition>
//
//     <tag name="image" color="pink">
//     Loads the picture at the full width of the screen.
//     </tag>
//
//     <tag name="terminal" color="#5a85ff">
//     Opens a live terminal and draws the picture on it. Any **markdown** works here.
//
//     <definition term="write" kind="method">Places the picture on this screen.</definition>
//     </tag>
//     </comments>
//
// - `# >> [name]` at the end of a line marks it for the `<tag>` of that name. Every line with
//   the name belongs to one note, written once, and the lines light up together.
// - `<tag name="...">` holds the note, in any markdown.
// - `<definition term="...">` defines a piece of code wherever it appears in the block.
//   Written inside a `<tag>`, it defines the term only on that tag's lines, in place of a
//   definition of the same term written for the whole block.
// - `kind="..."` on a definition says what the term is, and sets how it is underlined:
//   function, method, class, type, module, package, parameter, attribute, property,
//   constant, value, variable, keyword, decorator or exception.
// - `color="..."` on a tag or a definition colors its lines or its term: blue, pink, purple,
//   amber, green or red from the site's palette, any other CSS color name, or a hex code
//   such as #5a85ff. A definition inside a colored tag takes the tag's color unless it has
//   its own.
//
// The line numbers of each run of lines a note explains sit on one rounded pill tinted with
// the note's color, so a reader sees at a glance which lines have a note while the code itself
// stays plain. Pointing at a marked line deepens its note's pills and lays a faint wash across
// its lines. A click on a marked line (or Enter on it) opens the note right under the run,
// moving the code below it down, and another click closes it; Escape closes every note of the
// block. A defined term shows its definition in a tooltip while the pointer or the focus is
// on it (a tap pins it on a phone), and every place the term appears is underlined. The
// `# >> [name]` comments are removed, so copying a block copies clean code. The markdown
// extension in scripts/docs_markdown keeps these elements whole.
// Works on highlighted blocks and on any element marked `data-xn-code` whose lines are
// wrapped in `span[id^="__span-"]`.
(function () {
    "use strict";

    const COMMENTS = ".c, .c1, .ch, .cm, .cs";
    const MARKER = /^\s*(?:#|\/\/|--|;)\s*>>\s*\[([^\]]+)\]\s*$/;
    const KINDS = [
        "function",
        "method",
        "class",
        "type",
        "module",
        "package",
        "parameter",
        "attribute",
        "property",
        "constant",
        "value",
        "variable",
        "keyword",
        "decorator",
        "exception",
    ];
    const PALETTE = ["blue", "pink", "purple", "amber", "green", "red"];
    const WORD = /\w/;

    let sequence = 0;

    function resolveColor(value, owner) {
        if (value === null) return null;
        const color = value.trim();
        if (PALETTE.includes(color.toLowerCase())) return `var(--xn-color-${color.toLowerCase()})`;
        if (color && CSS.supports("color", color)) return color;
        console.warn(
            `${owner} has color="${value}", which is not a color. Use ${PALETTE.join(", ")}, ` +
                "another CSS color name, or a hex code such as #5a85ff.",
        );
        return null;
    }

    function childrenNamed(element, name) {
        return [...element.children].filter((child) => child.localName === name);
    }

    function readDefinition(element, place) {
        const term = (element.getAttribute("term") || "").trim();
        if (!term) {
            console.warn(`A <definition> ${place} has no term="...". Add the piece of code it defines.`);
            return null;
        }
        const kind = (element.getAttribute("kind") || "").trim().toLowerCase();
        if (kind && !KINDS.includes(kind)) {
            console.warn(`<definition term="${term}"> has kind="${kind}". Use one of: ${KINDS.join(", ")}.`);
        }
        return {
            id: `xn-term-${++sequence}`,
            term,
            kind: KINDS.includes(kind) ? kind : null,
            color: resolveColor(element.getAttribute("color"), `<definition term="${term}">`),
            content: [...element.childNodes],
        };
    }

    // The block's definitions, and its tags by name with their own definitions.
    function readComments(comments) {
        const definitions = childrenNamed(comments, "definition")
            .map((element) => readDefinition(element, "in <comments>"))
            .filter(Boolean);
        const tags = new Map();
        childrenNamed(comments, "tag").forEach((element) => {
            const name = (element.getAttribute("name") || "").trim();
            if (!name) {
                console.warn('A <tag> has no name="...". Give it the name its lines use in # >> [name].');
                return;
            }
            const color = resolveColor(element.getAttribute("color"), `<tag name="${name}">`);
            const own = childrenNamed(element, "definition")
                .map((definition) => readDefinition(definition, `in <tag name="${name}">`))
                .filter(Boolean);
            own.forEach((definition) => (definition.color = definition.color || color));
            tags.set(name, {
                name,
                color,
                definitions: own,
                content: [...element.childNodes].filter((node) => node.localName !== "definition"),
            });
        });
        return { definitions, tags };
    }

    function findComments(block, pre) {
        for (const candidate of [pre.nextElementSibling, block.nextElementSibling]) {
            if (candidate && candidate.localName === "comments") return candidate;
        }
        return null;
    }

    function removeComment(comment) {
        const before = comment.previousSibling;
        if (before && before.nodeType === Node.TEXT_NODE) {
            before.textContent = before.textContent.replace(/[ \t]+$/, "");
        } else if (before && before.textContent.trim() === "") {
            before.remove();
        }
        comment.remove();
    }

    function lineNumber(line, fallback) {
        const match = line.id.match(/(\d+)$/);
        return match ? Number(match[1]) : fallback;
    }

    // The marked lines of a block, grouped by name in reading order: [{ name, lines }].
    function collectMarks(lines) {
        const marks = new Map();
        lines.forEach((line, index) => {
            const comment = [...line.querySelectorAll(COMMENTS)].find((candidate) =>
                MARKER.test(candidate.textContent),
            );
            if (!comment) return;
            const name = comment.textContent.match(MARKER)[1].trim();
            removeComment(comment);
            if (!marks.has(name)) marks.set(name, { name, lines: [] });
            marks.get(name).lines.push({ element: line, number: lineNumber(line, index + 1) });
        });
        return [...marks.values()];
    }

    function textNodes(element) {
        const nodes = [];
        const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
        while (walker.nextNode()) nodes.push(walker.currentNode);
        return nodes;
    }

    // Where a term appears in a text, as a whole word when it starts or ends with one.
    function occurrences(text, term) {
        const found = [];
        const checksStart = WORD.test(term[0]);
        const checksEnd = WORD.test(term[term.length - 1]);
        for (let start = text.indexOf(term); start >= 0; start = text.indexOf(term, start + 1)) {
            const before = text[start - 1];
            const after = text[start + term.length];
            if (checksStart && before && WORD.test(before)) continue;
            if (checksEnd && after && WORD.test(after)) continue;
            found.push(start);
        }
        return found;
    }

    // Wrap the characters from start to end of a line's text, which may cross token spans,
    // in `.xn-term` spans for one definition.
    function wrap(line, start, end, definition) {
        let offset = 0;
        const segments = [];
        for (const node of textNodes(line)) {
            const length = node.textContent.length;
            const from = Math.max(start, offset);
            const to = Math.min(end, offset + length);
            if (from < to) segments.push({ node, from: from - offset, to: to - offset });
            offset += length;
            if (offset >= end) break;
        }
        segments.forEach(({ node, from, to }, index) => {
            const piece = from > 0 ? node.splitText(from) : node;
            if (to - from < piece.textContent.length) piece.splitText(to - from);
            const span = document.createElement("span");
            span.className = "xn-term";
            span.dataset.xnTerm = definition.id;
            if (index === 0) span.tabIndex = 0;
            if (definition.kind) span.dataset.kind = definition.kind;
            if (definition.color) span.style.setProperty("--xn-term-color", definition.color);
            piece.replaceWith(span);
            span.appendChild(piece);
        });
    }

    // Mark every appearance of a defined term on a line, longer terms first.
    function defineTerms(line, definitions) {
        const text = textNodes(line)
            .map((node) => node.textContent)
            .join("");
        const claimed = [];
        [...definitions]
            .sort((first, second) => second.term.length - first.term.length)
            .forEach((definition) => {
                occurrences(text, definition.term).forEach((start) => {
                    const end = start + definition.term.length;
                    if (claimed.some((range) => start < range.end && end > range.start)) return;
                    claimed.push({ start, end, definition });
                });
            });
        claimed.forEach(({ start, end, definition }) => wrap(line, start, end, definition));
    }

    // Mark each code span in a note that names a defined term, so it lights up with the term.
    function linkMentions(container, definitions) {
        const byTerm = new Map(definitions.map((definition) => [definition.term, definition]));
        container.querySelectorAll("code").forEach((code) => {
            if (code.closest("pre, dt")) return;
            const definition = byTerm.get(code.textContent.trim());
            if (!definition) return;
            code.classList.add("xn-mention");
            code.dataset.xnTerm = definition.id;
            if (definition.color) code.style.setProperty("--xn-term-color", definition.color);
        });
    }

    // Definitions as a list: each term in code and its kind in a word, then what it is. A copy
    // leaves the definitions' own content where it is, for a second place that shows them.
    function buildDefinitions(definitions, isCopy = false) {
        const list = document.createElement("dl");
        list.className = "xn-definitions";
        definitions.forEach((definition) => {
            const entry = document.createElement("div");
            entry.className = "xn-definition";
            entry.dataset.xnTerm = definition.id;
            if (definition.color) entry.style.setProperty("--xn-term-color", definition.color);
            const term = document.createElement("dt");
            const code = document.createElement("code");
            code.textContent = definition.term;
            term.appendChild(code);
            if (definition.kind) {
                const kind = document.createElement("span");
                kind.className = "xn-definition__kind";
                kind.textContent = definition.kind;
                term.append(" ", kind);
            }
            const description = document.createElement("dd");
            description.append(...definition.content.map((node) => (isCopy ? node.cloneNode(true) : node)));
            entry.append(term, description);
            list.appendChild(entry);
        });
        return list;
    }

    // The box around a line's code, from its first to its last visible character, or null for
    // a blank line.
    function codeExtent(line) {
        const nodes = textNodes(line).filter((node) => node.textContent.trim());
        if (!nodes.length) return null;
        const first = nodes[0];
        const last = nodes[nodes.length - 1];
        const range = document.createRange();
        range.setStart(first, first.textContent.search(/\S/));
        range.setEnd(last, last.textContent.replace(/\s+$/, "").length);
        return range.getBoundingClientRect();
    }

    // A note's lines as runs of consecutive lines: [[line, ...], ...].
    function splitRuns(lines) {
        const runs = [];
        lines.forEach(({ element, number }, index) => {
            if (index > 0 && number === lines[index - 1].number + 1) runs[runs.length - 1].push(element);
            else runs.push([element]);
        });
        return runs;
    }

    function enhance(block) {
        if (block.dataset.xnNotes) return;
        const code = block.querySelector("pre > code");
        if (!code) return;
        const pre = code.parentElement;
        const comments = findComments(block, pre);
        const lines = [...code.querySelectorAll('span[id^="__span-"]')];
        const marks = collectMarks(lines);
        block.dataset.xnNotes = String(marks.length);
        if (!comments) {
            marks.forEach((mark) =>
                console.warn(`Lines end with # >> [${mark.name}], but no <comments> follows their code block.`),
            );
            return;
        }

        const { definitions, tags } = readComments(comments);
        const notes = marks.filter((mark) => {
            if (tags.has(mark.name)) return true;
            console.warn(`Lines end with # >> [${mark.name}], but their <comments> has no <tag name="${mark.name}">.`);
            return false;
        });
        tags.forEach((tag, name) => {
            if (!marks.some((mark) => mark.name === name)) {
                console.warn(`<tag name="${name}"> is not used: no line of its code block ends with # >> [${name}].`);
            }
        });

        // Terms: a tag's own definitions on its lines, the block's everywhere else.
        const noteOfLine = new Map();
        notes.forEach((note) => note.lines.forEach(({ element }) => noteOfLine.set(element, note)));
        lines.forEach((line) => {
            const note = noteOfLine.get(line);
            const own = note ? tags.get(note.name).definitions : [];
            const ownTerms = new Set(own.map((definition) => definition.term));
            defineTerms(line, [...own, ...definitions.filter((definition) => !ownTerms.has(definition.term))]);
        });

        block.classList.add("xn-noted");
        const under = document.createElement("div");
        under.className = "xn-notes xn-notes--under";
        const layer = document.createElement("div");
        layer.className = "xn-notes";
        block.append(under, layer);
        const tooltip = document.createElement("div");
        tooltip.className = "xn-tooltip";
        tooltip.id = `xn-tooltip-${++sequence}`;
        tooltip.setAttribute("role", "tooltip");

        // Each note: a panel with its text and its own definitions, and for every run of its
        // lines a box behind the run and an empty gap after it, which opens to the panel's
        // height when the note is open there. The first line of a run takes the focus and acts
        // as the run's button.
        const entries = notes.map((note, index) => {
            const tag = tags.get(note.name);
            const panel = document.createElement("div");
            panel.className = "xn-note__panel";
            panel.id = `xn-note-${++sequence}`;
            panel.dataset.xnNote = String(index);
            panel.setAttribute("role", "region");
            panel.setAttribute("aria-label", `Note ${index + 1}`);
            panel.append(...tag.content);
            if (tag.definitions.length) panel.appendChild(buildDefinitions(tag.definitions));
            linkMentions(panel, [...tag.definitions, ...definitions]);
            const colored = [panel];
            const runs = splitRuns(note.lines).map((lines, runIndex) => {
                const box = document.createElement("div");
                box.className = "xn-note__box";
                const gap = document.createElement("span");
                gap.className = "xn-note__gap";
                gap.setAttribute("aria-hidden", "true");
                lines[lines.length - 1].after(gap);
                lines.forEach((line, lineIndex) => {
                    line.dataset.xnNote = String(index);
                    line.dataset.xnRun = String(runIndex);
                    line.classList.add("xn-noted-line");
                    line.classList.toggle("xn-run-first", lineIndex === 0);
                    line.classList.toggle("xn-run-last", lineIndex === lines.length - 1);
                });
                const head = lines[0];
                head.tabIndex = 0;
                head.setAttribute("role", "button");
                head.setAttribute("aria-expanded", "false");
                head.setAttribute("aria-controls", panel.id);
                under.appendChild(box);
                colored.push(box, ...lines);
                return { lines, head, box, gap };
            });
            layer.appendChild(panel);
            if (tag.color) colored.forEach((element) => element.style.setProperty("--xn-note-color", tag.color));
            return { panel, runs, open: -1 };
        });

        // Every definition as it shows in a tooltip: a tag's own definitions are also in its
        // panel, so their tooltip shows a copy.
        const ownDefinitions = new Set(notes.flatMap((note) => tags.get(note.name).definitions));
        const termDefinitions = new Map(
            [...ownDefinitions, ...definitions].map((definition) => {
                const list = buildDefinitions([definition], ownDefinitions.has(definition));
                linkMentions(list, definitions);
                return [definition.id, list];
            }),
        );
        comments.remove();
        block.appendChild(tooltip);

        const highlight = (term) => {
            block.querySelectorAll("[data-xn-term].is-active").forEach((element) =>
                element.classList.remove("is-active"),
            );
            if (!term) return;
            block.querySelectorAll(`[data-xn-term="${term}"]`).forEach((element) =>
                element.classList.add("is-active"),
            );
        };

        const setHovered = (noteIndex) => {
            entries.forEach((entry, index) =>
                entry.runs.forEach(({ lines, box }) =>
                    [box, ...lines].forEach((element) => element.classList.toggle("is-hovered", index === noteIndex)),
                ),
            );
        };

        // The space an open panel takes in the code: its height and the margins around it.
        const panelSpace = (panel) => {
            const style = getComputedStyle(panel);
            return panel.offsetHeight + parseFloat(style.marginTop) + parseFloat(style.marginBottom);
        };

        // Where a run's code is, with a little room around it, inside the visible part of the
        // code: its left and right edges in the page, or null for blank lines.
        const runEdges = (run) => {
            const extents = run.lines.map(codeExtent).filter(Boolean);
            if (!extents.length) return null;
            const view = code.getBoundingClientRect();
            const room = parseFloat(getComputedStyle(block).getPropertyValue("--xn-note-room")) || 6;
            const left = Math.max(view.left + 2, Math.min(...extents.map((extent) => extent.left)) - room);
            const right = Math.min(view.right - 2, Math.max(...extents.map((extent) => extent.right)) + room);
            return right > left ? { left, right } : null;
        };

        // An open note's panel first takes the left edge of its run's code, so its height is
        // measured at its real width; then its gap makes room for it under the run, and every
        // wash follows its lines across the whole width of the code.
        const place = () => {
            entries.forEach((entry) => {
                if (entry.open < 0) return;
                const edges = runEdges(entry.runs[entry.open]);
                const origin = block.getBoundingClientRect();
                entry.panel.style.left = `${(edges ? edges.left : code.getBoundingClientRect().left) - origin.left}px`;
                entry.runs[entry.open].gap.style.height = `${panelSpace(entry.panel)}px`;
            });
            const origin = block.getBoundingClientRect();
            entries.forEach((entry) => {
                const view = code.getBoundingClientRect();
                entry.runs.forEach((run, runIndex) => {
                    const first = run.lines[0].getBoundingClientRect();
                    const last = run.lines[run.lines.length - 1].getBoundingClientRect();
                    run.box.style.left = `${view.left - origin.left}px`;
                    run.box.style.width = `${view.width}px`;
                    run.box.style.top = `${first.top - origin.top}px`;
                    run.box.style.height = `${last.bottom - first.top}px`;
                    if (entry.open === runIndex) entry.panel.style.top = `${last.bottom - origin.top}px`;
                });
            });
            if (shown && tooltip.classList.contains("is-open")) placeTooltip(shown.anchor);
        };

        // Open a note under one of its runs, or close it when it is already open there. The
        // run keeps its place on the screen: only the code below it moves.
        const toggle = (noteIndex, runIndex) => {
            const entry = entries[noteIndex];
            const steady = entry.runs[runIndex].lines[0];
            const before = steady.getBoundingClientRect().top;
            const isOpening = entry.open !== runIndex;
            if (entry.open >= 0) entry.runs[entry.open].gap.style.height = "";
            entry.open = isOpening ? runIndex : -1;
            entry.panel.classList.toggle("is-open", isOpening);
            entry.runs.forEach(({ lines, head, box }) => {
                head.setAttribute("aria-expanded", String(isOpening));
                box.classList.toggle("is-open", isOpening);
                lines.forEach((line) => line.classList.toggle("xn-note-open", isOpening));
            });
            place();
            const shift = steady.getBoundingClientRect().top - before;
            if (Math.abs(shift) >= 1) window.scrollBy(0, shift);
        };

        const closeAll = () => {
            entries.forEach((entry, index) => {
                if (entry.open >= 0) toggle(index, entry.open);
            });
        };

        // The tooltip sits just below the term, or just above it when the screen has no room
        // below, and stays inside the block's width.
        const placeTooltip = (anchor) => {
            const origin = block.getBoundingClientRect();
            const target = anchor.getBoundingClientRect();
            tooltip.style.maxWidth = `${Math.max(200, Math.min(380, origin.width - 24))}px`;
            const width = tooltip.offsetWidth;
            const height = tooltip.offsetHeight;
            const left = Math.max(12, Math.min(target.left - origin.left, origin.width - width - 12));
            const isAbove = target.bottom + 6 + height > window.innerHeight && target.top - 6 - height > 0;
            tooltip.style.left = `${left}px`;
            tooltip.style.top = `${isAbove ? target.top - origin.top - 6 - height : target.bottom - origin.top + 6}px`;
        };

        // The term whose definition is shown, as { term, anchor }, or null. The tooltip never
        // takes the pointer itself, and it closes as soon as the term is left.
        let shown = null;
        let pinned = null;

        const showTerm = (state) => {
            if (state && shown && state.anchor === shown.anchor) return;
            if (!state && !shown) return;
            if (shown) shown.anchor.removeAttribute("aria-describedby");
            shown = state;
            highlight(state ? state.term : null);
            if (!state || !termDefinitions.has(state.term)) {
                tooltip.classList.remove("is-open");
                return;
            }
            tooltip.replaceChildren(termDefinitions.get(state.term));
            placeTooltip(state.anchor);
            state.anchor.setAttribute("aria-describedby", tooltip.id);
            tooltip.classList.add("is-open");
        };

        const termAt = (target) => {
            const term = target.closest(".xn-term");
            return term ? { term: term.dataset.xnTerm, anchor: term } : null;
        };

        const noteAt = (target) => {
            const element = target.closest("[data-xn-note]");
            return element ? Number(element.dataset.xnNote) : null;
        };

        const runOf = (target) => {
            const line = target.closest("[data-xn-run]");
            return line ? entries[Number(line.dataset.xnNote)].runs[Number(line.dataset.xnRun)] : null;
        };

        const isTouch = () => window.matchMedia("(hover: none)").matches;

        block.addEventListener("mouseover", (event) => {
            setHovered(noteAt(event.target));
            if (!isTouch()) showTerm(termAt(event.target) || pinned);
        });
        block.addEventListener("mouseleave", () => {
            setHovered(null);
            showTerm(pinned);
        });
        block.addEventListener("focusin", (event) => {
            setHovered(noteAt(event.target));
            const run = runOf(event.target);
            if (run && event.target === run.head) run.box.classList.add("is-focused");
            showTerm(termAt(event.target));
        });
        block.addEventListener("focusout", (event) => {
            setHovered(null);
            const run = runOf(event.target);
            if (run) run.box.classList.remove("is-focused");
            showTerm(pinned);
        });
        // On a marked line, its number opens the note instead of leading to the line. The click
        // is taken on its way down, before the theme's own handling of line links moves the page.
        block.addEventListener(
            "click",
            (event) => {
                const number = event.target.closest("a[href*='#__codelineno']");
                const line = number && number.closest("[data-xn-run]");
                if (!line) return;
                event.preventDefault();
                event.stopPropagation();
                toggle(Number(line.dataset.xnNote), Number(line.dataset.xnRun));
            },
            true,
        );
        code.addEventListener("click", (event) => {
            // Selecting code to copy it never opens a note.
            if (String(window.getSelection())) return;
            const term = termAt(event.target);
            if (term && isTouch()) {
                pinned = pinned && pinned.anchor === term.anchor ? null : term;
                showTerm(pinned);
                return;
            }
            const line = event.target.closest("[data-xn-run]");
            if (line) toggle(Number(line.dataset.xnNote), Number(line.dataset.xnRun));
        });
        document.addEventListener("click", (event) => {
            if (pinned && !block.contains(event.target)) {
                pinned = null;
                showTerm(null);
            }
        });
        block.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                pinned = null;
                showTerm(null);
                closeAll();
                return;
            }
            if (event.key !== "Enter" && event.key !== " ") return;
            const run = runOf(event.target);
            if (!run || event.target !== run.head) return;
            event.preventDefault();
            toggle(Number(run.head.dataset.xnNote), Number(run.head.dataset.xnRun));
        });

        code.addEventListener("scroll", place, { passive: true });
        if (typeof ResizeObserver !== "undefined") new ResizeObserver(place).observe(block);
        if (document.fonts && document.fonts.ready) document.fonts.ready.then(place);
        place();
    }

    function enhanceAll() {
        document.querySelectorAll(".highlight, [data-xn-code]").forEach(enhance);
    }

    // With instant navigation, `document$` emits after every page change.
    if (typeof document$ !== "undefined") {
        document$.subscribe(enhanceAll);
    } else if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", enhanceAll);
    } else {
        enhanceAll();
    }
})();
