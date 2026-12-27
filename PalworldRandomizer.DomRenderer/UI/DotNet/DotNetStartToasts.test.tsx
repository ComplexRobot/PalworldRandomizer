import Assert from "node:assert/strict";
import { afterEach, test, type TestContext } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { DotNetStartFailure } from "../Host/DotNetStartFailure.js";
import type { DotNetStartState } from "../Host/DotNetStartState.js";
import type { IDotNetStart } from "../Host/IDotNetStart.js";
import { CloseButton } from "../Toasts/TestToasts.ts";
import { ToastCommands } from "../Toasts/ToastCommands.ts";
import { ToastStack } from "../Toasts/ToastStack.tsx";
import { ShowDotNetStart } from "./DotNetStartToasts.ts";

/** What the text of the toast about a start that takes too long tells the user to do. */
const _lateText = /open the app in a new browser tab\. On a slow connection, first wait longer/;

/** The milliseconds after which a start that has not ended gets a toast. */
const _limit = 60_000;

/** The title of the toast of a start that failed. */
const _failedTitle = "A part of the app did not start";

/** The title of the toast of a start that takes too long. */
const _lateTitle = "A part of the app has not started yet";

/** What the text of the toast about each failure tells the user to do. */
const _failures: readonly (readonly [DotNetStartFailure, RegExp])[] = [
    ["NotLoaded", /did not load\. Check the connection and reload the page/],
    ["NoMemory", /refused the memory .* Open the app in a new browser tab/],
    ["NotStarted", /cannot start\. Open the app in a new browser tab or in another browser/],
];

/** A start whose states a test sets. */
class PlannedStart implements IDotNetStart {
    /** Takes each state. */
    private _changed: ((state: DotNetStartState) => void) | null = null;

    /** Hands the callback the state of a start that goes on, and each later one. */
    public Watch(changed: (state: DotNetStartState) => void): () => void {
        this._changed = changed;
        changed({ Kind: "Starting" });
        return () => {
            this._changed = null;
        };
    }

    /** Tells the state. */
    public Change(state: DotNetStartState): void {
        act(() => {
            this._changed?.(state);
        });
    }
}

/** Holds the timers of the test, and draws the toasts of a start that goes on. */
function DrawStart(context: TestContext): PlannedStart {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const toasts = new ToastCommands();
    const start = new PlannedStart();
    ShowDotNetStart(start, toasts);
    render(<ToastStack Toasts={toasts} Texts={EnglishTexts} />);
    return start;
}

/** Lets the milliseconds pass. */
function Pass(context: TestContext, milliseconds: number): void {
    act(() => {
        context.mock.timers.tick(milliseconds);
    });
}

/** The text of the one toast that shows. */
function ShownText(): string {
    return screen.getByRole("alert").querySelector(".toast-text")?.textContent ?? "";
}

/** The titles of the toasts that show and stay until the user or the app closes them, from the top. */
function Titles(): readonly (string | undefined)[] {
    return screen.queryAllByRole("alert").map(toast => toast.querySelector(".toast-title")?.textContent);
}

/** Closes the one toast that shows. */
function CloseToast(): void {
    act(() => {
        CloseButton().click();
    });
}

afterEach(cleanup);

await test("a failed start shows one toast, which stays and says what to do about its reason", context => {
    const start = DrawStart(context);
    _failures.forEach(([reason, text]) => {
        start.Change({ Kind: "Failed", Reason: reason });
        Pass(context, 2 * _limit);
        Assert.deepEqual(Titles(), [_failedTitle], reason);
        Assert.match(ShownText(), text);
    });
});

await test("a start gets a toast once it takes 60 seconds, which leaves when .NET runs after all", context => {
    const start = DrawStart(context);
    Pass(context, _limit - 1);
    Assert.deepEqual(Titles(), []);
    Pass(context, 1);
    Assert.deepEqual(Titles(), [_lateTitle]);
    Assert.match(ShownText(), _lateText);
    start.Change({ Kind: "Running" });
    Assert.deepEqual(Titles(), []);
});

await test("the toast of a failure leaves when .NET runs after all", context => {
    const start = DrawStart(context);
    start.Change({ Kind: "Failed", Reason: "NotStarted" });
    Assert.deepEqual(Titles(), [_failedTitle]);
    start.Change({ Kind: "Running" });
    Assert.deepEqual(Titles(), []);
});

await test("a start that ends in time gets no toast later", context => {
    const start = DrawStart(context);
    Pass(context, _limit - 1);
    start.Change({ Kind: "Running" });
    Pass(context, 2 * _limit);
    Assert.deepEqual(Titles(), []);
});

await test("a failure takes the place of the toast about a late start, also after the user closed that", context => {
    [false, true].forEach(isClosed => {
        const start = DrawStart(context);
        Pass(context, _limit);

        if (isClosed) {
            CloseToast();
        }

        Assert.equal(Titles().length, isClosed ? 0 : 1);
        start.Change({ Kind: "Failed", Reason: "NotLoaded" });
        Assert.deepEqual(Titles(), [_failedTitle]);
        cleanup();
        context.mock.timers.reset();
    });
});