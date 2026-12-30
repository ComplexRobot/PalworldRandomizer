import { spawnSync } from "node:child_process";
import type { InputStep } from "../driver/InputStep.ts";
import { InWords } from "../driver/InWords.ts";
import type { ISystem } from "../driver/ISystem.ts";
import type { IWindowState } from "../driver/IWindowState.ts";
import { LookFor, Within } from "../driver/Waits.ts";
import type { ISafariDialog } from "./ISafariDialog.ts";
import type { PageLink } from "./PageLink.ts";
import { SafariHelper } from "./SafariHelper.ts";

/** The most milliseconds until Safari shows its first page on a new Mac. */
const _openLimit = 120_000;

/** The place of the window: its left, top, width and height. */
const _windowPlace = [10, 40, 1010, 700] as const;

/** The settings of WebKit that correct typed text. With one of them on, a letter waits for the check of the system. */
const _textChecks: readonly string[] = ["WebAutomaticSpellingCorrectionEnabled", "WebAutomaticTextReplacementEnabled",
    "WebAutomaticQuoteSubstitutionEnabled", "WebAutomaticDashSubstitutionEnabled"];

/** How many of the last inputs and dialogs the text of a failure shows. */
const _historyLength = 25;

/** The state of the window of Safari before the first page tells its place. */
const _firstState = { Left: 0, Top: 0, Width: 0, Height: 0, Title: "", IsVisible: true, IsActive: true,
    IsMaximized: false, IsMinimized: false, IsMouseHeld: false, IsDragged: null, IsPageInPlace: true, PopUpCount: 0,
    Dialogs: [] } as const;

/** The number of the process of Safari, or null when it does not run. */
function FindSafari(): number | null {
    const [id = ""] = spawnSync("pgrep", ["-x", "Safari"], { encoding: "utf8" }).stdout.split("\n");
    return id === "" ? null : Number(id);
}

/** Fails a step that nothing in Safari can do. */
function NoSuchStep(reason: string): Promise<never> {
    return Promise.reject(new Error(reason));
}

/** The real Safari with the app in its one tab. */
export class SafariBrowser implements ISystem {
    /** ISystem. */
    public readonly Modifier = "Command";

    /** ISystem. */
    public readonly MoveError = 0;

    /** The link to the page. */
    private readonly _link: PageLink;

    /** The number of the process of Safari. */
    private readonly _process: number;

    /** The program that sends the input. */
    private readonly _helper: SafariHelper;

    /** The last inputs and dialogs. */
    private readonly _history: string[] = [];

    /** What to call after each change of the dialog. */
    private readonly _listeners = new Set<() => void>();

    /** What the watched dialog shows. */
    private _dialog: ISafariDialog | null = null;

    /** The place of the page. */
    private _state: IWindowState = _firstState;

    /** Drives the Safari that runs. */
    private constructor(link: PageLink, program: string) {
        const safari = FindSafari();

        if (safari === null) {
            throw new Error("Safari does not run.");
        }

        this._link = link;
        this._process = safari;
        this._helper = new SafariHelper(program, safari, dialog => {
            this._dialog = dialog;
            this.Note(JSON.stringify(dialog));
            this.Tell();
        });
    }

    /** Opens Safari with the page of the address, and returns once the page is linked. */
    public static async Open(link: PageLink, program: string, address: string): Promise<SafariBrowser> {
        const { promise: linked, resolve } = Promise.withResolvers<null>();
        const stop = link.Follow(() => {
            resolve(null);
        });
        const settings = _textChecks.flatMap(name => [`-${name}`, "NO"]);
        spawnSync("open", ["-F", "-a", "Safari", address, "--args", ...settings]);

        try {
            await Within(_openLimit, "the first page in Safari", linked);
        } finally {
            stop();
        }

        const browser = new SafariBrowser(link, program);
        // The Safari before can have ended without the program that pressed the button.
        await browser._helper.Input([{ Up: 1 }]);
        await browser._helper.Place(_windowPlace);
        return browser;
    }

    /** ISystem. */
    public get State(): IWindowState {
        return this._state;
    }

    /** What the watched dialog shows, or null when none is open. */
    public get Dialog(): ISafariDialog | null {
        return this._dialog;
    }

    /** The last inputs and dialogs, then the faults of the pages. */
    public get History(): string {
        return [...this._history.slice(-_historyLength), ...this._link.Faults.map(fault => fault.Text)].join("\n");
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

    /** ISystem. The probe runs among the scripts of the app. */
    public EvaluateInApp(script: string): Promise<string> {
        return this.Evaluate(script);
    }

    /** ISystem. */
    public Select(): Promise<void> {
        return NoSuchStep("The dialog of Safari takes a file only from the keys.");
    }

    /** ISystem. */
    public ChooseType(): Promise<void> {
        return NoSuchStep("The dialog of Safari has no choice of types.");
    }

    /** ISystem. */
    public ClickMessageButton(): Promise<void> {
        return NoSuchStep("The browser version shows no message outside of its page.");
    }

    /** ISystem. */
    public Minimize(): Promise<void> {
        return NoSuchStep("No check minimizes Safari.");
    }

    /** ISystem. */
    public Restore(): Promise<void> {
        return NoSuchStep("No check minimizes Safari.");
    }

    /** ISystem. */
    public Follow(listener: () => void): () => void {
        this._listeners.add(listener);
        return () => {
            this._listeners.delete(listener);
        };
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
    public PlacePage(left: number, top: number, width: number, height: number): void {
        this._state = { ..._firstState, Left: left, Top: top, Width: width, Height: height };
    }

    /** Releases the mouse, ends Safari and the helper, and returns once Safari is gone. */
    public async Quit(): Promise<void> {
        await this._helper.Input([{ Up: 1 }]).catch((error: unknown) => {
            console.log(`The mouse stays pressed until the next start of Safari. ${InWords(error)}`);
        });
        this.Close();
        process.kill(this._process, "SIGKILL");
        this._link.Leave();
        await LookFor("the end of Safari", () => FindSafari() === null);
    }

    /** Ends the helper. Safari stays open. */
    public Close(): void {
        this._helper.Close();
    }

    /** Adds the entry to the history. */
    private Note(entry: string): void {
        this._history.push(`${String(Math.round(performance.now()))} ${entry}`);
    }

    /** Calls the listeners. */
    private Tell(): void {
        this._listeners.forEach(listener => {
            listener();
        });
    }
}