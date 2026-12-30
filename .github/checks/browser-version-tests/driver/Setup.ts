import type { Locator } from "playwright-core";
import { DiskName, EndingOf, GameFileNames }
    from "../../../../PalworldRandomizer.DomRenderer/UI/GameFiles/GameFileNames.ts";
import type { GameFileName } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileName.js";
import { Archive, type GameFolder, Mappings } from "./GameFolder.ts";
import type { Visit } from "./Visit.ts";
import { Words } from "./Words.ts";

/** What Setup says below the box of a file that the browser forgets, by the name of the file in the app. */
const _forgotten: Readonly<Record<string, string>> = Object.fromEntries(
    GameFileNames.map(name => [name, Words("FileNotKeptText", DiskName(name))]));

/** The name in the app of the file with the name on the disk. */
function KeyOf(name: string): GameFileName {
    const key = GameFileNames.find(one => DiskName(one) === name);

    if (key === undefined) {
        throw new Error(`${name} is no name of a game file.`);
    }

    return key;
}

/** The selector of the box of the file with the name on the disk. */
export function BoxOf(name: string): string {
    return `[data-game-file=${KeyOf(name)}]`;
}

/** The part of the settings page in which the user chooses the game files. The files go by their names on the disk. */
export class Setup {
    /** The page. */
    private readonly _visit: Visit;

    /** Takes the page. */
    public constructor(visit: Visit) {
        this._visit = visit;
    }

    /** Opens the settings page from the New Tab page. */
    public async Open(): Promise<void> {
        await this._visit.Page.getByRole("button", { name: Words("SettingsPageName"), exact: true }).first().click();
    }

    /** Waits until Setup says the text about the files. */
    public async Says(step: string, text: string): Promise<void> {
        await this._visit.Shows(step, () => document.querySelector(".files-status [role=status]")?.textContent, text);
    }

    /**
     * Waits until the boxes of the archive and of the mapping file have these states: the text, whether the box shows
     * a warning, and whether Setup says that the browser does not remember the file.
     */
    public async ShowsBoxes(step: string, ...states: readonly (readonly [string, boolean, boolean])[]): Promise<void> {
        await this._visit.Shows(`the boxes after ${step}`, forgotten =>
            [...document.querySelectorAll<HTMLElement>("[data-game-file]")]
                .map((box): readonly [string, boolean, boolean] => {
                    const text = box.querySelector("textarea");
                    const note = box.nextElementSibling?.querySelector(".shown-note")?.textContent;
                    return [text?.value ?? "", text?.ariaInvalid === "true",
                        note !== undefined && note === forgotten[box.dataset.gameFile ?? ""]];
                }), states, _forgotten);
    }

    /** Waits until the app points to the button for a new tab as the next step, or until it does not. */
    public async PointsToNewTab(step: string, expected: boolean): Promise<void> {
        await this._visit.Shows(step, () => document.querySelector("[role=tablist] [data-next=true]") !== null,
            expected);
    }

    /** Opens a new tab with the last button of the strip, to which the app points. */
    public async OpenNewTab(): Promise<void> {
        await this._visit.Page.locator("[role=tablist] button").last().click();
    }

    /** Waits until Setup says the text below the box of the file. */
    public async ShowsNote(step: string, name: string, text: string): Promise<void> {
        await this._visit.Shows(step, box => document.querySelector(`${box} + .file-note .shown-note`)?.textContent,
            text, BoxOf(name));
    }

    /** The button in the box of the file that shows what is wrong with it. */
    public WarningOf(name: string): Locator {
        return this._visit.Page.locator(`${BoxOf(name)} .warning-button`);
    }

    /** The buttons in the box of the file. The last one opens the ordinary dialog in every browser. */
    public ButtonsOf(name: string): Locator {
        return this._visit.Page.locator(`${BoxOf(name)} .framed-button`);
    }

    /**
     * Chooses the file for the name in the ordinary dialog, which has to show the files of its kind alone. Then waits
     * for the note that the browser forgets the file. It comes a moment later and moves the buttons below it.
     */
    public async Choose(name: string, path: string): Promise<void> {
        const dialog = await this._visit.OpenDialog(this.ButtonsOf(name).last());
        this._visit.Holds(`the kind of files in the dialog for ${name}`, await dialog.element().getAttribute("accept"),
            EndingOf(KeyOf(name)));
        await dialog.setFiles(path);
        await this.ShowsNote(`the note below the box of ${name}`, name, Words("FileNotKeptText", name));
    }

    /** Drags the files over the box of the name and drops them there. */
    public async Drop(name: string, ...paths: readonly string[]): Promise<void> {
        await this._visit.Drag(BoxOf(name), paths, "dragEnter", "dragOver", "drop");
    }

    /** Gives the app the file of the name in the folder: drops it in Chromium, and chooses it elsewhere. */
    public async Give(files: GameFolder, name: string): Promise<void> {
        if (this._visit.CanDrop) {
            await this.Drop(name, files.PathOf(name));
        } else {
            await this.Choose(name, files.PathOf(name));
        }
    }

    /** Gives the app both files of the folder: drops them on one box in Chromium, and chooses each elsewhere. */
    public async GiveBoth(files: GameFolder): Promise<void> {
        if (this._visit.CanDrop) {
            await this.Drop(Archive, files.PathOf(Archive), files.PathOf(Mappings));
        } else {
            await this.Choose(Archive, files.PathOf(Archive));
            await this.Choose(Mappings, files.PathOf(Mappings));
        }
    }

    /** Has the app test the files again. */
    public async TestAgain(): Promise<void> {
        await this._visit.Page.getByRole("button", { name: Words("TestFilesButtonName") }).click();
    }
}