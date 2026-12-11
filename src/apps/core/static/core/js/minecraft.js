(() => {
    const form = document.querySelector("#minecraft-power");
    const button = form.querySelector("button");
    const status = form.querySelector('[role="status"]');
    const error = form.querySelector('[role="alert"]');
    const labels = {
        off: "Aus",
        failed: "Minecraft-Dienst fehlgeschlagen",
        starting: "Startet…",
        running: "Läuft",
        stopping: "Stoppt…",
        unknown: "Unbekannt",
    };
    const requestDeadline = 10000;
    let timer;
    let statusRequest;

    function render(state, active = false) {
        const canStop = active && state !== "stopping";
        status.textContent = labels[state] ?? labels.unknown;
        button.value = canStop || state === "stopping" ? "stop" : "start";
        button.textContent = button.value === "stop" ? "Stoppen" : "Starten";
        button.disabled = state !== "off" && state !== "failed" && !canStop;
    }

    async function refresh() {
        const request = new AbortController();
        statusRequest = request;
        const deadline = window.setTimeout(() => request.abort(), requestDeadline);
        let state = "unknown";
        let active = false;
        try {
            const response = await fetch(form.action, { signal: request.signal });
            if (response.ok) {
                const data = await response.json();
                if (
                    typeof data?.state === "string" &&
                    Object.hasOwn(labels, data.state) &&
                    typeof data.active === "boolean"
                ) {
                    ({ state, active } = data);
                }
            }
        } catch {
            // A failed status request is shown as unknown and retried later.
        } finally {
            window.clearTimeout(deadline);
        }

        if (statusRequest !== request) return;
        statusRequest = null;
        render(state, active);
        const transitioning = state === "starting" || state === "stopping" || (state === "unknown" && active);
        timer = window.setTimeout(refresh, transitioning ? 2500 : 30000);
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (button.disabled) return;

        const action = button.value;
        if (action === "stop" && !window.confirm("Minecraft stoppen? Wer gerade spielt, fliegt raus.")) return;

        window.clearTimeout(timer);
        const pendingStatus = statusRequest;
        statusRequest = null;
        pendingStatus?.abort();
        const expectedState = action === "start" ? "starting" : "stopping";
        render(expectedState);
        error.textContent = "";

        const body = new URLSearchParams(new FormData(form));
        body.set("action", action);
        const request = new AbortController();
        const deadline = window.setTimeout(() => request.abort(), requestDeadline);
        let state = "unknown";
        let message = "Keine Bestätigung für den Minecraft-Befehl erhalten.";
        try {
            const response = await fetch(form.action, { method: "POST", body, signal: request.signal });
            const data = await response.json();
            if (response.ok && data?.state === expectedState) {
                state = expectedState;
                message = "";
            } else if (!response.ok && typeof data?.error === "string" && data.error) {
                message = data.error;
            }
        } catch {
            // The server may have accepted the command before the receipt was lost.
        } finally {
            window.clearTimeout(deadline);
        }
        render(state);
        error.textContent = message;
        timer = window.setTimeout(refresh, 2500);
    });

    refresh();
})();
