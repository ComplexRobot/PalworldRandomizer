import { EditorView } from "@codemirror/view";
import { foldedRanges } from "@codemirror/language";
import { PlantFault } from "./Faults.ts";
import { panelIds, panelTitles } from "./Panels.ts";

/** The place of an element in the page: left, top, width and height. */
type Place = readonly [number, number, number, number];

/** The words that a tab of either docking library is found by. */
const _tabs = ".flexlayout__tab_button, .flexlayout__border_button, .dv-tab";

/** The events of a drag that the page counts. */
const _dragEvents = ["dragstart", "dragenter", "dragover", "drop", "dragend", "pointercancel", "compositionstart",
    "compositionend"] as const;

/** The time between two looks at the page, in milliseconds. */
const _interval = 100;

/** The longest frame since the last reset, the number of frames and the time of the last one. */
const _frames = { longest: 0, count: 0, last: 0 };

/** The number of each event since the page opened. */
const _events: Record<string, number> = {};

/** The errors that the page threw. */
const _errors: string[] = [];

/** Where the pointer was last seen, in the page and on the screen. */
let _pointer: readonly number[] = [];

/** The times of the start in milliseconds after the page began to load. */
const _marks: Record<string, number> = {};

/** The place of the element, or null when it is not shown. */
function PlaceOf(element: Element | null | undefined): Place | null {
    if (element?.checkVisibility({ visibilityProperty: true }) !== true) {
        return null;
    }

    const { left, top, width, height } = element.getBoundingClientRect();
    return width === 0 || height === 0 ? null : [left, top, width, height].map(Math.round) as unknown as Place;
}

/** The element in words: its control name, role, name and text. */
function Words(element: Element | null): string {
    if (element === null || element === document.body) {
        return "";
    }

    const control = element.closest("[data-control]")?.getAttribute("data-control") ?? "";
    const label = element.getAttribute("aria-label") ?? element.textContent.trim().slice(0, 40);
    return `${control}|${element.getAttribute("role") ?? element.tagName.toLowerCase()}|${label}`;
}

/** What the editor shows. */
function EditorState(): object | null {
    const content = document.querySelector<HTMLElement>(".cm-content");
    const view = content === null ? null : EditorView.findFromDOM(content);

    if (view === null) {
        return null;
    }

    const { state } = view;
    const line = state.doc.lineAt(state.selection.main.head);
    return {
        length: state.doc.length, line: line.number, text: line.text, column: state.selection.main.head - line.from,
        folded: foldedRanges(state).size, chips: document.querySelectorAll(".pal-chip").length,
        marks: document.querySelectorAll(".cm-lintRange-error").length,
        completions: Array.from(document.querySelectorAll(".cm-tooltip-autocomplete li"), row => row.textContent),
    };
}

/** Everything that the driver judges, read from the page as it is shown now. */
function Snapshot(): object {
    const tabs = Array.from(document.querySelectorAll<HTMLElement>(_tabs));
    const controls = Array.from(document.querySelectorAll<HTMLElement>("[data-control]"));
    return {
        kind: "state",
        size: [window.innerWidth, window.innerHeight],
        ratio: window.devicePixelRatio,
        dock: PlaceOf(document.querySelector("[data-dock]")),
        tabs: Object.fromEntries(panelIds.map(id => {
            const tab = tabs.find(candidate => candidate.textContent.trim() === panelTitles[id]);
            return [id, PlaceOf(tab)];
        })),
        panels: Object.fromEntries(panelIds.map(id => [id,
            PlaceOf(document.querySelector(`[data-panel="${id}"]`))])),
        controls: Object.fromEntries(controls.map(control => [control.dataset["control"] ?? "", {
            place: PlaceOf(control),
            value: control instanceof HTMLInputElement ? control.value : control.dataset["value"] ?? null,
            checked: control.getAttribute("aria-checked"),
        }])),
        menu: Array.from(document.querySelectorAll('[role="menuitem"]')).filter(item => PlaceOf(item) !== null)
            .map(item => [item.textContent.trim(), PlaceOf(item)]),
        rows: Array.from(document.querySelectorAll("[data-row]"), row => row.getAttribute("data-row")),
        focus: Words(document.activeElement),
        editor: EditorState(),
        pointer: _pointer,
        events: _events,
        errors: _errors,
        frames: _frames,
        marks: _marks,
        nodes: document.getElementsByTagName("*").length,
        heap: (performance as { memory?: { usedJSHeapSize: number } }).memory?.usedJSHeapSize ?? null,
    };
}

/** Hands the text to the host window, or to the server of the page in a browser. */
function Send(text: string): void {
    const host = (window as { external?: { sendMessage?: (text: string) => void } }).external;

    if (typeof host?.sendMessage === "function") {
        host.sendMessage(text);
    } else {
        void fetch("report", { method: "POST", body: text, keepalive: true });
    }
}

/** Measures each frame until the page closes. */
function CountFrame(time: number): void {
    if (_frames.last !== 0) {
        _frames.longest = Math.max(_frames.longest, time - _frames.last);
        _frames.count += 1;
    }

    _frames.last = time;
    requestAnimationFrame(CountFrame);
}

/** Notes the moment of the start and sends it when it is the last one. */
export function Mark(name: string): void {
    _marks[name] ??= performance.now();
}

/** Starts to watch the page and to send each change of it. The key F8 starts the count of the frames again. */
export function StartProbe(): void {
    let last = "";
    _marks["script"] = performance.now();
    window.addEventListener("error", event => _errors.push(event.message));
    window.addEventListener("unhandledrejection", event => _errors.push(String(event.reason)));
    window.addEventListener("pointermove", event => {
        _pointer = [event.clientX, event.clientY, event.screenX, event.screenY];
    }, true);
    window.addEventListener("dragover", event => {
        _pointer = [event.clientX, event.clientY, event.screenX, event.screenY];
    }, true);
    window.addEventListener("keydown", event => {
        if (event.key === "F8") {
            Object.assign(_frames, { longest: 0, count: 0, last: 0 });
        }
    }, true);

    for (const name of _dragEvents) {
        window.addEventListener(name, () => {
            _events[name] = (_events[name] ?? 0) + 1;
        }, true);
    }

    PlantFault();
    requestAnimationFrame(CountFrame);
    window.setInterval(() => {
        const text = JSON.stringify(Snapshot());

        if (text !== last) {
            last = text;
            Send(text);
        }
    }, _interval);
}

/** Notes that the page is usable once the editor, and the tree when it is not behind another panel, are drawn and a frame passed. */
export function WaitForUse(): void {
    const isTreeShown = PlaceOf(document.querySelector('[data-panel="areas"]')) !== null;

    if (document.querySelector(".cm-line") === null
        || (isTreeShown && document.querySelector("[data-row]") === null)) {
        requestAnimationFrame(WaitForUse);
        return;
    }

    requestAnimationFrame(() => {
        setTimeout(() => {
            Mark("usable");
        });
    });
}
