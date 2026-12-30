import { StorageKey } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/PageStorage.ts";
import { IsObject } from "../../made-up-host/IsObject.ts";
import { MadeUpHost } from "../../made-up-host/MadeUpHost.ts";
import type { MadeUpItem } from "../../made-up-host/MadeUpItem.ts";
import { IsDesktop, type MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";
import type { Clock } from "./Clock.ts";
import type { IWorld } from "./IWorld.ts";
import type { ListenerNotes } from "./ListenerNotes.ts";
import { Named, Row, Shown } from "./Looks.ts";
import { GameOf, MadeUpIcons } from "./MadeUpGame.ts";
import { NamelessControls, PageDetails } from "./PageFaults.ts";
import { RandomizerFile, SetupFile } from "./SavedFiles.ts";
import type { Shown as Look } from "./Shown.ts";
import { Words } from "./Texts.ts";
import { User } from "./User.ts";
import { Rest, See } from "./Waiting.ts";

/** What the look shows once the step is done. */
type Sight = readonly [look: () => Look, wanted: Look];

/** The usual world of a test: a wide window of a browser on Windows, in English, at the second visit. */
const _usual: IWorld = {
    Size: [1280, 800], TextSize: 16, HasContrast: false, Host: "Chromium", System: "Windows", Language: "en", Files: {},
    Game: "Small", AsksPermission: false, Prepare: () => undefined,
};

/** The path of each game file. */
export const GamePaths = { Archive: "Pal-Windows.pak", Mappings: "Mappings.usmap" } as const;

/** The version of the made-up game. */
export const GameVersion = "1.0.0";

/** The milliseconds that a test waits in all for details that do not come right, so that it can name each of them. */
const _detailLimit = 2_000;

/** The milliseconds that each detail gets in any case. The step before it waited already. */
const _leastPatience = 100;

/** The text size of a browser that the user did not change, in pixels. */
export const UsualTextSize = 16;

/** The media query for a contrast theme. */
const _contrast = "(forced-colors: active)";

/** The systems in the name that a browser gives. */
const _systems = {
    Windows: "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", Mac: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
    Linux: "Mozilla/5.0 (X11; Linux x86_64)",
} as const;

/** Gives the page the text size. */
function SetRootSize(size: number): void {
    document.documentElement.style.fontSize = size === UsualTextSize ? "" : `${String(size)}px`;
}

/** The game files on the system, whose archive holds the lists. */
function GameFiles(size: IWorld["Game"], system: MadeUpSystem): Readonly<Record<string, MadeUpItem>> {
    return {
        [GamePaths.Archive]: {
            Kind: "Archive", GameVersion, Game: GameOf(size ?? "Small", system), Icons: MadeUpIcons(system),
        },
        [GamePaths.Mappings]: { Kind: "Mappings", IsOld: false },
    };
}

/** The saved files that the app finds, by their names. */
function SavedFiles(world: IWorld): Readonly<Record<string, string>> {
    const { Language: language, Files: files, Game: game, Host: host } = world;
    const paths = game !== null && IsDesktop(host) ? GamePaths : {};
    const version = game === null ? {} : { GameVersion };
    return { [SetupFile]: JSON.stringify({ Language: language, ...version, ...paths }), ...files };
}

/** The host that the app finds in the world. */
function HostOf(world: IWorld): MadeUpHost {
    const { Host: system, Game: game, AsksPermission: asksPermission } = world;
    return new MadeUpHost({
        System: system, Disk: GameFiles(game, system), KeptFiles: game === null ? {} : GamePaths,
        IsPermitted: !asksPermission, SettingsFiles: SavedFiles(world),
    });
}

/** The app in the page with its user, its host and its clock. */
export class TestApp extends User {
    /** The clock that the app sees. */
    readonly Clock: Clock;

    /** The host of the present test. */
    private _host = HostOf(_usual);

    /** Whether that is the host of the desktop app. */
    private _isDesktop = false;

    /** The listeners that the app adds outside of its own elements. */
    private readonly _listeners: ListenerNotes;

    /** The name that the browser gives. */
    private readonly _browserName = navigator.userAgent;

    /** The hosts of the starts of the app in the present test. */
    private _hosts: MadeUpHost[] = [];

    /** The error logs of the starts of the app in the present test. */
    private _logs: (readonly string[])[] = [];

    /** Whether the present test looks at its details. */
    private _hasDetails = false;

    /** The details of the present test that differ, with what they show. */
    private readonly _wrongDetails = new Set<string>();

    /** The milliseconds that the present test can still wait for details that do not come right. */
    private _patience = _detailLimit;

    /** How often the page started the app. */
    private _starts = 0;

    /** The step that runs. */
    private _step = "";

    /** What puts back what the present test changed in the page itself. */
    private readonly _undoes: (() => void)[] = [];

    /** Creates the app of the page. */
    constructor(clock: Clock, listeners: ListenerNotes) {
        super();
        this.Clock = clock;
        this._listeners = listeners;
        this.Arrived.Watch();
    }

    /** The host of the present test. */
    get Host(): MadeUpHost {
        return this._host;
    }

    /** How often the page started the app. */
    get Starts(): number {
        return this._starts;
    }

    /** The details of the present test that differ, with what they show. */
    get WrongDetails(): readonly string[] {
        return [...this._wrongDetails];
    }

    /** The present step and the last inputs, for the text of a failure. */
    get Place(): string {
        return `step: ${this._step}\nlast input: ${this.Arrived.Trail}`;
    }

    /** Begins a new test, with its details if asked. Gives the list that takes the error log of each of its starts. */
    Begin(hasDetails: boolean): readonly (readonly string[])[] {
        this._hosts = [];
        this._logs = [];
        this._hasDetails = hasDetails;
        this._wrongDetails.clear();
        this._patience = _detailLimit;
        return this._logs;
    }

    /** Takes the app of the last test away, sets the world up and starts the app. */
    async Start(changes: Partial<IWorld>): Promise<void> {
        const world = { ..._usual, ...changes };
        this._step = "the start of the app";
        this._starts++;
        this.Clear();
        this._host = HostOf(world);
        this._hosts.push(this._host);
        this._logs.push(this._host.Errors);
        this._isDesktop = IsDesktop(world.Host);
        world.Prepare(this._host);

        if (!this._isDesktop) {
            Object.entries(SavedFiles(world)).forEach(([name, text]) => {
                localStorage.setItem(StorageKey(name), text);
            });
        }

        this.SetBrowser(world);
        await this.SetContrast(world.HasContrast);
        await this.Resize(...world.Size);
        const { StartUI: start } = await import("./Assets/UI/StartUI.js");
        await start(this._host.UI);
        await Rest();
    }

    /** Does the act, and then waits until each look shows what is wanted. */
    async Step(name: string, act: (() => unknown) | null, ...sights: readonly Sight[]): Promise<void> {
        this._step = name;
        this.Arrived.Clear();
        await act?.();

        for (const [look, wanted] of sights) {
            await See(look, wanted);
        }
    }

    /**
     * Does the act and looks at a small detail: a look, a place, a size or a speed, without which the user can still do
     * everything. Leaves both out unless the run is one with the details, so no later step may need the act. A detail
     * that differs fails the test at its end, and the steps and details after it still run.
     */
    async Detail(name: string, act: (() => unknown) | null, ...sights: readonly Sight[]): Promise<void> {
        if (!this._hasDetails) {
            return;
        }

        this._step = name;
        this.Arrived.Clear();
        await act?.();

        for (const [look, wanted] of sights) {
            const start = performance.now();

            try {
                await See(look, wanted, Math.max(this._patience, _leastPatience));
            } catch (error) {
                this._patience -= performance.now() - start;
                this._wrongDetails.add(`detail: ${name}\n${error instanceof Error ? error.message : String(error)}`);
            }
        }
    }

    /** Fails unless the app cancels what the browser would do on the first event of the kind that the act causes. */
    async Canceled(kind: string, act: () => Promise<void>): Promise<void> {
        const answers: boolean[] = [];

        /** Notes whether the app canceled the event. */
        function Take(event: Event): void {
            answers.push(event.defaultPrevented);
        }

        window.addEventListener(kind, Take, { once: true });
        await act();
        window.removeEventListener(kind, Take);

        if (answers[0] !== true) {
            throw new Error(answers.length === 0 ? `no ${kind} came` : `the browser answers to the ${kind} as well`);
        }
    }

    /** Has the act put back what the test changes in the page itself, before the next test starts. */
    Undo(act: () => void): void {
        this._undoes.push(act);
    }

    /** Takes the rules about position-area out of the style sheets, which an older web view does not know. */
    LeaveOutPositionArea(): void {
        [...document.styleSheets].forEach(sheet => {
            const place = [...sheet.cssRules].findIndex(rule => rule instanceof CSSSupportsRule
                && rule.conditionText.includes("position-area"));
            const text = sheet.cssRules.item(place)?.cssText;

            if (text !== undefined) {
                sheet.deleteRule(place);
                this.Undo(() => {
                    sheet.insertRule(text, place);
                });
            }
        });
    }

    /** Has the page meet an error that no code handles. */
    MeetError(text: string): void {
        window.dispatchEvent(new ErrorEvent("error", { error: new Error(text) }));
    }

    /** Sets the text size in the settings of the browser. Gives false in an engine whose driver cannot. */
    async SetBrowserTextSize(size: number): Promise<boolean> {
        const isSet = await this.Ask({ Kind: "TextSize", Size: size });
        await Rest();
        return isSet === true;
    }

    /** Gives the page the text size that it would get from the browser, in every engine. */
    async SetTextSize(size: number): Promise<void> {
        SetRootSize(size);
        await Rest();
    }

    /**
     * Fails when a control lacks its name, and when a made-up host gave an answer that no question asks a real one for.
     * Whether each control and each part fits is a detail.
     */
    async Check(): Promise<void> {
        await this.Step("each control has a name", Rest, [NamelessControls, ""]);
        await this.Detail("each control and each part fits", null, [PageDetails, ""]);

        await this.Step("the host gives only answers that a question covers", () => {
            this._hosts.forEach(host => {
                host.RequireCoveredAnswers();
            });
        });
    }

    /** What the app saved in the file, that of its own settings unless it is given. */
    Saved(name = SetupFile): Readonly<Record<string, unknown>> {
        const text = this._isDesktop ? this._host.Storage.TextOf(name) : localStorage.getItem(StorageKey(name));
        const saved: unknown = JSON.parse(text ?? "{}");
        return IsObject(saved) ? saved : {};
    }

    /** Starts the app again, which finds what it saved. */
    async Restart(): Promise<void> {
        const files = [SetupFile, RandomizerFile].filter(name => Object.keys(this.Saved(name)).length > 0)
            .map(name => [name, JSON.stringify(this.Saved(name))] as const);
        await this.Start({ Files: Object.fromEntries(files) });
    }

    /** Chooses the value in the dropdown by a script, since no engine opens its own list for input from outside. */
    async Choose(target: () => HTMLElement | null, value: string): Promise<void> {
        await See(() => target() === null ? "no dropdown" : "found", "found");
        const box = target();

        if (!(box instanceof HTMLSelectElement) || ![...box.options].some(option => option.value === value)) {
            throw new Error(`No dropdown has the choice ${value}.`);
        }

        box.focus();
        box.value = value;
        ["input", "change"].forEach(kind => box.dispatchEvent(new Event(kind, { bubbles: true })));
        await Rest();
    }

    /** The path at which the game file lies on the disk of the test. */
    PathOf(name: string): string {
        return name === "Archive" ? GamePaths.Archive : GamePaths.Mappings;
    }

    /** Chooses the language with the name in the list of the button for it. */
    async ChooseLanguage(name: string): Promise<void> {
        await this.Click(Named(Words("LanguageButtonName"), "button"));
        await See(() => Row(name)() === null ? "no row" : "a row", "a row");
        await this.Click(Row(name));
        await Rest();
    }

    /** Opens the menu of the control with the focus by the keys for it. Only Chromium takes those of Windows. */
    async PressMenuKey(): Promise<void> {
        await this.Press(navigator.userAgent.includes("Macintosh") ? "Control+Enter" : "Shift+F10");
        await See(() => Shown(".pop-up").length, 1);
    }

    /** The lines "role name" that a screen reader gets of the page. */
    async Read(): Promise<readonly string[]> {
        const lines = await this.Ask({ Kind: "Reader" });
        return Array.isArray(lines) ? lines.map(String) : [];
    }

    /** Takes away what the last test left behind, and puts the elements of a fresh page in. */
    private Clear(): void {
        this._undoes.splice(0).forEach(undo => {
            undo();
        });
        this._listeners.Remove();
        this.Clock.Clear();
        this.LetAllGo();
        document.querySelectorAll("#app, .splash").forEach(element => {
            element.remove();
        });
        getSelection()?.removeAllRanges();
        localStorage.clear();
        document.documentElement.lang = "en";
        const [splash, app] = [document.createElement("div"), document.createElement("div")];
        splash.className = "splash";
        app.id = "app";
        app.inert = true;
        document.body.prepend(splash, app);
    }

    /** Gives the browser the text size and the system of the world. */
    private SetBrowser({ TextSize: size, System: browserSystem, Host: host }: IWorld): void {
        const system = host === "Windows" || host === "Mac" || host === "Linux" ? host : browserSystem;
        SetRootSize(size);
        const name = this._browserName.replace(/^Mozilla\/5\.0 \([^)]*\)/, _systems[system]);
        Object.defineProperty(navigator, "userAgent", { configurable: true, value: name });
    }

    /** Switches the contrast theme on or off. */
    private async SetContrast(isOn: boolean): Promise<void> {
        if (matchMedia(_contrast).matches !== isOn) {
            await this.Ask({ Kind: "Contrast", IsOn: isOn });
            await See(() => matchMedia(_contrast).matches, isOn);
        }
    }
}