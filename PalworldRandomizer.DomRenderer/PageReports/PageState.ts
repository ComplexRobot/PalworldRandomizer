import { IsShown } from "./IsShown.ts";

/** The milliseconds in which the page counts the frames that the browser draws. */
const _frameMilliseconds = 1000;

/** The milliseconds of a second. */
const _secondMilliseconds = 1000;

/** The selector of the elements that a list of controls can hold. */
const _controlSelector = "a, button, input, h1, h2, h3, [role]:not([role=presentation]), [aria-label]";

/** The selector of the elements that the page itself keeps out of the list of controls, with all that they hold. */
const _keptOutSelector = "[aria-hidden=true], [inert]";

/** The most elements of a kind that one text names, because the browser limits the length of a message. */
const _mostElements = 150;

/** The most characters of the name of an element. */
const _nameLength = 40;

/** A press of the mouse that the page got, with times in milliseconds since the load of the page. */
interface IPress {
    /** The time of the press. */
    readonly Began: number;

    /** The time at which the release came or the browser canceled the press, or null before that. */
    readonly Ended: number | null;

    /** Whether the browser canceled the press. */
    readonly IsCanceled: boolean;
}

/** The milliseconds as seconds in words. */
function Seconds(milliseconds: number): string {
    return `${(milliseconds / _secondMilliseconds).toFixed(1)} seconds`;
}

/** The role and the name of the element. */
function NameOf(element: Element): string {
    const name = (element.getAttribute("aria-label") ?? element.textContent).replace(/\s+/g, " ").trim();
    return `${element.getAttribute("role") ?? element.localName} '${name.slice(0, _nameLength)}'`;
}

/** Whether the page hides the element or gives it no place. */
function IsHidden(element: Element): boolean {
    const box = element.getBoundingClientRect();
    return !IsShown(element) || box.width === 0 || box.height === 0;
}

/**
 * Tells the tests after a failure what the page itself knows: whether the browser draws its frames, whether the last
 * press of the mouse ended, and which elements it shows. It only reads the page.
 */
export class PageState {
    /** The document of the page. */
    private readonly _document: Document;

    /** The window of the page. */
    private readonly _view: Window;

    /** The last press of the mouse, or null before the first one. */
    private _press: IPress | null = null;

    /** Watches the presses of the mouse in the page of the document, before every listener of the page. */
    public constructor(document: Document) {
        const view = document.defaultView;

        if (view === null) {
            throw new Error("The document has no window to read.");
        }

        this._document = document;
        this._view = view;
        const watching: AddEventListenerOptions = { capture: true, passive: true };
        view.addEventListener("pointerdown", () => {
            this._press = { Began: view.performance.now(), Ended: null, IsCanceled: false };
        }, watching);
        view.addEventListener("pointerup", () => {
            this.EndPress(false);
        }, watching);
        view.addEventListener("pointercancel", () => {
            this.EndPress(true);
        }, watching);
    }

    /**
     * The state of the page in words. Counts the frames before it reads the place of any element, because such a read
     * makes the page lay itself out, and the page may wait for just that.
     */
    public async Read(): Promise<string> {
        const frames = await this.CountFrames();
        const elements = Array.from(this._document.querySelectorAll(_controlSelector));
        const hidden = new Set(elements.filter(IsHidden));
        const shown = elements.filter(element => !hidden.has(element));
        const hiddenNames = Array.from(hidden).slice(0, _mostElements).map(NameOf);
        const focus = this._document.hasFocus() ? "with" : "without";
        const size = `${String(this._view.innerWidth)}x${String(this._view.innerHeight)}`;
        return [
            frames,
            `The page is ${this._document.visibilityState}, ${focus} the focus of the keyboard.`,
            this.PressText(),
            `The page hides ${String(hidden.size)} elements: ${hiddenNames.join(", ")}`,
            `The page shows ${String(shown.length)} elements in its window of ${size}:`,
            ...shown.slice(0, _mostElements).map(element => this.LineOf(element)),
        ].join("\n");
    }

    /** Notes that the last press ended now. */
    private EndPress(isCanceled: boolean): void {
        if (this._press !== null) {
            this._press = { ...this._press, Ended: this._view.performance.now(), IsCanceled: isCanceled };
        }
    }

    /** Counts the frames that the browser draws for a while, and tells their number. */
    private async CountFrames(): Promise<string> {
        const view = this._view;
        const began = view.performance.now();
        let frames = 0;
        let request = 0;

        /** Counts a frame and asks for the next one. */
        function Count(): void {
            frames++;
            request = view.requestAnimationFrame(Count);
        }

        request = view.requestAnimationFrame(Count);
        await new Promise<void>(resolve => {
            view.setTimeout(resolve, _frameMilliseconds);
        });
        view.cancelAnimationFrame(request);
        return `The browser drew ${String(frames)} frames of the page in ${Seconds(view.performance.now() - began)}.`;
    }

    /** Tells of the last press of the mouse and its end. */
    private PressText(): string {
        const press = this._press;

        if (press === null) {
            return "The page got no press of the mouse.";
        }

        const now = this._view.performance.now();
        const start = `The page got the last press of the mouse ${Seconds(now - press.Began)} ago`;

        if (press.Ended === null) {
            return `${start} and no release after it.`;
        }

        return `${start}, and ${press.IsCanceled ? "the browser canceled it" : "its release"} `
            + `${Seconds(now - press.Ended)} ago.`;
    }

    /** Describes the element in one line: its role and name, its place, and what keeps it from the user or the list. */
    private LineOf(element: Element): string {
        const box = element.getBoundingClientRect();
        const place = `${box.left.toFixed()},${box.top.toFixed()} size ${box.width.toFixed()}x${box.height.toFixed()}`;
        const top = this._document.elementFromPoint(box.left + (box.width / 2), box.top + (box.height / 2));
        const covered = element.contains(top) ? "" : ", covered or outside the window";
        const keptOut = element.closest(_keptOutSelector) === null ? "" : ", kept out of the list of controls";
        return `${NameOf(element)} at ${place}${covered}${keptOut}`;
    }
}