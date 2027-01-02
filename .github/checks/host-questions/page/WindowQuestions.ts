import { getCurrentWindow } from "@tauri-apps/api/window";
import type { IHostWindow } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IHostWindow.js";
import type { IQuestion } from "./IQuestion.ts";
import { Comes, Until } from "./Waiting.ts";

/** The milliseconds after which an answer of the window is late. A window manager can animate a change. */
const _limit = 5000;

/** The most milliseconds of a wait whose end the answer tells. */
const _mostWait = 4000;

/** The place of a press in the page, in pixels from its left and its top. */
const _pressLeft = 300;
const _pressTop = 20;

/** The place of a press from the left of the screen that is too far from the other one for a double click. */
const _farPressLeft = 400;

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
    await Until(isMaximized ? "the maximized window" : "the window at its old size", () =>
        told.slice(before).includes(isMaximized));
}

/** Settles once each of the watches told its first state. */
async function FirstStates(...watches: readonly (readonly boolean[])[]): Promise<void> {
    await Until("the first state of the window for each watch", () => watches.every(told => told.length > 0));
}

/** The press of the left button that counts as the click of that number, so far from the left of the screen. */
function Press(count: number, left = _pressLeft): MouseEvent {
    return new MouseEvent("mousedown",
        { detail: count, buttons: 1, clientX: _pressLeft, clientY: _pressTop, screenX: left });
}

/** Releases the left button. */
function Release(): void {
    document.dispatchEvent(new MouseEvent("mouseup"));
}

/**
 * Has the act maximize the window, releases the button that the act can have pressed, and brings the window back. Gives
 * each state that the window told after another one.
 */
async function StatesAround(window: IHostWindow, maximize: () => void): Promise<readonly boolean[]> {
    const { Told: told, End: end } = Follow(window);
    await FirstStates(told);
    await Change(told, true, maximize);
    Release();
    await Change(told, false, () => {
        window.ToggleMaximized();
    });
    end();
    return told.filter((state, place) => state !== told[place - 1]);
}

/** The questions about the window that the user leaves as it is. */
function StillQuestions(): readonly IQuestion[] {
    return [
        AboutWindow("what the UI draws for it", window =>
            Promise.resolve([window.Buttons, window.NeedsEdgeCursors])),
        AboutWindow("the state that a new watch tells, and when", async window => {
            const { Told: told, End: end } = Follow(window);
            const isDuringCall = told.length > 0;
            await FirstStates(told);
            end();
            return [isDuringCall, told[0]];
        }),
        AboutWindow("full screen at first, which the systems without one never tell", async window => {
            const told: boolean[] = [];
            const end = window.WatchFullScreen(isFullScreen => {
                told.push(isFullScreen);
            });
            const later = Follow(window);
            await Until("the first states of the window", () =>
                later.Told.length > 0 && (told.length > 0 || window.Buttons !== "System"));
            later.End();
            end();
            return told[0] ?? "nothing";
        }),
        AboutWindow("a list that is open when the user presses the move area", window => {
            const list = document.createElement("div");
            list.popover = "auto";
            document.body.append(list);
            list.showPopover();
            window.StartMove(Press(1));
            Release();
            const isOpen = list.matches(":popover-open");
            list.remove();
            return Promise.resolve(isOpen);
        }),
    ];
}

/** The title that a question gives the window. No window has it at the start. */
const _title = "A title of the questions";

/** The question about the title that the system shows, which macOS tells no program without a right of the user. */
export function TitleQuestion(): IQuestion {
    return {
        Name: "Window: the title that the system shows for it",
        Limit: _limit,
        Expected: _title,

        /** Gives the window the title and asks the system for it. */
        async Ask({ Host: { Window: window }, Link: link }) {
            let title: unknown = null;
            window?.SetTitle(_title);
            await Comes(async () => {
                title = await link?.Send({ Kind: "ReadTitle" });
                return title === _title;
            }, _mostWait);
            return title;
        },
    };
}

/** The question about the minimized window, after which no other one can follow, because no host brings it back. */
export function MinimizeQuestion(): IQuestion {
    return {
        Name: "Window: whether it is minimized",
        Limit: _limit,
        Expected: true,

        /** Minimizes the window. */
        Ask({ Host: { Window: window } }) {
            window?.Minimize();
            return Comes(() => getCurrentWindow().isMinimized(), _mostWait);
        },
    };
}

/** The questions about the window that the user maximizes. */
function ChangeQuestions(): readonly IQuestion[] {
    return [
        AboutWindow("maximized and brought back, after two presses too far apart for a double click", window =>
            StatesAround(window, () => {
                window.StartMove(Press(1));
                window.StartMove(Press(2, _farPressLeft));
                Release();
                window.ToggleMaximized();
            })),
        AboutWindow("an ended watch hears nothing more", async window => {
            const ended = Follow(window);
            const other = Follow(window);
            await FirstStates(ended.Told, other.Told);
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
        AboutWindow("a double click on the move area", window =>
            StatesAround(window, () => {
                window.StartMove(Press(1));
                window.StartMove(Press(2));
            })),
    ];
}

/** The questions about the window. */
export function WindowQuestions(): readonly IQuestion[] {
    return [...StillQuestions(), ...ChangeQuestions()];
}