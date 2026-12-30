import type { IHostWindow } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IHostWindow.js";
import type { IQuestion } from "./IQuestion.ts";
import { Until } from "./Waiting.ts";

/** The milliseconds after which an answer of the window is late. A window manager can animate a change. */
const _limit = 5000;

/** Asks for something of the window, or answers null where the host has none. */
function AboutWindow(name: string, ask: (window: IHostWindow) => Promise<unknown>): IQuestion {
    return {
        Name: `Window: ${name}`,
        Limit: _limit,

        /** Asks. */
        async Ask({ Host: { Window: window } }) {
            return window === null ? null : ask(window);
        },
    };
}

/** Follows whether the window is maximized. */
function Follow(window: IHostWindow): { readonly Told: readonly boolean[]; readonly End: () => void } {
    const told: boolean[] = [];
    const end = window.WatchMaximized(isMaximized => {
        told.push(isMaximized);
    });
    return { Told: told, End: end };
}

/** Has the act change the window, and settles once the window told the state. */
async function Change(told: readonly boolean[], isMaximized: boolean, act: () => void): Promise<void> {
    const before = told.length;
    act();
    await Until(() => told.slice(before).includes(isMaximized));
}

/** The press of the left button that counts as the click of that number at one place. */
function Press(count: number): MouseEvent {
    return new MouseEvent("mousedown", { detail: count, buttons: 1, clientX: 300, clientY: 20, screenX: 300 });
}

/** The questions about the window that the user leaves as it is. */
function StillQuestions(): readonly IQuestion[] {
    return [
        AboutWindow("what the UI draws for it, and a title", window => {
            window.SetTitle("Palworld Randomizer");
            return Promise.resolve([window.Buttons, window.NeedsEdgeCursors]);
        }),
        AboutWindow("the state that a new watch tells, and when", async window => {
            const { Told: told, End: end } = Follow(window);
            const isDuringCall = told.length > 0;
            await Until(() => told.length > 0);
            end();
            return [isDuringCall, told[0]];
        }),
        AboutWindow("full screen at first", async window => {
            if (window.Buttons !== "System") {
                return null;
            }

            const told: boolean[] = [];
            const end = window.WatchFullScreen(isFullScreen => {
                told.push(isFullScreen);
            });
            await Until(() => told.length > 0);
            end();
            return told[0];
        }),
    ];
}

/** The questions about the window that the user maximizes. */
function ChangeQuestions(): readonly IQuestion[] {
    return [
        AboutWindow("maximized and brought back", async window => {
            const { Told: told, End: end } = Follow(window);
            await Until(() => told.length > 0);
            await Change(told, true, () => {
                window.ToggleMaximized();
            });
            await Change(told, false, () => {
                window.ToggleMaximized();
            });
            end();
            return told.filter((state, place) => state !== told[place - 1]);
        }),
        AboutWindow("an ended watch hears nothing more", async window => {
            const ended = Follow(window);
            const other = Follow(window);
            await Until(() => ended.Told.length > 0 && other.Told.length > 0);
            ended.End();
            const count = ended.Told.length;

            for (const isMaximized of [true, false]) {
                await Change(other.Told, isMaximized, () => {
                    window.ToggleMaximized();
                });
            }

            other.End();
            return ended.Told.length - count;
        }),
        AboutWindow("a double click on the move area", async window => {
            const { Told: told, End: end } = Follow(window);
            await Until(() => told.length > 0);
            await Change(told, true, () => {
                window.StartMove(Press(1));
                window.StartMove(Press(2));
            });
            document.dispatchEvent(new MouseEvent("mouseup"));
            await Change(told, false, () => {
                window.ToggleMaximized();
            });
            end();
            return told.filter((state, place) => state !== told[place - 1]);
        }),
    ];
}

/** The questions about the window. */
export function WindowQuestions(): readonly IQuestion[] {
    return [...StillQuestions(), ...ChangeQuestions()];
}