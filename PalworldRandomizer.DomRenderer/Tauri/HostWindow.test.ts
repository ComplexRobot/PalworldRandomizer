import Assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import { mockIPC } from "@tauri-apps/api/mocks";
import { NewWindow } from "../RendererTests/NewWindow.ts";
import { RunOnMac } from "../UI/Shared/TestSystem.ts";
import { HostWindow } from "./HostWindow.ts";

/** Fails a call of the window that no test expects. */
function FailOnUse(): Promise<never> {
    return Promise.reject(new Error("The test expects no such call of the window."));
}

/** A window that a test resizes, and whose state it tells in the order that it likes. */
class PlannedWindow {
    /** The window as the UI controls it, which fails the test on an error. */
    public readonly Host = new HostWindow({
        setTitle: FailOnUse,
        minimize: FailOnUse,
        toggleMaximize: FailOnUse,
        close: FailOnUse,
        isFullscreen: () => this.WaitForAnswer(),
        isMaximized: () => this.WaitForAnswer(),
        onResized: listener => this.Listen(listener),
        outerPosition: FailOnUse,
        innerSize: FailOnUse,
        setPosition: FailOnUse,
        startDragging: FailOnUse,
    }, Assert.ifError);

    /** What runs after each change of the size. */
    private readonly _listeners = new Set<() => void>();

    /** Answers each question for the state that has no answer yet, in the order of the questions. */
    private readonly _answers: ((state: boolean) => void)[] = [];

    /** The number of listeners to the size. */
    public get ListenerCount(): number {
        return this._listeners.size;
    }

    /** Changes the size of the window. */
    public Resize(): void {
        this._listeners.forEach(listener => {
            listener();
        });
    }

    /** Answers the newest question with the state, and then every older one with the opposite. */
    public async AnswerNewestFirst(state: boolean): Promise<void> {
        const [newest, ...older] = this._answers.splice(0).reverse();
        newest?.(state);
        await NextTurn();
        older.forEach(answer => {
            answer(!state);
        });
        await NextTurn();
    }

    /** Settles with the answer that the test gives. */
    private WaitForAnswer(): Promise<boolean> {
        return new Promise(resolve => {
            this._answers.push(resolve);
        });
    }

    /** Adds the listener, and gives the function that takes it away. */
    private Listen(listener: () => void): Promise<() => void> {
        this._listeners.add(listener);
        return Promise.resolve(() => {
            this._listeners.delete(listener);
        });
    }
}

await test("an older answer that comes last changes neither the maximized nor the full screen state", async context => {
    RunOnMac(context);

    for (const watch of ["WatchMaximized", "WatchFullScreen"] as const) {
        const window = new PlannedWindow();
        const told: boolean[] = [];
        window.Host[watch](state => {
            told.push(state);
        });
        await NextTurn();

        for (const state of [true, false]) {
            window.Resize();
            window.Resize();
            await window.AnswerNewestFirst(state);
        }

        Assert.deepEqual(told, [true, false], watch);
    }
});

await test("a watch tells the state now, and ends with its listener and the answers still to come", async context => {
    RunOnMac(context);

    for (const watch of ["WatchMaximized", "WatchFullScreen"] as const) {
        const window = new PlannedWindow();
        const told: boolean[] = [];
        const end = window.Host[watch](state => {
            told.push(state);
        });
        await NextTurn();
        await window.AnswerNewestFirst(true);
        Assert.deepEqual([told, window.ListenerCount], [[true], 1], watch);
        window.Resize();
        end();
        await window.AnswerNewestFirst(false);
        Assert.deepEqual([told, window.ListenerCount], [[true], 0], watch);
    }
});

await test("a move without the left button, which came up over another window, ends the drag", () => {
    const page = NewWindow();
    const pageParts = ["window", "document", "AbortController"] as const;
    pageParts.forEach(part =>
        Object.defineProperty(globalThis, part, { value: page[part], configurable: true }));
    const commands: string[] = [];
    mockIPC(command => commands.push(command));
    [0, 1].forEach(buttons => {
        new PlannedWindow().Host.StartMove(new page.MouseEvent("mousedown"));
        page.document.dispatchEvent(new page.MouseEvent("mousemove", { buttons, screenX: 9 }));
    });
    Assert.deepEqual(commands, ["StartDrag"]);
});