import { EndProcess } from "../driver/EndProcess.ts";
import type { InputStep } from "../driver/InputStep.ts";
import { InWords } from "../driver/InWords.ts";
import type { IPagePlace } from "../driver/IPagePlace.ts";
import type { ISystem } from "../driver/ISystem.ts";
import { Limits } from "../driver/Limits.ts";
import { Listeners } from "../driver/Listeners.ts";
import { RunTool } from "../driver/RunTool.ts";
import { WaitForChange } from "../driver/WaitForChange.ts";
import { LookFor } from "../driver/Waits.ts";
import type { ISafariDialog } from "./ISafariDialog.ts";
import type { PageLink } from "./PageLink.ts";
import { SafariHelper } from "./SafariHelper.ts";

/** The place of the window: its left, top, width and height. */
const _windowPlace = [10, 40, 1010, 700] as const;

/** The settings of WebKit that correct typed text. With one of them on, a letter waits for the check of the system. */
const _textChecks: readonly string[] = ["WebAutomaticSpellingCorrectionEnabled", "WebAutomaticTextReplacementEnabled",
    "WebAutomaticQuoteSubstitutionEnabled", "WebAutomaticDashSubstitutionEnabled"];

/** How many of the last inputs and dialogs the text of a failure shows. */
const _historyLength = 25;

/** The number of the process of Safari, or null when it does not run. */
function FindSafari(): number | null {
    const [id = ""] = RunTool("pgrep", ["-x", "Safari"]).Output.split("\n");
    return id === "" ? null : Number(id);
}

/** Ends Safari if it runs, and returns once it is gone. */
async function EndSafari(): Promise<void> {
    const safari = FindSafari();

    if (safari !== null) {
        EndProcess(safari);
        await LookFor("the end of Safari", () => FindSafari() === null);
    }
}

/** Starts Safari with the page of the address, and gives the number of its process once the page is linked. */
async function StartSafari(link: PageLink, address: string): Promise<number> {
    // A start that failed can leave a Safari without the page behind.
    await EndSafari();
    const before = link.PageCount;
    const settings = _textChecks.flatMap(name => [`-${name}`, "NO"]);
    const { Code: code, Errors: errors } = RunTool("open", ["-F", "-a", "Safari", address, "--args", ...settings]);

    if (code !== 0) {
        throw new Error(`open did not start Safari: ${errors}`);
    }

    await WaitForChange(link, Limits.Load, () => link.PageCount > before,
        () => `the first page in Safari: not within ${String(Limits.Load)} ms`);
    const safari = FindSafari();

    if (safari === null) {
        throw new Error("Safari ended right after its start.");
    }

    return safari;
}

/** The real Safari with the app in its one tab. */
export class SafariBrowser implements ISystem {
    /** ISystem. */
    public readonly Modifier = "Command";

    /** ISystem. */
    public readonly HearsDragsLate = true;

    /** The link to the page. */
    private readonly _link: PageLink;

    /** The program that sends the input. */
    private readonly _helper: SafariHelper;

    /** The last inputs and dialogs. */
    private readonly _history: string[] = [];

    /** What to call after each change of the dialog and of the place of the page. */
    private readonly _listeners = new Listeners();

    /** What the watched dialog shows. */
    private _dialog: ISafariDialog | null = null;

    /** The place of the page, once NotePagePlace got it. */
    private _state: IPagePlace = { Left: 0, Top: 0, Width: 0, Height: 0 };

    /** Drives the Safari of the process with the program. */
    private constructor(link: PageLink, program: string, safari: number) {
        this._link = link;
        this._helper = new SafariHelper(program, safari, dialog => {
            this._dialog = dialog;
            this.Note(JSON.stringify(dialog));
            this._listeners.Tell();
        });
    }

    /** Opens Safari with the page of the address, and returns once the page is linked. */
    public static async Open(link: PageLink, program: string, address: string): Promise<SafariBrowser> {
        const browser = new SafariBrowser(link, program, await StartSafari(link, address));

        try {
            // The Safari before can have ended without the program that pressed the button.
            await browser._helper.Input([{ Up: 1 }]);
            await browser._helper.Place(_windowPlace);
        } catch (error: unknown) {
            browser.Close();
            throw error;
        }

        return browser;
    }

    /** ISystem. */
    public get State(): IPagePlace {
        return this._state;
    }

    /** ISystem. */
    public get StateText(): string {
        return `${JSON.stringify(this._state)} with the dialog ${JSON.stringify(this._dialog)}`;
    }

    /** What the watched dialog shows, or null when none is open. */
    public get Dialog(): ISafariDialog | null {
        return this._dialog;
    }

    /** The last inputs and dialogs. */
    public get History(): string {
        return this._history.slice(-_historyLength).join("\n");
    }

    /** ISystem. */
    public Evaluate(script: string): Promise<string> {
        return this._link.Evaluate(script);
    }

    /** ISystem. */
    public async Input(steps: readonly InputStep[]): Promise<void> {
        this.Note(`input ${JSON.stringify(steps)}`);
        await this._helper.Input(steps);
    }

    /** ISystem. */
    public Follow(listener: () => void): () => void {
        return this._listeners.Follow(listener);
    }

    /** ISystem. */
    public async Settle(): Promise<void> {
        await this.Evaluate("return '';");
    }

    /** Watches the dialog from now on, or no longer. */
    public WatchDialog(isWatched: boolean): Promise<void> {
        return this._helper.WatchDialog(isWatched);
    }

    /** Takes the place of the page on the screen. */
    public NotePagePlace(left: number, top: number, width: number, height: number): void {
        this._state = { Left: left, Top: top, Width: width, Height: height };
        this._listeners.Tell();
    }

    /** Releases the mouse, ends Safari and the helper, and returns once Safari is gone. */
    public async Quit(): Promise<void> {
        await this._helper.Input([{ Up: 1 }]).catch((error: unknown) => {
            console.log(`The mouse stays pressed until the next start of Safari. ${InWords(error)}`);
        });
        this.Close();
        this._link.Leave();
        await EndSafari();
    }

    /** Ends the helper. Safari stays open. */
    public Close(): void {
        this._helper.Close();
    }

    /** Adds the entry to the history. */
    private Note(entry: string): void {
        this._history.push(`${String(Math.round(performance.now()))} ${entry}`);
    }
}