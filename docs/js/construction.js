// Keeps the editorial chrome truthful: the header marks the section being read, the
// chapters of the index fold from their titles, and the margins fit between the header
// and the footer.
(function () {
    "use strict";

    function markCurrentSection() {
        const wordmark = document.querySelector(".xn-wordmark");
        if (!wordmark) return;
        const root = new URL(wordmark.href, location.href).pathname;
        document.querySelectorAll(".xn-header__link[data-xn-section]").forEach((link) => {
            const section = root + link.dataset.xnSection;
            if (location.pathname.startsWith(section)) {
                link.setAttribute("aria-current", "page");
            } else {
                link.removeAttribute("aria-current");
            }
        });
    }

    const CHAPTER_CHOICES = "xnano.sidebar.chapters";

    function readChapterChoices() {
        try {
            return JSON.parse(sessionStorage.getItem(CHAPTER_CHOICES)) || {};
        } catch (error) {
            return {};
        }
    }

    function saveChapterChoice(title, isOpen) {
        const choices = readChapterChoices();
        choices[title] = isOpen;
        try {
            sessionStorage.setItem(CHAPTER_CHOICES, JSON.stringify(choices));
        } catch (error) {
            // Without storage, a choice lasts until the next page.
        }
    }

    // Chapters fold from their titles: reachable with Tab, toggled by a click, Enter or
    // Space. The chapter being read is always open. Any other chapter starts as zensical.toml
    // says: a title that starts with `open:` or `closed:` carries `data-xn-default`. Without
    // a marker a chapter is open, except the API reference, which is long and closed. A
    // chapter marked open keeps the reader's choice for the rest of the visit. A closed one
    // opens on the page where the reader opens it, and is closed again on the next page.
    function makeChaptersFoldable() {
        const choices = readChapterChoices();
        const chapters = document.querySelectorAll(
            ".md-sidebar--primary .md-nav--primary > .md-nav__list > .md-nav__item--section",
        );
        chapters.forEach((item) => {
            const label = item.querySelector(":scope > .md-nav__link");
            const toggle = item.querySelector(":scope > .md-nav__toggle");
            if (!label || !toggle || label.dataset.xnOperable) return;
            label.dataset.xnOperable = "true";
            const title = label.textContent.trim();
            const isReference = Boolean(item.querySelector("a[href*='api-reference/']"));
            const marker = item.dataset.xnDefault;
            const isClosedByDefault = marker ? marker === "closed" : isReference;
            if (!toggle.checked) toggle.checked = !isClosedByDefault && (choices[title] ?? true);
            label.tabIndex = 0;
            label.setAttribute("role", "button");
            const sync = () => label.setAttribute("aria-expanded", String(toggle.checked));
            sync();
            toggle.addEventListener("change", () => {
                sync();
                if (!isClosedByDefault) saveChapterChoice(title, toggle.checked);
            });
            label.addEventListener("keydown", (event) => {
                if (event.key !== "Enter" && event.key !== " ") return;
                event.preventDefault();
                // The theme may toggle on Enter itself; only toggle when nothing else did.
                const before = toggle.checked;
                setTimeout(() => {
                    if (toggle.checked !== before) return;
                    toggle.checked = !before;
                    toggle.dispatchEvent(new Event("change", { bubbles: true }));
                });
            });
        });
        // Chapters slide open and closed only after the index shows its first state, so a
        // page never opens with the chapters chosen above sliding into place.
        const index = document.querySelector(".md-sidebar--primary .md-nav--primary");
        if (index && !index.dataset.xnFolding) {
            requestAnimationFrame(() => {
                requestAnimationFrame(() => {
                    index.dataset.xnFolding = "animated";
                });
            });
        }
    }

    // The index and the contents stick below the header and end where the footer starts.
    // Each one gets the room between those two edges as `--xn-margin-height`, so a margin
    // taller than that room scrolls on its own and its last rows stay reachable.
    let isMeasuring = false;

    function measureMargins() {
        isMeasuring = false;
        const page = document.querySelector(".md-main__inner");
        if (!page) return;
        const bottom = Math.min(window.innerHeight, page.getBoundingClientRect().bottom);
        document.querySelectorAll(".md-sidebar").forEach((margin) => {
            const scrollwrap = margin.querySelector(".md-sidebar__scrollwrap");
            if (!scrollwrap || getComputedStyle(margin).position !== "sticky") {
                margin.style.removeProperty("--xn-margin-height");
                return;
            }
            const room = Math.max(0, bottom - scrollwrap.getBoundingClientRect().top);
            margin.style.setProperty("--xn-margin-height", `${Math.floor(room)}px`);
        });
    }

    function scheduleMeasure() {
        if (isMeasuring) return;
        isMeasuring = true;
        requestAnimationFrame(measureMargins);
    }

    window.addEventListener("scroll", scheduleMeasure, { passive: true });
    window.addEventListener("resize", scheduleMeasure);
    // The page grows as its pictures load and its sections open.
    const pageSize = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(scheduleMeasure);

    function update() {
        markCurrentSection();
        makeChaptersFoldable();
        const page = document.querySelector(".md-main__inner");
        if (pageSize && page) {
            pageSize.disconnect();
            pageSize.observe(page);
        }
        measureMargins();
    }

    // With instant navigation, `document$` emits after every page change.
    if (typeof document$ !== "undefined") {
        document$.subscribe(update);
    } else if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", update);
    } else {
        update();
    }
})();
