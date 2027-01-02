import { copyFileSync, mkdtempSync, rmSync } from "node:fs";
import { homedir } from "node:os";
import Path from "node:path";
import { ErrorLogKey } from "../../../../PalworldRandomizer.DomRenderer/Renderer/ErrorLogKey.ts";
import { DiskName } from "../../../../PalworldRandomizer.DomRenderer/UI/GameFiles/GameFileNames.ts";
import type { GameFileName } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileName.js";
import { ErrorEntries } from "../../host-questions/ErrorEntries.ts";
import { Within } from "../../host-questions/Within.ts";
import { App } from "../driver/App.ts";
import type { IDragSource } from "../driver/IDragSource.ts";
import type { IJsonReader } from "../driver/IJsonReader.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import type { IRepeatedInput } from "../driver/IRepeatedInput.ts";
import { Limits } from "../driver/Limits.ts";
import { MadeUpFiles } from "../driver/MadeUpFiles.ts";
import { RepeatInput } from "../driver/RepeatInput.ts";
import { WaitForChange } from "../driver/WaitForChange.ts";
import { PageGone } from "./PageLink.ts";
import type { SafariBrowser } from "./SafariBrowser.ts";
import type { SafariMachine } from "./SafariMachine.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** Ignores that a page went away, which a script that leaves the page can hear before its answer. */
function IgnoreEndOfPage(error: unknown): void {
    const reason = error instanceof Error && error.cause !== undefined ? error.cause : error;

    if (!(reason instanceof Error) || reason.message !== PageGone) {
        throw error;
    }
}

/** What a check in Safari gets: a page without any data from before, and the two files of the game. */
export class SafariStage {
    /** The machine. */
    private readonly _machine: SafariMachine;

    /** The folder with the made-up files of the game. */
    private readonly _madeUpFiles: string;

    /** What the app may write into its error log. */
    private readonly _loggedErrors: readonly string[];

    /** The folder of the check. The dialog takes no path in a folder that hides, so it lies in that of the user. */
    private readonly _folder = mkdtempSync(Path.join(homedir(), "safari-"));

    /** The app in the page, once somebody asked for it. */
    private _app: App<SafariBrowser> | null = null;

    /** What the error log of the page held at the last look. */
    private _errorLog = "";

    /** How often the check loaded the app. */
    private _loadCount = 0;

    /** Why the check sent input again that a dialog lost, once for each time. */
    private readonly _repeatedInputs: string[] = [];

    /** Opens the stage of one try of a check. */
    public constructor(machine: SafariMachine, madeUpFiles: string, loggedErrors: readonly string[] = []) {
        this._machine = machine;
        this._madeUpFiles = madeUpFiles;
        this._loggedErrors = loggedErrors;
        copyFileSync(Path.join(madeUpFiles, MadeUpFiles.Archive), this.GameFile("Archive"));
        copyFileSync(Path.join(madeUpFiles, MadeUpFiles.Mappings), this.GameFile("Mappings"));
    }

    /** Safari, with its dialog. */
    public get Browser(): SafariBrowser {
        return this._machine.Browser;
    }

    /** The app in the page. */
    public get App(): App<SafariBrowser> {
        this._app ??= new App(this.Browser);
        return this._app;
    }

    /** The window of another program. */
    public get Source(): IDragSource {
        return this._machine.Source;
    }

    /** How often the check loaded the app. */
    public get LoadCount(): number {
        return this._loadCount;
    }

    /** Why the check sent input again that a dialog lost, once for each time. */
    public get RepeatedInputs(): readonly string[] {
        return this._repeatedInputs;
    }

    /** The path of the file of the game. */
    public GameFile(name: GameFileName): string {
        return this.PathOf(DiskName(name));
    }

    /** Puts the archive of a later version in the place of the one before, as an update of the game does. */
    public ReplaceArchive(): void {
        copyFileSync(Path.join(this._madeUpFiles, MadeUpFiles.LaterArchive), this.GameFile("Archive"));
    }

    /** The path of the file of the name in the folder with the files of the game. */
    public PathOf(name: string): string {
        return Path.join(this._folder, name);
    }

    /** Opens the app under an address of its own, where a user is new, and gives the page the keys. */
    public async Open(): Promise<void> {
        await this.Load(() => this.GoTo(this._machine.Server.Serve()));
        await this.FindPage();
    }

    /** Does what loads the page again, and returns once the new page shows the app. */
    public async Load(act: () => Promise<unknown>): Promise<void> {
        this._loadCount++;
        await this.LoadPage(act);
        await this.WaitForApp();
    }

    /** Opens a page without the app. No error of the app can come after that. */
    public async Leave(): Promise<void> {
        await this.LoadPage(() => this.GoTo(this._machine.Server.ServeEmptyPage()));
        await this.Browser.Settle();
    }

    /** Sends the input to the dialog until it had its effect. */
    public async Repeat(input: IRepeatedInput): Promise<void> {
        await RepeatInput(this.App, input, this.CountRepeat);
    }

    /** Counts an input that the check sends again, and tells what was wrong with the last one. */
    public readonly CountRepeat = (problem: unknown): void => {
        this._repeatedInputs.push(String(problem).split("\n")[0] ?? "");
        console.log(`Repeats an input: ${String(problem)}`);
    };

    /** Removes the folder. */
    public Close(): void {
        rmSync(this._folder, { recursive: true });
    }

    /** Has the page go to the address. */
    private async GoTo(address: Promise<string>): Promise<void> {
        await this.App.Page((place: string) => {
            setTimeout(() => {
                location.href = place;
            });
        }, await address);
    }

    /** Looks at the error log of the page, does what loads another one, and returns once that is linked. */
    private async LoadPage(act: () => Promise<unknown>): Promise<void> {
        await this.RequireNoError();
        const { Link: link } = this._machine;
        const before = link.PageCount;
        await Within("the order to load a page", act(), Limits.Load).catch(IgnoreEndOfPage);
        await this.WaitForPage(() => link.PageCount > before);
    }

    /** Fails when the app wrote an error into its log since the last look that the check does not name. */
    private async RequireNoError(): Promise<void> {
        const log = await this.App.Page((key: string) => localStorage.getItem(key) ?? "", ErrorLogKey);
        const entries = ErrorEntries(log.slice(this._errorLog.length));
        this._errorLog = log;
        const others = entries.filter(entry => !this._loggedErrors.some(text => entry.includes(text)));

        if (others.length > 0) {
            throw new Error(`The app wrote into its error log: ${others.join("\n")}`);
        }
    }

    /** Waits until the link to the pages passes the test. */
    private async WaitForPage(test: () => boolean): Promise<void> {
        await WaitForChange(this._machine.Link, Limits.Load, test,
            () => `a new page: not within ${String(Limits.Load)} ms`);
    }

    /**
     * Waits until the page is isolated and shows Setup. The first page of an address loads itself once more, when its
     * service worker is there. Each new page lacks the files of the game, so the app opens Setup a moment after the
     * first tab, and would do so over what a check opened before that.
     */
    private async WaitForApp(): Promise<void> {
        let isThere = false;

        while (!isThere) {
            await this.WaitForPage(() => this._machine.Link.HasPage);
            isThere = await this.App.UntilFor(Limits.Load, "the isolated app with Setup", () => crossOriginIsolated
                && document.querySelector(".splash-close") !== null && probe.FileBoxes().length > 0)
                .catch((error: unknown) => {
                    IgnoreEndOfPage(error);
                    return false;
                });
        }
    }

    /** Learns from a move of the pointer where the page lies on the screen, which depends on the bars of Safari. */
    private async FindPage(): Promise<void> {
        const [middle, bottom, width, height] = await this.App.Page(() => {
            addEventListener("mousemove", event => {
                const place = [event.screenX - event.clientX, event.screenY - event.clientY];
                document.documentElement.dataset.place = JSON.stringify(place);
            }, { once: true });
            return [screenX + innerWidth / 2, screenY + outerHeight, innerWidth, innerHeight];
        });
        const point = [Math.round(middle), Math.round(bottom - height / 2)] as const;
        await this.App.Input({ Move: point }, { Move: [point[0] + 1, point[1]] });
        const place = await this.App.Until("the place of the page", () => document.documentElement.dataset.place);
        const reader: IJsonReader<readonly [number, number]> = JSON;
        this.Browser.NotePagePlace(...reader.parse(place), width, height);
    }
}