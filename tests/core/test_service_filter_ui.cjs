const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");
const test = require("node:test");
const { createContext, runInContext } = require("node:vm");

const staticDir = resolve(__dirname, "../../src/apps/core/static/core/js");

function element(props = {}) {
    const listeners = {};
    return {
        hidden: false,
        textContent: "",
        addEventListener(type, handler) {
            (listeners[type] ??= []).push(handler);
        },
        dispatch(type, event = {}) {
            const dispatched = {
                target: this,
                defaultPrevented: false,
                preventDefault() {
                    this.defaultPrevented = true;
                },
                ...event,
            };
            for (const handler of listeners[type] ?? []) handler(dispatched);
            return dispatched;
        },
        ...props,
    };
}

function card(name, description, extra = {}, group = null) {
    const parts = {
        ".service-name": { textContent: name },
        ".service-description": description === undefined ? null : { textContent: description },
        ...extra,
    };
    return element({
        querySelector: (selector) => parts[selector] ?? null,
        closest: (selector) => (selector === ".service-group" ? group : null),
    });
}

function loadDashboard(cards, { minecraftForm } = {}) {
    const focus = [];
    const input = element({
        value: "",
        focus: () => focus.push("focus"),
        select: () => focus.push("select"),
        blur: () => focus.push("blur"),
        closest: (selector) => (selector.split(",").map((s) => s.trim()).includes("input") ? input : null),
    });
    const status = element();
    const filter = element({
        hidden: true,
        querySelector: (selector) => ({ input, '[role="status"]': status })[selector],
    });
    const grid = element({
        querySelectorAll(selector) {
            assert.equal(selector, ".service-card");
            return cards;
        },
    });
    const document = element({
        querySelector: (selector) =>
            ({ ".service-filter": filter, "#services-grid": grid, "#minecraft-power": minecraftForm })[selector] ??
            null,
    });
    const context = createContext({ document, window: {} });
    const run = (name) => runInContext(readFileSync(resolve(staticDir, name), "utf8"), context);
    run("service-filter.js");

    const page = {
        context,
        run,
        input,
        status,
        filter,
        focus,
        type(value) {
            input.value = value;
            input.dispatch("input");
        },
        visible: () => cards.filter((c) => !c.hidden).map((c) => c.querySelector(".service-name").textContent),
        key(key, target = element({ closest: () => null }), extra = {}) {
            return document.dispatch("keydown", { key, target, ...extra });
        },
    };
    return page;
}

const services = () => [
    card("Grafana", "Metrics dashboards"),
    card("Projekt Verfürth (Staging)", "Practice website"),
    card("Minecraft", "Java server for the kids"),
    card("Paperless", undefined),
];

test("the filter is revealed by the script and narrows tiles by name and description", () => {
    const page = loadDashboard(services());
    assert.equal(page.filter.hidden, false);
    assert.deepEqual(page.visible(), ["Grafana", "Projekt Verfürth (Staging)", "Minecraft", "Paperless"]);

    page.type("graf");
    assert.deepEqual(page.visible(), ["Grafana"]);
    assert.equal(page.status.textContent, "");

    page.type("  DASHBOARDS ");
    assert.deepEqual(page.visible(), ["Grafana"]);

    page.type("verfurth");
    assert.deepEqual(page.visible(), ["Projekt Verfürth (Staging)"]);

    page.type("java kids");
    assert.deepEqual(page.visible(), ["Minecraft"]);

    page.type("paper");
    assert.deepEqual(page.visible(), ["Paperless"]);
});

test("a group heading is hidden while none of its tiles match", () => {
    const operations = element();
    const media = element();
    const cards = [
        card("Grafana", "Metrics dashboards", {}, operations),
        card("Nyxmon", "Monitoring", {}, operations),
        card("Jellyfin", "Video server", {}, media),
        card("Ungrouped", "Card outside any group"),
    ];
    const page = loadDashboard(cards);
    const shown = () => [operations, media].map((group) => !group.hidden);
    assert.deepEqual(shown(), [true, true]);

    page.type("video");
    assert.deepEqual(page.visible(), ["Jellyfin"]);
    assert.deepEqual(shown(), [false, true]);

    page.type("monitoring");
    assert.deepEqual(shown(), [true, false]);

    page.type("outside");
    assert.deepEqual(page.visible(), ["Ungrouped"]);
    assert.deepEqual(shown(), [false, false]);

    page.type("nothing here");
    assert.deepEqual(shown(), [false, false]);

    page.type("");
    assert.deepEqual(shown(), [true, true]);
});

test("the filter script avoids regular expression lookbehind for older Safari", () => {
    const source = readFileSync(resolve(staticDir, "service-filter.js"), "utf8");
    assert.doesNotMatch(source, /\(\?<[=!]/);
});

test("case folding does not depend on word position or special lowercase forms", () => {
    const page = loadDashboard([card("ΟΣΑ", "Greek"), card("Straßenbahn", "Fahrplan"), card("Minecraft", "Game"), card("Oﬃce", "Docs"), card("Café", "Menu ´ marks")]);

    page.type("ΟΣ");
    assert.deepEqual(page.visible(), ["ΟΣΑ"]);

    for (const query of ["STRASSE", "straße", "STRAẞE"]) {
        page.type(query);
        assert.deepEqual(page.visible(), ["Straßenbahn"], query);
    }

    page.type("MINECRAFT");
    assert.deepEqual(page.visible(), ["Minecraft"]);

    page.type("OFFICE");
    assert.deepEqual(page.visible(), ["Oﬃce"]);

    page.type("cafe");
    assert.deepEqual(page.visible(), ["Café"]);

    page.type("´");
    assert.deepEqual(page.visible(), ["Café"]);
    assert.equal(page.status.textContent, "");

    page.type("\u0301");
    assert.deepEqual(page.visible(), ["Café"]);
});

test("a filter without matches says so and clearing restores every tile", () => {
    const page = loadDashboard(services());

    page.type(" nothing here ");
    assert.deepEqual(page.visible(), []);
    assert.equal(page.status.textContent, "Keine Kachel passt zu „nothing here“.");

    const escape = page.input.dispatch("keydown", { key: "Escape" });
    assert.equal(escape.defaultPrevented, true);
    assert.equal(page.input.value, "");
    assert.equal(page.status.textContent, "");
    assert.equal(page.visible().length, 4);
    assert.deepEqual(page.focus, []);

    page.input.dispatch("keydown", { key: "Escape" });
    assert.deepEqual(page.focus, ["blur"]);
});

test("slash focuses the filter unless the user is typing or uses a modifier", () => {
    const page = loadDashboard(services());

    const slash = page.key("/");
    assert.equal(slash.defaultPrevented, true);
    assert.deepEqual(page.focus, ["focus", "select"]);

    page.focus.length = 0;
    assert.equal(page.key("/", page.input).defaultPrevented, false);
    assert.equal(page.key("/", element({ isContentEditable: true, closest: () => null })).defaultPrevented, false);
    assert.equal(page.key("/", undefined, { ctrlKey: true }).defaultPrevented, false);
    assert.equal(page.key("/", undefined, { metaKey: true }).defaultPrevented, false);
    assert.equal(page.key("x").defaultPrevented, false);
    assert.deepEqual(page.focus, []);
});

test("a restored field value is applied when the script starts", () => {
    const cards = services();
    const filter = loadDashboard(cards);
    filter.input.value = "mine";
    filter.run("service-filter.js");
    assert.deepEqual(filter.visible(), ["Minecraft"]);
});

test("the Minecraft control keeps working while its tile is filtered out", async () => {
    const formElements = { button: {}, '[role="status"]': {}, '[role="alert"]': {} };
    const minecraftForm = element({
        action: "/services/minecraft/power/",
        querySelector: (selector) => formElements[selector],
    });
    const cards = services();
    const page = loadDashboard(cards, { minecraftForm });

    page.type("grafana");
    assert.equal(cards[2].hidden, true);

    const timers = [];
    Object.assign(page.context, {
        AbortController,
        URLSearchParams,
        FormData: URLSearchParams,
        window: {
            setTimeout: (callback, delay) => timers.push(delay),
            clearTimeout() {},
            confirm: () => false,
        },
        fetch: async () => ({ ok: true, json: async () => ({ state: "running", active: true }) }),
    });
    page.run("minecraft.js");
    await new Promise(setImmediate);

    assert.equal(formElements['[role="status"]'].textContent, "Läuft");
    assert.equal(formElements.button.textContent, "Stoppen");
    assert.equal(formElements.button.disabled, false);
    assert.ok(timers.includes(30000));

    page.type("");
    assert.equal(cards[2].hidden, false);
});
