import Assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import { IconDatabaseName } from "../../../../PalworldRandomizer.DomRenderer/Browser/IconDatabaseName.ts";
import { DiskName } from "../../../../PalworldRandomizer.DomRenderer/UI/GameFiles/GameFileNames.ts";
import { BoxOf, DropAddress, DropFrom } from "../checks/Drops.ts";
import { GameVersion, LoadedStatus, MoveToFile, TestAgain, WaitForFiles, WaitForStatus } from "../checks/PageSteps.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { ChordSteps } from "../driver/TypedText.ts";
import type { ISafariCheck } from "./ISafariCheck.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The milliseconds after which a key of the box for a path counts as lost. A new dialog can take it late. */
const _boxLimit = 3000;

/** An archive whose name stands before those of both files of the game in the dialog. */
const _firstArchive = "Another.pak";

/** The milliseconds after which the key that closes the dialog counts as lost. */
const _closeLimit = 600;

/**
 * The checks of the files of the game in Safari: the drop, the dialog and .NET. Safari itself carries the files into
 * the page, opens the dialog with the types that the page names, and runs .NET in its WebAssembly, which no test of the
 * logic and no other browser shows.
 */
export const SafariFileChecks: readonly ISafariCheck[] = [
    {
        Name: "Dropped files load, a dropped address and a later change of the archive do not, and the icons are kept",

        /** Drops both files, and between them the address of another page. Then replaces the archive. */
        async Run(stage) {
            const { App: app, Source: source } = stage;
            await stage.Open();
            await DropFrom(source, app, stage.GameFile("Mappings"), BoxOf("Mappings"), "Mappings");
            await WaitForFiles(app, "", DiskName("Mappings"));
            await DropAddress(source, app, true, async () => {
                await DropFrom(source, app, stage.GameFile("Archive"), BoxOf("Archive"), "Archive");
                await WaitForFiles(app, DiskName("Archive"), DiskName("Mappings"));
            });
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            const iconCount = await app.System.Evaluate(`return await new Promise((resolve, reject) => {
                const opening = indexedDB.open("${IconDatabaseName}");
                opening.onerror = reject;
                opening.onsuccess = () => {
                    const count = opening.result.transaction("Images").objectStore("Images").count();
                    count.onsuccess = () => { resolve(String(count.result)); };
                };
            });`);
            Assert.ok(Number(iconCount) > 0, "the browser keeps no icon of the archive");
            // Each browser has an error of its own for a file that changed after the choice.
            stage.ReplaceArchive();
            await TestAgain(app);
            await app.Until("the warning about the changed archive", (text: string) =>
                document.querySelector("[data-game-file=Archive] .warning-button")?.getAttribute("aria-label") === text,
            `${DiskName("Archive")} has changed since you chose it. Choose the file again now.`);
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
            await app.Window("the archive in the dialog", () => browser.Dialog?.File === DiskName("Archive")
                && browser.Dialog.IsReady);

            // macOS takes every file from the box for a path, so only the arrow keys show which files the dialog
            // refuses.
            for (const [key, file] of [["Up", _firstArchive], ["Down", DiskName("Archive")]] as const) {
                await MoveToFile(app, key, file, () => browser.Dialog?.File, stage.CountRepeat);
            }

            await stage.Repeat({ What: "no dialog", Limit: _closeLimit, Send: () => app.Keys("Enter"),
                HasWorked: () => browser.Dialog === null });
            await browser.WatchDialog(false);
            await WaitForFiles(app, DiskName("Archive"), "");
            await stage.Load(() => app.Shortcut("r"));
            Assert.deepEqual(await app.Page(() => probe.FileBoxes()), ["", ""], "the boxes after a reload");
        },
    },
];