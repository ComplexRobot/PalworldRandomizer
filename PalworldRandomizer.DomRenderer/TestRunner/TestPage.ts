import { KeptState } from "./KeptState.ts";

/** The milliseconds on the clock of the tests in which the next frame has to come. jsdom draws 60 in a second. */
const _frameLimit = 100;

/** What the page needs of a window of jsdom beside its public members. */
declare interface IJsdomWindow {
    /** The document behind that of the page. */
    readonly _document: object;

    /** What waits for the next frame. */
    readonly _renderingScheduler: object;
}

/** Whether the page is a window of jsdom. */
function IsJsdomWindow(page: object): page is IJsdomWindow {
    return "_document" in page && "_renderingScheduler" in page;
}

/** Notes the listeners that tests add to the target, and returns a function that removes them. */
function WatchListeners(target: EventTarget): () => void {
    const add = target.addEventListener.bind(target);
    const added: Parameters<EventTarget["addEventListener"]>[] = [];
    target.addEventListener = (...listener: Parameters<EventTarget["addEventListener"]>) => {
        added.push(listener);
        add(...listener);
    };
    return () => {
        added.splice(0).forEach(([type, listener, options]) => {
            target.removeEventListener(type, listener, options);
        });
    };
}

/** The prototypes of the classes of the page, whose members tests replace. */
function Prototypes(): readonly object[] {
    return Object.getOwnPropertyNames(window).flatMap(name => {
        const value: unknown = Reflect.get(window, name);
        const prototype: unknown = typeof value === "function" ? value.prototype : null;
        return typeof prototype === "object" && prototype !== null ? [prototype] : [];
    });
}

/** The page of jsdom that the test files share. Each file gets it empty. */
export class TestPage {
    /** Removes the listeners that the tests added. */
    private readonly _removeListeners: readonly (() => void)[];

    /** The members of the page as they were at first. */
    private readonly _state: KeptState;

    /** Takes the page of the process. */
    private constructor() {
        this._removeListeners = [window, document].map(WatchListeners);
        this._state = new KeptState([globalThis, window, document, ...Prototypes()]);
    }

    /** Makes the page of the process. */
    public static async Make(): Promise<TestPage> {
        await import("global-jsdom/register");
        return new TestPage();
    }

    /** Empties the page and gives it back what it had at first. The timers of the test file have to be over. */
    public async Reset(): Promise<void> {
        this._state.Restore();
        this._removeListeners.forEach(remove => {
            remove();
        });
        document.head.replaceChildren();
        document.body.replaceChildren();
        [document.documentElement, document.body].forEach(element => {
            element.getAttributeNames().forEach(name => {
                element.removeAttribute(name);
            });
        });
        localStorage.clear();
        sessionStorage.clear();
        this.ForgetFrames();
        await this.CheckFrames();
    }

    /**
     * Forgets each function that waits for a frame, and the frame itself. A test with mock timers can take the timer of
     * the frame with it, and jsdom then waits for it forever. This uses private members of jsdom, because no public one
     * starts its frames again, so an update of jsdom can break it. CheckFrames then fails.
     */
    private ForgetFrames(): void {
        const newest = requestAnimationFrame(() => undefined);
        Array.from(Array(newest).keys()).forEach(id => {
            cancelAnimationFrame(id + 1);
        });
        const page: object = window;

        if (IsJsdomWindow(page)) {
            const { _document: inner, _renderingScheduler: { constructor: scheduler } } = page;
            Reflect.set(page, "_renderingScheduler", Reflect.construct(scheduler, [inner]));
        }
    }

    /** Waits for the next frame of the page. Throws an error when none comes. */
    private async CheckFrames(): Promise<void> {
        const hasFrame = await new Promise<boolean>(resolve => {
            requestAnimationFrame(() => {
                resolve(true);
            });
            setTimeout(resolve, _frameLimit, false);
        });

        if (!hasFrame) {
            throw new Error("The page of jsdom draws no frame any more after this file. ForgetFrames in "
                + "TestRunner/TestPage.ts uses private members of jsdom, which an update can have changed.");
        }
    }
}