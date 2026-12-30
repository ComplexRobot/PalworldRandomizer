import Assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import { BoxOf, DropFrom, DropText } from "../checks/DroppedFile.ts";
import { GameVersion, LoadedStatus, MoveToFile, WaitForFiles, WaitForStatus } from "../checks/PageSteps.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { ChordSteps } from "../driver/TypedText.ts";
import { GameFileNames } from "../driver/UserData.ts";
import type { ISafariCheck } from "./ISafariCheck.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The milliseconds after which a key of the box for a path counts as lost. A new dialog can take it late. */
const _boxLimit = 3000;

/** An archive whose name stands before those of both files of the game in the dialog. */
const _firstArchive = "Another.pak";

/** The milliseconds after which the key that closes the dialog counts as lost. */
const _closeLimit = 600;

/** The text that a check drops. */
const _droppedAddress = "http://127.0.0.1:9/";

/**
 * The checks of the files of the game in Safari: the drop, the dialog and .NET. Safari itself carries the files into the
 * page, opens the dialog with the types that the page names, and runs .NET in its WebAssembly, which no test of the
 * logic and no other browser shows.
 */
export const SafariFileChecks: readonly ISafariCheck[] = [
    {
        Name: "Dropped files load, a dropped text changes nothing, and the browser keeps the icons of the archive",

        /**
         * Drops both files, and between them an address, which Safari opens in the place of the page unless the page
         * takes the drop.
         */
        async Run(stage) {
            const { App: app, Source: source } = stage;
            await stage.Open();
            await DropFrom(source, app, stage.GameFile("Mappings"), BoxOf("Mappings"), "Mappings");
            await WaitForFiles(app, "", GameFileNames.Mappings);
            await DropText(source, app, _droppedAddress);
            await DropFrom(source, app, stage.GameFile("Archive"), BoxOf("Archive"), "Archive");
            await WaitForFiles(app, GameFileNames.Archive, GameFileNames.Mappings);
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            const iconCount = await app.System.Evaluate(`return await new Promise((resolve, reject) => {
                const opening = indexedDB.open("Palworld-Randomizer-Icons");
                opening.onerror = reject;
                opening.onsuccess = () => {
                    const count = opening.result.transaction("Images").objectStore("Images").count();
                    count.onsuccess = () => { resolve(String(count.result)); };
                };
            });`);
            Assert.ok(Number(iconCount) > 0, "the browser keeps no icon of the archive");
        },
    },
    {
        Name: "The dialog for the archive offers no other file, and a reload forgets the chosen file",

        /** Moves from the archive in the dialog over the mapping file, which it must skip, to another one and back. */
        async Run(stage) {
            const { App: app, Browser: browser } = stage;
            writeFileSync(stage.PathOf(_firstArchive), "");
            await stage.Open();
            await browser.WatchDialog(true);
            await app.Click("[data-game-file=Archive] button");
            await app.Window("the dialog", () => browser.Dialog !== null);
            await stage.Repeat({ What: "the box for a path", Limit: _boxLimit,
                Send: () => app.Input(...ChordSteps(["Command", "Shift"], "g")),
                HasWorked: () => browser.Dialog?.HasPathBox === true });
            await app.Type(stage.GameFile("Archive"));
            await stage.Repeat({ What: "the closed box for a path", Limit: _boxLimit, Send: () => app.Keys("Enter"),
                HasWorked: () => browser.Dialog?.HasPathBox === false });
            await app.Window("the archive in the dialog", () => browser.Dialog?.File === GameFileNames.Archive
                && browser.Dialog.IsReady);
            // macOS takes every file from the box for a path, so only the arrow keys show which files the dialog
            // refuses.
            for (const [key, file] of [["Up", _firstArchive], ["Down", GameFileNames.Archive]] as const) {
                await MoveToFile(app, key, file, () => browser.Dialog?.File, stage.CountRepeat);
            }

            await stage.Repeat({ What: "no dialog", Limit: _closeLimit, Send: () => app.Keys("Enter"),
                HasWorked: () => browser.Dialog === null });
            await browser.WatchDialog(false);
            await WaitForFiles(app, GameFileNames.Archive, "");
            await stage.Load(() => app.Shortcut("r"));
            Assert.deepEqual(await app.Page(() => probe.FileBoxes()), ["", ""], "the boxes after a reload");
        },
    },
];