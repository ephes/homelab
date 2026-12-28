(() => {
    const filter = document.querySelector(".service-filter");
    const grid = document.querySelector("#services-grid");
    if (!filter || !grid) return;

    const input = filter.querySelector("input");
    const status = filter.querySelector('[role="status"]');

    // Case- and accent-insensitive, independent of the browser locale.
    // NFKD unfolds ligatures ("ﬃ" -> "ffi") and splits accents from their
    // letters; only marks that follow a base character are dropped ("verfurth"
    // finds "Verfürth"), so a standalone accent such as "´" (NFKD: space +
    // mark) or a leading combining mark stays searchable. No lookbehind, so
    // older Safari versions parse the script. "strasse" finds "Straße", and a Greek final
    // sigma matches the medial form.
    function normalize(value) {
        return value
            .normalize("NFKD")
            .replace(/([^\s\p{M}])\p{M}+/gu, "$1")
            .toLowerCase()
            .replace(/ß/g, "ss")
            .replace(/ς/g, "σ");
    }

    // Cards are only hidden, never removed, so scripts inside a tile (the
    // Minecraft power control) keep running while the tile is filtered out.
    const cards = Array.from(grid.querySelectorAll(".service-card"), (card) => ({
        card,
        group: card.closest(".service-group"),
        text: normalize(
            [".service-name", ".service-description"]
                .map((selector) => card.querySelector(selector)?.textContent ?? "")
                .join(" "),
        ),
    }));

    const groups = new Set(cards.map(({ group }) => group).filter(Boolean));

    function apply() {
        const terms = normalize(input.value).split(/\s+/).filter(Boolean);
        let shown = 0;
        const shownGroups = new Set();
        for (const { card, group, text } of cards) {
            const match = terms.every((term) => text.includes(term));
            card.hidden = !match;
            if (match) {
                shown += 1;
                shownGroups.add(group);
            }
        }
        // A group heading without a matching tile is hidden with its section.
        for (const group of groups) group.hidden = !shownGroups.has(group);
        status.textContent = shown === 0 ? `Keine Kachel passt zu „${input.value.trim()}“.` : "";
    }

    function clear() {
        input.value = "";
        apply();
    }

    input.addEventListener("input", apply);
    input.addEventListener("keydown", (event) => {
        if (event.key !== "Escape") return;
        event.preventDefault();
        if (input.value) {
            clear();
        } else {
            input.blur();
        }
    });

    document.addEventListener("keydown", (event) => {
        if (event.key !== "/" || event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return;
        const target = event.target;
        if (target?.isContentEditable || target?.closest?.("input, textarea, select")) return;
        event.preventDefault();
        input.focus();
        input.select();
    });

    filter.hidden = false;
    // A browser may restore the field's text on back navigation.
    apply();
})();
