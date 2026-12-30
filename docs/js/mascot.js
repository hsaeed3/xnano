// The xnano star: a pixel sprite beside the wordmark in the header, and on the homepage on top
// of the demo's command instead. Each page load gives it one of five colors taken from 90s cel
// animation, shaded in four bands from a lighter top to a deeper bottom, with a lighter set for
// the dark scheme and a deeper set for the light one. Pointing at the star (or focusing the link
// around it with the keyboard) plays one short animation: first a wave, then in turn a blink, a look
// around, a hop or a sparkle. With reduced motion it stays still.
//
// Any element marked `data-xn-mascot` gets the star. Its size is the CSS `--xn-mascot-size`.
(function () {
    "use strict";

    // The star at rest: a pointed top, level arms, eyes, and legs splayed like an X.
    const REST = [
        ".......##.......",
        "......####......",
        ".....######.....",
        "..############..",
        "################",
        "######.##.######",
        ".#####.##.#####.",
        "...##########...",
        "...##########...",
        "..############..",
        "..#####..#####..",
        ".#####....#####.",
        "####........####",
        ".##..........##.",
    ];
    const WIDTH = REST[0].length;
    const HEIGHT = REST.length;
    const EYE_ROWS = [5, 6];
    const EYE_COLUMNS = [6, 9];

    // A copy of a pose with some rows replaced: { row: "pixels" }.
    function withRows(pose, rows) {
        return pose.map((row, index) => rows[index] || row);
    }

    // A copy of a pose with its eyes open at other columns, and on fewer rows when they close.
    function withEyes(pose, columns, rows = EYE_ROWS) {
        return pose.map((row, index) => {
            if (!EYE_ROWS.includes(index)) return row;
            const pixels = [...row];
            EYE_COLUMNS.forEach((column) => (pixels[column] = "#"));
            if (rows.includes(index)) columns.forEach((column) => (pixels[column] = "."));
            return pixels.join("");
        });
    }

    // The arms lift for motions: the right arm alone to wave, both arms to cheer.
    const WAVE = withRows(REST, {
        2: ".....######..##.",
        3: "..#########.####",
        5: "######.##.#####.",
        6: ".#####.##.####..",
    });
    const CHEER = withRows(REST, {
        2: ".##..######..##.",
        3: "####.######.####",
        5: ".#####.##.#####.",
        6: "..####.##.####..",
    });
    const BLINK = withEyes(REST, EYE_COLUMNS, [6]);
    const LOOK_LEFT = withEyes(REST, [5, 8]);
    const LOOK_RIGHT = withEyes(REST, [7, 10]);
    // One row of the body folds away, so the star crouches on its legs before a hop.
    const CROUCH = [".".repeat(WIDTH), ...REST.slice(0, 7), ...REST.slice(8)];
    // Short rays over the top point, above the star's own rows.
    const RAYS = [
        [7, -3],
        [8, -3],
        [3, -3],
        [4, -2],
        [12, -3],
        [11, -2],
    ];

    // Each animation: its frames as [pose, milliseconds, rise in pixels, extra pixels].
    const ANIMATIONS = {
        wave: [
            [WAVE, 170],
            [REST, 130],
            [WAVE, 170],
            [REST, 130],
            [WAVE, 170],
        ],
        blink: [
            [BLINK, 110],
            [REST, 160],
            [BLINK, 110],
        ],
        look: [
            [LOOK_LEFT, 380],
            [REST, 140],
            [LOOK_RIGHT, 380],
        ],
        hop: [
            [CROUCH, 90],
            [REST, 140, 2],
            [REST, 90, 1],
            [CROUCH, 90],
        ],
        sparkle: [
            [CHEER, 200, 0, RAYS],
            [CHEER, 120],
            [CHEER, 200, 0, RAYS],
        ],
    };
    const AFTER_WAVE = ["blink", "look", "hop", "sparkle"];

    // Colors from the reference stills, each one's lighter and deeper end for each scheme:
    // sunset peach, cel sky, a dusty pink washed out like an old cel, a Bay Area sunset coral
    // and a deep blue violet.
    const PALETTE = [
        { dark: ["#f9c9a6", "#ec9768"], light: ["#dc8352", "#b96234"] },
        { dark: ["#b5d3f7", "#7ea9e8"], light: ["#5089d8", "#3668b6"] },
        { dark: ["#f0ccd9", "#de9cb4"], light: ["#c37491", "#a25773"] },
        { dark: ["#f6b39c", "#e06a55"], light: ["#d35f48", "#ad4431"] },
        { dark: ["#b2afe9", "#7671cf"], light: ["#5f5ac2", "#433f98"] },
    ];
    const BANDS = 4;
    const color = PALETTE[Math.floor(Math.random() * PALETTE.length)];

    function channels(hex) {
        return hex.match(/\w\w/g).map((pair) => parseInt(pair, 16));
    }

    function mix(lighter, deeper, amount) {
        const [from, to] = [channels(lighter), channels(deeper)];
        return `rgb(${from.map((channel, index) => Math.round(channel + (to[index] - channel) * amount)).join(", ")})`;
    }

    // The band a row of the star falls in; pixels above the star take the lightest band.
    function bandOf(row) {
        return Math.max(0, Math.min(BANDS - 1, Math.floor((row / HEIGHT) * BANDS)));
    }

    function pixel(column, row) {
        return `<rect x="${column}" y="${row}" width="1.02" height="1.02" fill="var(--xn-mascot-band-${bandOf(row)})"/>`;
    }

    function drawFrame([pose, , rise = 0, extra = []]) {
        const pixels = [];
        pose.forEach((row, rowIndex) =>
            [...row].forEach((cell, column) => {
                if (cell === "#") pixels.push(pixel(column, rowIndex));
            }),
        );
        extra.forEach(([column, row]) => pixels.push(pixel(column, row)));
        return `<g transform="translate(0 ${-rise})">${pixels.join("")}</g>`;
    }

    const restMarkup = drawFrame([REST]);
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

    // The bands of this page load's color, set once on the page, so other parts (the frames of
    // code blocks) can take the star's tint too.
    ["dark", "light"].forEach((scheme) => {
        const [lighter, deeper] = color[scheme];
        for (let band = 0; band < BANDS; band += 1) {
            document.documentElement.style.setProperty(
                `--xn-mascot-${scheme}-${band}`,
                mix(lighter, deeper, band / (BANDS - 1)),
            );
        }
    });

    function render(element) {
        if (element.dataset.xnMascotReady) return;
        element.dataset.xnMascotReady = "true";
        element.innerHTML =
            `<svg viewBox="0 0 ${WIDTH} ${HEIGHT}" shape-rendering="crispEdges" aria-hidden="true" focusable="false">` +
            `${restMarkup}</svg>`;
        const canvas = element.firstElementChild;

        let isPlaying = false;
        let played = 0;
        const play = () => {
            if (isPlaying || reducedMotion.matches) return;
            isPlaying = true;
            const name = played === 0 ? "wave" : AFTER_WAVE[(played - 1) % AFTER_WAVE.length];
            played += 1;
            const frames = ANIMATIONS[name];
            let index = 0;
            const step = () => {
                if (index === frames.length) {
                    canvas.innerHTML = restMarkup;
                    isPlaying = false;
                    return;
                }
                const frame = frames[index];
                canvas.innerHTML = drawFrame(frame);
                index += 1;
                setTimeout(step, frame[1]);
            };
            step();
        };

        // A star inside a link (the header's logo) never takes the pointer: a click always
        // lands on the link itself, whatever frame the star is drawing. The link plays the
        // star only while the pointer is over the star's own pixels, not over the text beside
        // it, and when the keyboard focuses the link. A star on its own plays when the pointer
        // enters it.
        const link = element.closest("a");
        if (link) {
            link.addEventListener("pointermove", (event) => {
                const star = element.getBoundingClientRect();
                const isOverStar =
                    event.clientX >= star.left &&
                    event.clientX <= star.right &&
                    event.clientY >= star.top &&
                    event.clientY <= star.bottom;
                if (isOverStar) play();
            });
            link.addEventListener("focusin", () => {
                if (link.matches(":focus-visible")) play();
            });
        } else {
            element.addEventListener("pointerenter", play);
        }
    }

    function renderAll() {
        document.querySelectorAll("[data-xn-mascot]").forEach(render);
    }

    // With instant navigation, `document$` emits after every page change.
    if (typeof document$ !== "undefined") {
        document$.subscribe(renderAll);
    } else if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", renderAll);
    } else {
        renderAll();
    }
})();
