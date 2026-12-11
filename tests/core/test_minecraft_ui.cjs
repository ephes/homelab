const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");
const test = require("node:test");
const { runInNewContext } = require("node:vm");

function loadTile(fetch) {
    const scriptPath = resolve(__dirname, "../../src/apps/core/static/core/js/minecraft.js");
    const elements = { button: {}, '[role="status"]': {}, '[role="alert"]': {} };
    const { button, '[role="status"]': status, '[role="alert"]': error } = elements;
    const confirmations = [];
    const timers = new Map();
    let nextTimer = 0;
    let confirmStop = false;
    let submit;
    const form = {
        action: "/services/minecraft/power/",
        querySelector: (selector) => elements[selector],
        addEventListener(type, handler) {
            assert.equal(type, "submit");
            submit = () => handler({ preventDefault() {} });
        },
    };

    runInNewContext(readFileSync(scriptPath, "utf8"), {
        AbortController,
        URLSearchParams,
        FormData: class extends URLSearchParams {
            constructor() {
                super({ csrfmiddlewaretoken: "token" });
            }
        },
        document: { querySelector: () => form },
        window: {
            setTimeout(callback, timeout) {
                const id = ++nextTimer;
                timers.set(id, { callback, delay: timeout });
                return id;
            },
            clearTimeout: (id) => timers.delete(id),
            confirm(message) {
                confirmations.push(message);
                return confirmStop;
            },
        },
        fetch(url, options) {
            assert.equal(url, form.action);
            return fetch(options);
        },
    });

    return {
        button,
        status,
        error,
        confirmations,
        allowStop() {
            confirmStop = true;
        },
        submit: () => submit(),
        delays: () => Array.from(timers.values(), ({ delay }) => delay),
        runTimer(delay) {
            const entry = Array.from(timers).find(([, timer]) => timer.delay === delay);
            assert.ok(entry, `Expected a timer for ${delay} ms`);
            const [id, { callback }] = entry;
            timers.delete(id);
            return callback();
        },
    };
}

function stalledRequest(signal) {
    return new Promise((resolve, reject) => {
        signal?.addEventListener("abort", () => reject(signal.reason), { once: true });
    });
}

test("a starting Minecraft server can be stopped once systemd marks it active", async () => {
    const statuses = [
        { state: "starting", active: false },
        { state: "starting", active: true },
        { state: "stopping", active: false },
    ];
    const submissions = [];
    const tile = loadTile(async ({ method, body }) => {
        if (method === "POST") {
            submissions.push(Object.fromEntries(body));
            return { ok: true, json: async () => ({ state: "stopping" }) };
        }
        return { ok: true, json: async () => statuses.shift() };
    });
    const { button, status, confirmations } = tile;
    await new Promise(setImmediate);

    assert.equal(status.textContent, "Startet…");
    assert.equal(button.disabled, true);
    assert.deepEqual(tile.delays(), [2500]);

    await tile.runTimer(2500);
    assert.equal(status.textContent, "Startet…");
    assert.equal(button.textContent, "Stoppen");
    assert.equal(button.disabled, false);
    assert.deepEqual(tile.delays(), [2500]);

    await tile.submit();
    const prompt = "Minecraft stoppen? Wer gerade spielt, fliegt raus.";
    assert.deepEqual(confirmations, [prompt]);
    assert.deepEqual(submissions, []);

    tile.allowStop();
    await tile.submit();
    assert.deepEqual(confirmations, [prompt, prompt]);
    assert.deepEqual(submissions, [{ csrfmiddlewaretoken: "token", action: "stop" }]);
    assert.equal(button.disabled, true);

    await tile.runTimer(2500);
    assert.equal(status.textContent, "Stoppt…");
    assert.equal(button.disabled, true);
    assert.deepEqual(tile.delays(), [2500]);
});

test("status polling recovers after the response body stalls", async () => {
    let requests = 0;
    let firstSignal;
    const tile = loadTile(async ({ signal }) => {
        requests += 1;
        if (requests === 1) {
            firstSignal = signal;
            return { ok: true, json: () => stalledRequest(signal) };
        }
        return { ok: true, json: async () => ({ state: "running", active: true }) };
    });
    await new Promise(setImmediate);

    tile.runTimer(10000);
    await new Promise(setImmediate);
    assert.equal(firstSignal.aborted, true);
    assert.equal(tile.status.textContent, "Unbekannt");
    assert.deepEqual(tile.delays(), [30000]);

    await tile.runTimer(30000);
    assert.equal(requests, 2);
    assert.equal(tile.status.textContent, "Läuft");
    assert.deepEqual(tile.delays(), [30000]);
});

test("a GET cancelled by a power action cannot render or schedule a poll", async () => {
    let requests = 0;
    let statusSignal;
    let acceptCommand;
    const tile = loadTile(async ({ method, signal }) => {
        if (method === "POST") {
            return new Promise((resolve) => {
                acceptCommand = () => resolve({ ok: true, json: async () => ({ state: "starting" }) });
            });
        }
        requests += 1;
        if (requests === 1) {
            return { ok: true, json: async () => ({ state: "off", active: false }) };
        }
        statusSignal = signal;
        return { ok: true, json: () => stalledRequest(signal) };
    });
    await new Promise(setImmediate);

    const poll = tile.runTimer(30000);
    await new Promise(setImmediate);
    const submission = tile.submit();
    await poll;

    assert.equal(statusSignal.aborted, true);
    assert.equal(tile.status.textContent, "Startet…");
    assert.deepEqual(tile.delays(), [10000]);

    acceptCommand();
    await submission;
    assert.deepEqual(tile.delays(), [2500]);
});

for (const stalledAt of ["response headers", "response body"]) {
    test(`a power command with stalled ${stalledAt} is reconciled without replay`, async () => {
        const submissions = [];
        let powerSignal;
        const tile = loadTile(async ({ method, body, signal }) => {
            if (method === "POST") {
                submissions.push(Object.fromEntries(body));
                powerSignal = signal;
                if (stalledAt === "response headers") return stalledRequest(signal);
                return { ok: true, json: () => stalledRequest(signal) };
            }
            const state = submissions.length ? "running" : "off";
            return { ok: true, json: async () => ({ state, active: state === "running" }) };
        });
        await new Promise(setImmediate);

        const submission = tile.submit();
        await new Promise(setImmediate);
        assert.equal(tile.status.textContent, "Startet…");
        assert.equal(tile.button.disabled, true);

        tile.runTimer(10000);
        await submission;
        assert.equal(powerSignal.aborted, true);
        assert.match(tile.error.textContent, /Keine Bestätigung/);
        assert.equal(tile.button.disabled, true);
        assert.deepEqual(tile.delays(), [2500]);

        await tile.runTimer(2500);
        assert.equal(tile.status.textContent, "Läuft");
        assert.equal(tile.button.textContent, "Stoppen");
        assert.equal(tile.button.disabled, false);
        assert.match(tile.error.textContent, /Keine Bestätigung/);
        assert.deepEqual(submissions, [{ csrfmiddlewaretoken: "token", action: "start" }]);
        assert.deepEqual(tile.delays(), [30000]);
    });
}

for (const malformed of [
    null,
    { active: true },
    { state: "running", active: "false" },
    { state: "off" },
    { state: "starting", active: 0 },
    { state: "toString", active: true },
]) {
    test(`a malformed status ${JSON.stringify(malformed)} disables power until polling recovers`, async () => {
        const statuses = [
            malformed,
            { state: "running", active: true },
            { state: "off", active: false },
        ];
        const tile = loadTile(async () => ({ ok: true, json: async () => statuses.shift() }));
        await new Promise(setImmediate);

        assert.equal(tile.status.textContent, "Unbekannt");
        assert.equal(tile.button.disabled, true);
        assert.deepEqual(tile.delays(), [30000]);

        await tile.runTimer(30000);
        assert.equal(tile.status.textContent, "Läuft");
        assert.equal(tile.button.value, "stop");
        assert.equal(tile.button.disabled, false);
        assert.deepEqual(tile.delays(), [30000]);

        await tile.runTimer(30000);
        assert.equal(tile.status.textContent, "Aus");
        assert.equal(tile.button.value, "start");
        assert.equal(tile.button.disabled, false);
        assert.deepEqual(tile.delays(), [30000]);
    });
}

test("an active server with a TCP probe timeout is rechecked at startup cadence", async () => {
    const statuses = [
        { state: "unknown", active: true },
        { state: "running", active: true },
    ];
    const tile = loadTile(async () => ({ ok: true, json: async () => statuses.shift() }));
    await new Promise(setImmediate);

    assert.equal(tile.status.textContent, "Unbekannt");
    assert.equal(tile.button.value, "stop");
    assert.equal(tile.button.disabled, false);
    assert.deepEqual(tile.delays(), [2500]);

    await tile.runTimer(2500);
    assert.equal(tile.status.textContent, "Läuft");
    assert.equal(tile.button.value, "stop");
    assert.equal(tile.button.disabled, false);
    assert.deepEqual(tile.delays(), [30000]);
});

test("a failed start can be retried manually and then stopped normally", async () => {
    const states = ["off", "failed", "failed", "running", "off"];
    const actions = [];
    const tile = loadTile(async ({ method, body }) => {
        if (method === "POST") {
            const action = body.get("action");
            actions.push(action);
            return { ok: true, json: async () => ({ state: action === "start" ? "starting" : "stopping" }) };
        }
        const state = states.shift();
        return { ok: true, json: async () => ({ state, active: state === "running" }) };
    });
    await new Promise(setImmediate);

    await tile.submit();
    await tile.runTimer(2500);
    assert.equal(tile.status.textContent, "Minecraft-Dienst fehlgeschlagen");
    assert.equal(tile.button.textContent, "Starten");
    assert.equal(tile.button.disabled, false);
    await tile.runTimer(30000);
    assert.deepEqual(actions, ["start"]);

    const retry = tile.submit();
    assert.equal(tile.button.disabled, true);
    await tile.submit();
    await retry;
    await tile.runTimer(2500);
    assert.equal(tile.status.textContent, "Läuft");
    tile.allowStop();
    await tile.submit();
    await tile.runTimer(2500);
    assert.equal(tile.status.textContent, "Aus");
    assert.deepEqual(actions, ["start", "start", "stop"]);
});
