import Assert from "node:assert/strict";
import type { App } from "../driver/App.ts";
import { ControlsOf } from "../driver/ControlsOf.ts";
import type { IDialog } from "../driver/IDialog.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import type { ISystem } from "../driver/ISystem.ts";
import { Limits } from "../driver/Limits.ts";
import { RepeatInput } from "../driver/RepeatInput.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** What Setup says once the data of a game is loaded, before the version of the game. */
export const LoadedStatus = "Both files passed the test, and the game data is loaded. The game has the version ";

/** The milliseconds after which an arrow key in a dialog counts as lost. */
const _arrowLimit = 1500;

/** The version of the game in the made-up archive. */
export const GameVersion = "1.2.3.4";

/** The version of the game in the later made-up archive. */
export const LaterVersion = "1.2.4.5";

/** The button of the first row that shows Setup. */
const _setupButton = ".strip-end button:last-child";

/** Shows Setup, which has the files and the form of dates. */
export async function OpenSetup(app: App): Promise<void> {
    if (await app.Page(() => probe.All("[data-game-file]").length) === 0) {
        await app.Click(_setupButton);
        await app.Until("Setup", () => probe.All("[data-game-file]").length > 0);
    }
}

/** Waits until Setup says the text of the game files. */
export async function WaitForStatus(app: App<ISystem>, text: string): Promise<void> {
    await app.UntilFor(Limits.Load, "what Setup says of the files",
        (wanted: string) => probe.FilesStatus().includes(wanted), text);
}

/** Waits until a toast holds the text, for at most as many milliseconds as the limit. */
export async function WaitForToast(app: App<ISystem>, text: string, limit: number = Limits.Load): Promise<void> {
    await app.UntilFor(limit, "the toast", (wanted: string) =>
        probe.Toasts().some(toast => toast.includes(wanted)), text);
}

/** Waits until the boxes of the two files hold the paths. */
export async function WaitForFiles(app: App<ISystem>, ...paths: readonly string[]): Promise<void> {
    await app.Until("the files in their boxes", (wanted: string) => JSON.stringify(probe.FileBoxes()) === wanted,
        JSON.stringify(paths));
}

/**
 * Presses the arrow key in the open dialog until it names another choice, which has to be the file. The dialog can lose
 * a key as long as it is new.
 */
export async function MoveToFile(app: App<ISystem>, key: string, file: string, chosen: () => string | null | undefined,
    onRepeat: (problem: unknown) => void): Promise<void> {
    const before = chosen();
    await RepeatInput(app, { What: `another choice than ${String(before)} after the key ${key}`, Limit: _arrowLimit,
        Send: () => app.Keys(key), HasWorked: () => ![before, null, undefined].includes(chosen()) }, onRepeat);
    Assert.equal(chosen(), file, `the choice after the key ${key}`);
}

/** Closes every toast, since one can cover what a check clicks. */
export async function CloseToasts(app: App<ISystem>): Promise<void> {
    await app.Page(() => {
        probe.All(".close-toast").forEach(button => {
            button.click();
        });
    });
    await app.Until("no toast", () => probe.Toasts().length === 0);
}

/** Opens a tab with the keys, and waits until its search box has them. */
export async function OpenTab(app: App): Promise<void> {
    const count = await app.Page(() => probe.All("[role=tab]").length);
    await app.Shortcut("t");
    await app.Until("a new tab with the keys", (before: number) => probe.All("[role=tab]").length === before + 1
        && probe.Pages().endsWith("tab*; *"), count);
}

/** Waits until the control with the keys holds exactly the text. */
export async function WaitForText(app: App, text: string): Promise<void> {
    await app.Until("the text in the control with the keys", (wanted: string) => {
        const box = document.activeElement;
        return box instanceof HTMLInputElement && box.value === wanted;
    }, text);
}

/** The name of the button that opens the dialog for the file. */
function DialogButton(file: string): string {
    return `Choose file ${file}`;
}

/** Opens the dialog of the system for the file of the name with a click. */
export async function OpenDialog(app: App, file: string): Promise<IDialog> {
    await app.Click("[data-game-file] button", DialogButton(file));
    const state = await app.Window(`the dialog for ${file} with the keys`, found =>
        found.Dialogs.length === 1 && found.Dialogs[0]?.HasKeys === true);
    const [dialog] = state.Dialogs;

    if (dialog === undefined) {
        throw new Error("The dialog closed again.");
    }

    return dialog;
}

/** Waits until no dialog is open and the window of the app has the keys again. */
export async function WaitForNoDialog(app: App): Promise<void> {
    await app.Window("the window with the keys and without a dialog", state =>
        state.Dialogs.length === 0 && state.IsActive);
}

/** Chooses the file in the open dialog, as the user who types its path and presses Enter. */
export async function ChooseFile(app: App, path: string): Promise<void> {
    await ControlsOf(app.System).Select(path);
    await app.Window(`the dialog with ${path}`, state => state.Dialogs[0]?.File === path);
    await app.Keys("Enter");
    await WaitForNoDialog(app);
}

/** Clicks the element of the selector with the name, or without one the first, without input of the system. */
export async function PressInPage(app: App<ISystem>, selector: string, name: string | null = null): Promise<void> {
    await app.UntilFor(Limits.Load, "an element to press", (wanted: string, called: string | null) => {
        const found = called === null ? probe.All(wanted)[0] : probe.Named(wanted, called);
        found?.click();
        return found !== undefined;
    }, selector, name);
}

/** Presses the button that tests the files again. */
export async function TestAgain(app: App<ISystem>): Promise<void> {
    await CloseToasts(app);
    await PressInPage(app, ".files-status button", "Test again");
}

/** The width and the height of the screen that the panels of the system leave free, in pixels. */
export function FreeScreen(app: App): Promise<readonly [number, number]> {
    return app.Page(() => [screen.availWidth * devicePixelRatio, screen.availHeight * devicePixelRatio] as const);
}

/** Shows Setup with a script, for an app that gets no input. */
export function PressSetupButton(app: App): Promise<void> {
    return PressInPage(app, _setupButton);
}