// The driver hands the text of this file without its types to the web view, which runs it in a script world of its own
// before the scripts of the page. So it imports nothing but types.
import type { IPageProbe } from "./IPageProbe.ts";

/** The types of the events that the probe records. */
const _heardTypes: readonly string[] = ["pointerdown", "pointerup", "mousedown", "mouseup", "click", "keydown", "keyup",
    "dragenter", "drop", "blur", "focus", "paste", "copy", "cut"];

/** The milliseconds after which a wait looks again although it heard of no change. */
const _lookPause = 4;

/** For how many milliseconds a page that keeps the keys has had them. A window that comes back takes them twice. */
const _keysRest = 50;

/** How many characters of the element that got an event the probe keeps. */
const _targetLength = 80;

/** How many of the last events the text of a failure shows. */
const _shownEvents = 12;

/** The text of the element without the spaces around it. */
function TextOf(element: Element | null | undefined): string {
    return (element?.textContent ?? "").trim();
}

/** Tells when the page last changed, in frames, and calls the listeners after each change and each input. */
class PageChanges {
    /** What Heard gives. */
    private readonly _heard: IPageProbe["Heard"][number][] = [];

    /** What to call after a change. */
    private readonly _listeners = new Set<() => void>();

    /** When the page last lost or got the keys, in milliseconds since its start. */
    private _keysMoved = 0;

    /** The number of frames that were asked for and drawn. */
    private _frame = 0;

    /** The frame in which the page last changed. */
    private _changed = 0;

    /** Whether a frame is asked for. */
    private _isAsked = false;

    /** Listens from now on. */
    public constructor() {
        _heardTypes.forEach(type => {
            addEventListener(type, event => {
                this.Hear(event);
            }, { capture: true, passive: true });
        });
        new MutationObserver(() => {
            this._changed = this._frame;
            this.Tell();
        }).observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
    }

    /** The input that the page heard since the last call of ForgetHeard. */
    public get Heard(): IPageProbe["Heard"] {
        return this._heard;
    }

    /** The number of frames so far. */
    public get Frame(): number {
        return this._frame;
    }

    /** When the page last lost or got the keys, in milliseconds since its start. */
    public get KeysMoved(): number {
        return this._keysMoved;
    }

    /** Whether the page did not change since the frame before the last one. */
    public get IsAtRest(): boolean {
        return this._changed + 1 < this._frame;
    }

    /** Calls the listener after each change until the returned call. */
    public Follow(listener: () => void): () => void {
        this._listeners.add(listener);
        return () => {
            this._listeners.delete(listener);
        };
    }

    /**
     * Counts the next frame. The page asks for a frame only while someone waits for one, because a page that always
     * asks keeps the web process of WebKitGTK alive after the end of the app.
     */
    public AskForFrame(): void {
        if (this._isAsked) {
            return;
        }

        this._isAsked = true;
        requestAnimationFrame(() => {
            this._isAsked = false;
            this._frame++;
        });
    }

    /** Empties the list of the input. */
    public ForgetHeard(): void {
        this._heard.length = 0;
    }

    /** Records the input. */
    private Hear(event: Event): void {
        if (event.type === "blur" || event.type === "focus") {
            this._keysMoved = performance.now();
        }

        const [left, top] = event instanceof MouseEvent ? [event.clientX, event.clientY] : [-1, -1];
        const key = event instanceof KeyboardEvent ? event.key : "";
        const target = event.target instanceof Element ? event.target.outerHTML.slice(0, _targetLength) : "";
        this._heard.push({ Type: event.type, Left: left, Top: top, Key: key, Target: target });
        queueMicrotask(() => {
            this.Tell();
        });
    }

    /** Calls the listeners. */
    private Tell(): void {
        this._listeners.forEach(listener => {
            listener();
        });
    }
}

/** The probe of this page. */
class PageProbe implements IPageProbe {
    /** IPageProbe. */
    public readonly Blocked: string[] = [];

    /** The changes of the page. */
    private readonly _changes = new PageChanges();

    /** What Pointer gives. */
    private _pointer: IPageProbe["Pointer"] = null;

    /** Where the element of the last look at a spot was, and in which frame it came there. */
    private _spot: Readonly<{ Element: Element | null; Left: number; Top: number; Frame: number }> =
        { Element: null, Left: 0, Top: 0, Frame: 0 };

    /** Listens to the content policy and the pointer from now on. */
    public constructor() {
        addEventListener("securitypolicyviolation", ({ effectiveDirective: directive, blockedURI: address }) => {
            this.Blocked.push(`${directive} ${address}`);
        });
        addEventListener("pointermove", ({ clientX: left, clientY: top }) => {
            this._pointer = { Left: left, Top: top };
        }, { capture: true, passive: true });
    }

    /** IPageProbe. */
    public get Heard(): IPageProbe["Heard"] {
        return this._changes.Heard;
    }

    /** IPageProbe. */
    public get Pointer(): IPageProbe["Pointer"] {
        return this._pointer;
    }

    /** IPageProbe. */
    public get KeepsKeys(): boolean {
        return document.hasFocus() && performance.now() - this._changes.KeysMoved > _keysRest;
    }

    /** IPageProbe. */
    public ForgetHeard(): void {
        this._changes.ForgetHeard();
    }

    /** IPageProbe. */
    public Until(test: () => unknown, limit: number): Promise<string> {
        return new Promise(resolve => {
            const start = performance.now();

            /** Ends the wait when the test gives a value or the time is over. */
            const look = (): void => {
                const [value, problem] = this.Try(test);

                if (value !== null || performance.now() - start > limit) {
                    clearInterval(timer);
                    stop();
                    resolve(JSON.stringify(value === null ? { Failed: problem, Shown: this.Describe() }
                        : { Value: value }));
                }
            };
            const stop = this._changes.Follow(look);
            const timer = setInterval(look, _lookPause);
            look();
        });
    }

    /** IPageProbe. */
    public All(selector: string): readonly HTMLElement[] {
        return [...document.querySelectorAll<HTMLElement>(selector)]
            .filter(element => element.checkVisibility({ visibilityProperty: true }));
    }

    /** IPageProbe. */
    public Named(selector: string, name: string): HTMLElement | undefined {
        return this.All(selector).find(element => this.NameOf(element) === name);
    }

    /** IPageProbe. */
    public Labeled(label: string): ReturnType<IPageProbe["Labeled"]> {
        const control = [...document.querySelectorAll("label")].find(element => TextOf(element) === label)?.control;
        return [control, ...this.All("input, select, textarea")].filter(element => element instanceof HTMLInputElement
            || element instanceof HTMLSelectElement || element instanceof HTMLTextAreaElement)
            .find(element => element === control || element.getAttribute("aria-label") === label);
    }

    /** IPageProbe. */
    public SpotOf(element: Element): ReturnType<IPageProbe["SpotOf"]> {
        element.scrollIntoView({ block: "nearest" });
        const place = element.getBoundingClientRect();
        const [left, top] = [place.left + place.width / 2, place.top + place.height / 2];
        const last = this._spot;
        const isSame = last.Element === element && last.Left === left && last.Top === top;

        if (!isSame) {
            this._spot = { Element: element, Left: left, Top: top, Frame: this._changes.Frame };
        }

        if (!isSame || last.Frame >= this._changes.Frame || !this._changes.IsAtRest) {
            this._changes.AskForFrame();
            return null;
        }

        const hit = document.elementFromPoint(left, top);
        const isFree = place.width > 0 && hit !== null && (element.contains(hit) || hit.contains(element));
        return isFree ? { Left: left, Top: top } : null;
    }

    /** IPageProbe. */
    public Pages(): string {
        const tabs = this.All("[role=tab]")
            .map(tab => tab.getAttribute("aria-selected") === "true" ? "tab*" : "tab");
        const boxes = this.All("[role=tabpanel] .search-box").filter(box => box instanceof HTMLInputElement)
            .map(box => ({ Left: box.getBoundingClientRect().left,
                Word: `${box.value}${document.hasFocus() && document.activeElement === box ? "*" : ""}` }))
            .sort((one, other) => one.Left - other.Left);
        return `${tabs.join(", ")}; ${boxes.map(box => box.Word).join(" | ")}`;
    }

    /** IPageProbe. */
    public FirstTabLeft(): number {
        return Math.min(...this.All(".strip-entry").map(entry => entry.getBoundingClientRect().left));
    }

    /** IPageProbe. */
    public Toasts(): readonly string[] {
        return this.All(".toast").map(toast => [...toast.querySelectorAll(".toast-title, .toast-text")].map(TextOf)
            .join(": "));
    }

    /** IPageProbe. */
    public FilesStatus(): string {
        return TextOf(this.All(".files-status [role=status]")[0]);
    }

    /** IPageProbe. */
    public FileBoxes(): readonly string[] {
        return this.All("[data-game-file] .text-box").filter(box => box instanceof HTMLTextAreaElement)
            .map(box => box.value);
    }

    /** The name that the element has for the user. */
    private NameOf(element: Element): string {
        const [first] = element.getAttribute("aria-labelledby")?.split(" ") ?? [];
        return element.getAttribute("aria-label") ?? TextOf(first === undefined ? element
            : document.getElementById(first));
    }

    /** What the page shows, for the text of a failure. */
    private Describe(): readonly unknown[] {
        return [document.title, this.Pages(), this.FilesStatus(), this.FileBoxes(), this.Toasts(),
            document.hasFocus() ? "with the keys" : "without the keys", this.Heard.slice(-_shownEvents)];
    }

    /** The value of the test, null for none yet, and the error that it threw. */
    private Try(test: () => unknown): readonly [unknown, string] {
        try {
            const value = test();
            return [value === undefined || value === false || value === "" ? null : value, ""];
        } catch (error: unknown) {
            return [null, String(error)];
        }
    }
}

// The script runs once in each page, and not in a frame inside it.
if (window === window.top && !("probe" in globalThis)) {
    Object.defineProperty(globalThis, "probe", { value: new PageProbe() });
}