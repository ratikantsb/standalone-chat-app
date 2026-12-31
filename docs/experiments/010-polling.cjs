// Run from the repository root against a fresh single-worker server.
const assert = require("node:assert/strict");
const {spawn, execFileSync} = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {setTimeout: wait} = require("node:timers/promises");

const base = "http://127.0.0.1:8000/";
const useLive = process.argv.includes("--live");
const roomUrl = useLive ? base + "?mode=live" : base;
const duration = 10000;
const offsets = [350, 2010, 3300, 5250, 7300];
const browsers = [];

// Use a private pipe for each disposable profile. No debugging TCP port.
async function openReader(index) {
    const directory = fs.mkdtempSync(path.join(os.tmpdir(), "poll-010-"));
    const child = spawn(path.join(process.env.ProgramFiles, "Google/Chrome/Application/chrome.exe"), [
        "--user-data-dir=" + directory, "--no-first-run", "--no-default-browser-check",
        "--disable-background-networking", "--remote-debugging-pipe",
        "--window-size=540,660", "--window-position=" + index * 550 + ",0", "--new-window", roomUrl
    ], {stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"]});
    const requests = new Map();
    let buffer = "", sequence = 0;
    child.stdio[4].setEncoding("utf8");
    child.stdio[4].on("data", data => {
        const frames = (buffer + data).split("\0");
        buffer = frames.pop();
        for (const frame of frames) {
            const event = JSON.parse(frame);
            if (requests.has(event.id)) {
                requests.get(event.id)(event);
                requests.delete(event.id);
            }
        }
    });
    async function call(method, params = {}, sessionId) {
        const id = ++sequence;
        const result = await new Promise((resolve, reject) => {
            const timer = setTimeout(() => reject(Error(method + " timed out")), 6000);
            requests.set(id, event => { clearTimeout(timer); resolve(event); });
            child.stdio[3].write(JSON.stringify({id, method, params, sessionId}) + "\0");
        });
        if (result.error) throw Error(result.error.message);
        return result.result;
    }
    browsers.push(() => call("Browser.close").catch(() => child.kill()));
    let page;
    for (let i = 0; i < 80 && !page; i++) {
        await wait(100);
        page = (await call("Target.getTargets")).targetInfos.find(t => t.type === "page" && t.url === roomUrl);
    }
    assert(page, "Chrome did not load the local room");
    const {windowId} = await call("Browser.getWindowForTarget", {targetId: page.targetId});
    await call("Browser.setWindowBounds", {windowId, bounds: {windowState: "normal"}});
    await call("Browser.setWindowBounds", {windowId, bounds: {left: index * 550, top: 0, width: 540, height: 660}});
    const {sessionId} = await call("Target.attachToTarget", {targetId: page.targetId, flatten: true});
    await call("Page.bringToFront", {}, sessionId);
    await wait(500);
    // Keep only these two disposable benchmark windows above other windows.
    execFileSync("powershell.exe", ["-NoProfile", "-Command",
        `Add-Type -Name Window -Namespace Trial -MemberDefinition '[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool SetWindowPos(System.IntPtr w, System.IntPtr z, int x, int y, int cx, int cy, uint flags);'
        $handle = (Get-Process -Id ${child.pid}).MainWindowHandle
        if (!$handle -or ![Trial.Window]::SetWindowPos($handle, [IntPtr](-1), ${index * 550}, 0, 540, 660, 64)) {exit 1}`
    ], {windowsHide: true});
    await call("Browser.setWindowBounds", {windowId, bounds: {windowState: "minimized"}});
    await wait(350);
    await call("Browser.setWindowBounds", {windowId, bounds: {windowState: "normal"}});
    await call("Page.bringToFront", {}, sessionId);
    return async expression => {
        const r = await call("Runtime.evaluate", {expression, returnByValue: true}, sessionId);
        if (r.exceptionDetails) throw Error(r.exceptionDetails.exception.description);
        return r.result.value;
    };
}

// Executed in the page. Record DOM insertion rather than paint or POST completion.
function observe() {
    const clock = () => performance.timeOrigin + performance.now();
    window.trace = {sent: [], rows: [], hidden: document.hidden};
    document.addEventListener("visibilitychange", () => { if (document.hidden) trace.hidden = true; });
    form.addEventListener("submit", () => trace.sent.push([draft.value, clock()]), true);
    new MutationObserver(changes => {
        for (const change of changes) {
            for (const node of change.addedNodes) trace.rows.push([node.textContent, clock(), node.dataset.id]);
        }
    }).observe(list, {childList: true});
    performance.setResourceTimingBufferSize(1000);
    return [navigator.userAgent, screenX, screenY, outerWidth, outerHeight];
}

function scheduleTrial(index, start, ms, messages) {
    if (ms) {
        interval.value = String(ms);
        interval.dispatchEvent(new Event("change"));
    }
    messages.forEach(({text, offset}, i) => {
        if (i % 2 !== index) return;
        setTimeout(() => {
            draft.value = text;
            draft.dispatchEvent(new Event("input"));
            form.requestSubmit();
        }, start + offset - performance.timeOrigin - performance.now());
    });
}

function collect(liveMode) {
    const reads = performance.getEntriesByType("resource")
        .filter(r => r.name.includes(liveMode ? "/message/" : "/message/fetch-new/?after="))
        .map(r => [performance.timeOrigin + r.startTime, performance.timeOrigin + r.responseEnd, r.responseStatus]);
    return {...trace, reads, hidden: trace.hidden || document.hidden};
}

async function main() {
    const snapshot = async () => (await fetch(base + "message/fetch-new/")).json();
    if (!useLive) assert.deepEqual(await snapshot(), {messages: [], next_after: 0});
    assert.equal((await fetch(base)).status, 200);
    assert.equal((await fetch(base + "missing")).status, 404);
    const readers = [await openReader(0), await openReader(1)];
    const both = expr => Promise.all(readers.map(run => run(expr)));
    const loading = useLive ? "socket.readyState !== WebSocket.OPEN" : "snapshot";
    for (let i = 0; i < 8; i++) {
        await wait(1000);
        if ((await both(`!document.hidden && !(${loading}) && cursor === 0`)).every(Boolean)) break;
    }
    const ready = await both(`[document.visibilityState, ${loading}, cursor, screenX, screenY, outerWidth, screen.availWidth]`);
    console.error(ready);
    assert(ready.every(([state, loading, id]) => state === "visible" && !loading && id === 0));
    const profiles = await both("(" + observe + ")()");
    console.log(JSON.stringify({profiles, node: process.version, os: os.release(),
        revision: execFileSync("git", ["rev-parse", "HEAD"], {encoding: "utf8"}).trim(),
        started: new Date().toISOString(), duration, offsets}));
    let trial = 0, sent = 0;
    for (const ms of [1000, 2000, 2000, 1000]) {
        for (const active of [false, true]) {
            const number = ++trial;
            const messages = active ? offsets.map((offset, i) => ({text: "T" + number + "-" + i, offset})) : [];
            const start = Date.now() + 300;
            await Promise.all(readers.map((run, index) => run("(" + scheduleTrial + ")(" +
                [index, start, useLive ? 0 : ms, JSON.stringify(messages)].join(",") + ")")));
            await wait(start + duration + 250 - Date.now());
            const data = await both("(" + collect + ")(" + useLive + ")");
            const relative = t => Math.round((t - start) * 10) / 10;
            const polls = data.map(d => d.reads.filter(([t]) => t >= start && t < start + duration)
                .map(([a, b, status]) => [relative(a), relative(b), status]));
            const pairs = messages.map(({text, offset}, i) => {
                const submit = data[i % 2].sent.find(([key]) => key === text);
                const rows = data[1 - i % 2].rows.filter(([key]) => key === text);
                return {text, offset, sent: submit ? relative(submit[1]) : null,
                    rendered: rows.map(row => relative(row[1])), ids: rows.map(row => row[2])};
            });
            const hidden = data.some(d => d.hidden);
            console.log(JSON.stringify({number, ms, active, start, hidden, polls, pairs}));
            assert(!hidden, "A reader became hidden");
            if (useLive) {
                assert(data.every(d => !d.reads.length && d.rows.length === sent + pairs.length));
                assert(pairs.every(p => p.rendered.length === 1));
                assert((await both("socket.readyState === WebSocket.OPEN")).every(Boolean));
            } else {
                assert(polls.every(p => p.length && p.every(r => r[2] === 200)));
            }
            assert(pairs.every(p => p.sent !== null && Math.abs(p.sent - p.offset) < 100));
            sent += pairs.length;
        }
    }
    if (useLive) {
        console.log(JSON.stringify({mode: "live", sent, counts: await both("list.children.length")}));
        return;
    }
    const room = await snapshot();
    assert.equal(room.next_after, sent);
    console.log(JSON.stringify({accepted: room.messages.length, last: room.next_after}));
}

main().catch(error => { console.error(error); process.exitCode = 1; })
    .finally(() => Promise.all(browsers.map(close => close())));
