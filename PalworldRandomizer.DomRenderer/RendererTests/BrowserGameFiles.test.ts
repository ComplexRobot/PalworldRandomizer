import Assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import { BrowserGameFiles } from "../Browser/BrowserGameFiles.ts";
import type { FilePicker } from "../Browser/FilePicker.js";
import { ShowRefusals } from "../Browser/RefusalToast.ts";
import { GameFileNames } from "../UI/GameFiles/GameFileNames.ts";
import type { Texts } from "../UI/Texts/Texts.ts";
import { ToastCommands } from "../UI/Toasts/ToastCommands.ts";
import { NewWindow } from "./NewWindow.ts";

/** The texts of the dialogs and of the toast, each the same as its name. */
const _texts: Texts = Object.fromEntries(["ArchiveTypeName", "MappingsTypeName", "SmallWindowTitle", "SmallWindowText"]
    .map(name => [name, name]));

/** The width and the height of a window, in CSS pixels, over which every browser opens a dialog. */
const _largeWindow: readonly [number, number] = [400, 300];

/** Two windows over which Chromium 157 to 159 open no dialog, one too narrow and one too low. */
const _smallWindows: readonly (readonly [number, number])[] = [[399, 800], [1280, 299]];

/** The window of a phone, which is too narrow for a dialog of Chromium 157 to 159 on a computer. */
const _phoneWindow: readonly [number, number] = [360, 700];

/** The game files of a page in a window of the size, whose first dialog answers by pick and which remembers no file. */
function NewGameFiles(pick: FilePicker, [width, height] = _largeWindow, texts = () => _texts) {
    const shown: Pick<Window, "outerHeight" | "outerWidth" | "showOpenFilePicker"> =
        { outerHeight: height, outerWidth: width, showOpenFilePicker: pick };
    const page = Object.assign(NewWindow(), shown);
    const files = new BrowserGameFiles(page, {
        /** Knows no file. */
        Read: () => Promise.resolve(null),

        /** Keeps nothing. */
        Save: () => Promise.resolve(),
    }, texts);
    return { Page: page, Files: files };
}

/** Fails with the error of the name, as a dialog that gives no file. */
function FailWith(name: string): () => Promise<never> {
    return () => Promise.reject(new DOMException("planted", name));
}

/** The toasts of an app that shows from now on when the browser refuses a dialog of the files. */
function ShownRefusals(files: Parameters<typeof ShowRefusals>[0]): ToastCommands {
    const toasts = new ToastCommands();
    ShowRefusals(files, toasts);
    return toasts;
}

/** Closes the ordinary dialog that the page has opened, as the user or the browser does. */
async function CloseOrdinary(page: ReturnType<typeof NewGameFiles>["Page"]): Promise<void> {
    await NextTurn();
    const input = page.document.querySelector("input");
    Assert.equal(input?.accept, ".pak");
    input.dispatchEvent(new page.Event("cancel"));
}

await test("the dialog whose files the browser can remember names each type in the present language", async () => {
    const asked: Parameters<FilePicker>[0][] = [];
    let language = "English";

    /** The names of the types in the present language. */
    function PresentTexts(): Texts {
        return { ArchiveTypeName: `${language} archives`, MappingsTypeName: `${language} mapping files` };
    }

    const { Files: files } = NewGameFiles(options => {
        asked.push(options);
        return Promise.resolve([]);
    }, _largeWindow, PresentTexts);

    for (const name of GameFileNames) {
        Assert.equal(await files.Choose(name), null);
        language = "German";
    }

    Assert.deepEqual(asked.map(({ types }) => types.map(({ description }) => description)),
        [["English archives"], ["German mapping files"]]);
});

await test("a toast tells that the window is too small for each of the two dialogs", async () => {
    await Promise.all(_smallWindows.map(async size => {
        const { Page: page, Files: files } = NewGameFiles(FailWith("AbortError"), size);
        const toasts = ShownRefusals(files);
        Assert.equal(await files.Choose("Archive"), null);
        const [first, ...others] = toasts.State.getState().Toasts;
        Assert.deepEqual([first?.Title(_texts), first?.Text(_texts)], ["SmallWindowTitle", "SmallWindowText"]);
        Assert.deepEqual(others, []);
        const choice = files.ChooseUnkept?.("Archive");
        await CloseOrdinary(page);
        Assert.equal(await choice, null);
        Assert.deepEqual(toasts.State.getState().Toasts.map(({ Id: id }) => id === first?.Id), [false]);
    }));
});

await test("a dialog that the user closes brings no toast and ends the one before", async () => {
    await Promise.all([false, true].map(async isPhone => {
        const { Page: page, Files: files } = NewGameFiles(FailWith("AbortError"), _phoneWindow);
        const toasts = ShownRefusals(files);
        await files.Choose("Archive");
        Assert.equal(toasts.State.getState().Toasts.length, 1);
        const choice = files.Choose("Archive");
        (isPhone ? page.document : page).dispatchEvent(new page.Event(isPhone ? "visibilitychange" : "blur"));
        await choice;
        Assert.deepEqual(toasts.State.getState().Toasts, []);
    }));
});

await test("a dialog without a file in a window that is large enough brings no toast", async () => {
    const { Files: files } = NewGameFiles(FailWith("AbortError"));
    const toasts = ShownRefusals(files);
    Assert.equal(await files.Choose("Archive"), null);
    Assert.deepEqual(toasts.State.getState().Toasts, []);
});

await test("a dialog leaves no listener on the page while nothing watches the refusals", async context => {
    const { Page: page, Files: files } = NewGameFiles(FailWith("AbortError"));
    const added = context.mock.method(page, "addEventListener");
    const removed = context.mock.method(page, "removeEventListener");
    await files.Choose("Archive");
    Assert.equal(added.mock.callCount(), 1);
    Assert.deepEqual(removed.mock.calls[0]?.arguments, added.mock.calls[0]?.arguments);
});

await test("the ordinary dialog opens when the browser does not let the page open the first one", async () => {
    const { Page: page, Files: files } = NewGameFiles(FailWith("NotAllowedError"));
    const choice = files.Choose("Archive");
    await CloseOrdinary(page);
    Assert.equal(await choice, null);
});

await test("a click while the first dialog is open opens no other one, and the next click after it does", async () => {
    const answer = Promise.withResolvers<readonly FileSystemFileHandle[]>();
    let requests = 0;
    const { Page: page, Files: files } = NewGameFiles(() => {
        requests += 1;
        return answer.promise;
    });
    const choice = files.Choose("Archive");
    Assert.equal(await files.Choose("Mappings"), null);
    Assert.deepEqual([requests, page.document.querySelector("input")], [1, null]);
    answer.resolve([]);
    Assert.equal(await choice, null);
    await files.Choose("Mappings");
    Assert.equal(requests, 2);
});