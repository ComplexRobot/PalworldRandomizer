import { chmodSync } from "node:fs";
import Path from "node:path";
import { Archive, Mappings } from "../driver/GameFolder.ts";
import type { ITestWorld } from "../driver/ITestWorld.ts";
import type { IVersionTest } from "../driver/IVersionTest.ts";
import { BoxOf } from "../driver/Setup.ts";
import type { Visit } from "../driver/Visit.ts";
import { Words } from "../driver/Words.ts";
import { AskForFiles } from "../page/AskForFiles.ts";
import { RefuseFile } from "../page/RefuseFile.ts";
import { DotNetScript } from "./DotNetScript.ts";
import { Chromium } from "./Engines.ts";
import { GameVersion, MissingFile, Ready, Status, Toasts } from "./Texts.ts";

/** The state of a box: its text, if it shows a warning, and whether Setup says that the browser forgets its file. */
type BoxState = readonly [string, boolean, boolean];

/** The files whose contents the browser refuses: at once, and once it gives the page the remembered file. */
const _refused = "Refused.pak";
const _refusedLater = "RefusedLater.pak";

/** The state of a box without a file. */
const _empty: BoxState = ["", true, false];

/** The state of a box with the file, which the browser remembers. */
function Kept(name: string): BoxState {
    return [name, false, false];
}

/** The state of a box with the file, which the browser forgets at the end of the visit. */
function Unkept(name: string): BoxState {
    return [name, false, true];
}

/** The names of the files that the database remembers. Runs in the page. */
async function RememberedFiles(): Promise<readonly string[]> {
    return new Promise((resolve, reject) => {
        const opening = indexedDB.open("Palworld-Randomizer");
        opening.onerror = reject;
        opening.onsuccess = () => {
            const names = opening.result.transaction("GameFiles").objectStore("GameFiles").getAllKeys();
            names.onsuccess = () => {
                resolve(names.result.map(String));
            };
            opening.result.close();
        };
    });
}

/** Whether each box is marked as the one under a drag. Runs in the page. */
function DragMarks(): readonly (string | null)[] {
    return [...document.querySelectorAll("[data-game-file]")].map(box => box.getAttribute("data-dragged-over"));
}

/** Marks the box under a drag alone, and drops nothing beside the boxes. */
async function CheckDrag(visit: Visit, paths: readonly string[]): Promise<void> {
    await visit.Drag(BoxOf(Archive), paths, "dragEnter", "dragOver");
    await visit.Shows("the marked box under a drag", DragMarks, ["true", "false"]);
    // The page gets no dragover from the first move onto another element.
    await visit.Drag("[role=tablist]", paths, "dragOver", "dragOver");
    await visit.Shows("no marked box beside a drag", DragMarks, ["false", "false"]);
    await visit.Drag("[role=tablist]", paths, "drop");
}

/** Chooses files on the first visit in each way, among them files that the browser refuses. */
async function CheckChoices({ Visit: visit, Setup: setup, Messages: messages, Files: files }: ITestWorld):
Promise<void> {
    const archive = files.PathOf(Archive);
    await visit.Start();
    await setup.ShowsBoxes("a first visit", _empty, _empty);

    // The toasts of a first visit leave the way to each button and to each text box free.
    for (const control of await visit.Page.locator("[data-game-file] :is(button.framed-button, textarea)").all()) {
        await control.click({ trial: true });
    }

    // The first dialog gives a test no file, and the ordinary one gives none here.
    for (const button of await setup.ButtonsOf(Archive).all()) {
        await button.click();
    }

    await setup.ShowsBoxes("dialogs without a file", _empty, _empty);
    await messages.Show("the toasts after dialogs without a file",
        [MissingFile(Archive), MissingFile(Mappings)]);
    await setup.Choose(Archive, archive);
    await setup.ShowsBoxes("a file chosen in the ordinary dialog", Unkept(Archive), _empty);
    await setup.Drop(Archive, archive);
    await setup.ShowsBoxes("a dropped file", Kept(Archive), _empty);

    for (const name of [_refused, _refusedLater]) {
        await setup.Drop(Archive, archive);
        await setup.ShowsBoxes(`a dropped file before ${name}`, Kept(Archive), _empty);
        await setup.Drop(Archive, files.Put("archive.pak", name));
        await setup.ShowsBoxes(`a dropped file that the browser refuses, ${name}`, Unkept(name), _empty);
    }
}

/** Comes back for each kind of file, and at last to an archive that nobody may read and to one that is gone. */
async function CheckLaterVisits({ Visit: visit, Setup: setup, Messages: messages, Log: log, Files: files }: ITestWorld):
Promise<void> {
    const archive = files.PathOf(Archive);
    await visit.Reload();
    await setup.ShowsBoxes("the next visit after a refused file", _empty, _empty);
    await CheckDrag(visit, [archive]);
    await setup.Drop(Archive, files.Folder);
    await setup.ShowsBoxes("a dropped folder", [Path.basename(files.Folder), true, true], _empty);
    await setup.Drop(Mappings, archive, files.PathOf(Mappings));
    await setup.ShowsBoxes("both files dropped on one box", Kept(Archive), Kept(Mappings));
    await visit.Shows("the files in the database", RememberedFiles, ["Archive", "Mappings"]);
    await visit.Reload();
    await visit.Shows("the New Tab page at a visit with both files", () =>
        document.querySelector(".page-buttons") !== null, true);
    await messages.Show("no toast at a visit with both files", []);
    chmodSync(archive, 0);
    await visit.Reload();
    await setup.ShowsBoxes("a file that nobody may read", [Archive, true, false], Kept(Mappings));
    await log.HasAtLeast("a file that nobody may read", `The app cannot read ${Archive}: `, 1);
    files.Remove(Archive);
    await visit.Reload();
    await setup.ShowsBoxes("a file that is gone", [Archive, true, false], Kept(Mappings));
    await visit.Page.setViewportSize({ width: 360, height: 640 });
    await setup.ButtonsOf(Archive).first().click();
    await visit.Shows("the toast about a window in which Chrome opens no dialog", title =>
        [...document.querySelectorAll(".toast-title")].some(shown => shown.textContent === title), true,
    Toasts.SmallWindow[0]);
}

/**
 * The tests of the choice of the game files and of what the next visit remembers. The browser of a test of the logic is
 * made up, so it neither drops and remembers real files nor refuses them, and it opens no dialog.
 */
export const FileTests: readonly IVersionTest[] = [{
    Name: "The browser remembers the chosen files where it can, and Setup tells where it cannot",
    Engines: Chromium,
    Faults: { Held: DotNetScript },
    Changes: [RefuseFile],

    /** Chooses files in each way, comes back for each, and takes the archive away. */
    async Run(world) {
        await CheckChoices(world);
        await CheckLaterVisits(world);
    },
}, {
    Name: "One click allows the app to read both remembered files on a later visit and loads the game",
    Engines: Chromium,
    Changes: [AskForFiles],

    /** Chooses both files, comes back to a browser that asks for them, and allows both. */
    async Run({ Visit: visit, Setup: setup, Messages: messages, Files: files }) {
        await visit.Start();
        await setup.GiveBoth(files);
        await setup.ShowsBoxes("both files chosen", Kept(Archive), Kept(Mappings));
        await visit.Shows("the files in the database", RememberedFiles, ["Archive", "Mappings"]);
        await visit.Page.evaluate(() => {
            localStorage.setItem("test-asks", "");
        });
        await visit.Reload();
        await messages.Show("the question of the app on the later visit", [Toasts.Asking]);
        await setup.Open();
        await setup.Says("Setup before the permission", Status.Asking);
        await visit.Page.locator(".toast").getByRole("button", { name: Words("AskPermissionButtonName") }).click();
        await setup.Says("Setup after the permission", Ready(GameVersion));
        await visit.Shows("the files for which the browser asked", () => [...window.AskedFiles].sort(),
            [Mappings, Archive]);
        await messages.Show("the toasts after the permission", [Toasts.PassedAgain]);
    },
}, {
    Name: "The browser of an iPad, which hides files of unknown kinds, shows every file in the dialog",
    Engines: ["webkit"],
    Faults: { Held: DotNetScript },
    IsIPad: true,

    /** Opens the dialog. */
    async Run({ Visit: visit, Setup: setup, Messages: messages }) {
        await visit.Page.addInitScript(() => {
            Object.defineProperty(Navigator.prototype, "maxTouchPoints", { value: 5 });
        });
        await visit.Start();
        await messages.Show("the toasts of a first visit", [MissingFile(Archive), MissingFile(Mappings)]);
        const dialog = await visit.OpenDialog(setup.ButtonsOf(Archive));
        visit.Holds("the kind of files in the dialog", await dialog.element().getAttribute("accept"), "");
    },
}];