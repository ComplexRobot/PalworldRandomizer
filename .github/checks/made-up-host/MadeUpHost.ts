import type { DotNetObstacle } from "../../../PalworldRandomizer.DomRenderer/UI/Host/DotNetObstacle.js";
import type { IUIHost } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IUIHost.js";
import { BrowserGameFiles } from "./BrowserGameFiles.ts";
import { DesktopGameFiles } from "./DesktopGameFiles.ts";
import type { IMadeUpStart } from "./IMadeUpStart.ts";
import { MadeUpDialogs } from "./MadeUpDialogs.ts";
import { MadeUpDisk } from "./MadeUpDisk.ts";
import { MadeUpDotNet } from "./MadeUpDotNet.ts";
import { MadeUpDrags } from "./MadeUpDrags.ts";
import { MadeUpGameData } from "./MadeUpGameData.ts";
import { MadeUpIcons } from "./MadeUpIcons.ts";
import { MadeUpStorage } from "./MadeUpStorage.ts";
import { IsDesktop, type MadeUpSystem } from "./MadeUpSystem.ts";
import { MadeUpWindow } from "./MadeUpWindow.ts";
import { RecordAnswers } from "./RecordAnswers.ts";
import { UncoveredAnswers } from "./UncoveredAnswers.ts";

/** The name of the file with the settings of the app. */
const _settingsName = "Setup.json";

/** The name of the file with the settings of the randomizer. */
const _randomizerName = "RandomizerSettings.json";

/** The name of the file in which version 2.x kept the settings of the randomizer. */
const _releasedName = "AutoSavedTemplate.json";

/** The parts of the host that differ between the desktop app and the browser version. */
type SystemParts = Omit<IUIHost, "FileDrags" | "GameData" | "Icons" | "ReportError">;

/**
 * A host that needs no system and no .NET, for the tests of the interface. UI is what the interface gets, and through
 * the other members a test does what the user, the system and .NET do. The questions in host-questions hold it to the
 * answers of the real hosts.
 */
export class MadeUpHost {
    /** The files and folders outside of the app. */
    public readonly Disk: MadeUpDisk;

    /** The settings files of the desktop app. */
    public readonly Storage: MadeUpStorage;

    /** The file dialogs. */
    public readonly Dialogs = new MadeUpDialogs();

    /** The window, which the UI gets in the desktop app alone. */
    public readonly Window: MadeUpWindow;

    /** The icons that .NET saved. */
    public readonly Icons = new MadeUpIcons();

    /** The test and the loading of the game files. */
    public readonly GameData: MadeUpGameData;

    /** The installation or the start of .NET. */
    public readonly DotNet: MadeUpDotNet;

    /** The files that the user drags over the page. */
    public readonly Drags: MadeUpDrags;

    /** What the interface gets. */
    public readonly UI: IUIHost;

    /** Where the host pretends to run. */
    private readonly _system: MadeUpSystem;

    /** The error log. */
    private readonly _errors: string[] = [];

    /** The kinds of answers that the interface got. */
    private readonly _answers = new Set<string>();

    /** Makes the host as the app finds it at its start. */
    public constructor(start: IMadeUpStart) {
        const { System: system, DotNet: dotNet = "Running" } = start;
        const isDesktop = IsDesktop(system);
        this._system = system;
        this.Disk = new MadeUpDisk(start.Disk ?? {});
        this.Storage = new MadeUpStorage(start.SettingsFiles ?? {});
        this.Window = new MadeUpWindow(system);
        const desktopFiles = new DesktopGameFiles(system === "Mac", this.Disk, this.Dialogs,
            this.Storage.File(_settingsName));
        const browserFiles = new BrowserGameFiles(system, this.Disk, this.Dialogs,
            start.KeptFiles ?? {});
        this.GameData = new MadeUpGameData(this.Disk, this.Icons, file => isDesktop || browserFiles.CanOpen(file));
        this.DotNet = new MadeUpDotNet(this.GameData);
        this.Drags = new MadeUpDrags(path =>
            isDesktop ? desktopFiles.FileAt(path) : browserFiles.DroppedFile(path));
        const obstacle = dotNet === "Running" || dotNet === "Starting" ? null : dotNet;
        const parts = isDesktop ? this.DesktopParts(desktopFiles) : this.BrowserParts(browserFiles, obstacle);
        this.UI = RecordAnswers({
            ...parts, FileDrags: this.Drags, GameData: this.GameData, Icons: this.Icons,

            /** Adds the text to the error log. */
            ReportError: text => {
                this._errors.push(text);
            },
        }, answer => {
            this._answers.add(answer);
        });

        if (obstacle !== null) {
            this.DotNet.End();
        } else if (dotNet === "Running") {
            this.RunDotNet();
        }
    }

    /** The texts in the error log, in their order. */
    public get Errors(): readonly string[] {
        return this._errors;
    }

    /** The kinds of answers that the interface got, such as GameFiles.Check gives Missing. */
    public get Answers(): readonly string[] {
        return [...this._answers].sort();
    }

    /**
     * Throws when the interface got a kind of answer that no question asks the real host for, and names it. Call it at
     * the end of each test.
     */
    public RequireCoveredAnswers(): void {
        const uncovered = UncoveredAnswers(this._system, this.Answers);

        if (uncovered.length > 0) {
            throw new Error(`No question asks a real host on ${this._system} for these answers of the made-up one: `
                + `${uncovered.join("; ")}. Add a question to host-questions that brings them about.`);
        }
    }

    /** Has .NET run, for a start at which it was still to come. The desktop app has found one and installs none. */
    public RunDotNet(): void {
        if (IsDesktop(this._system)) {
            this.GameData.NoteDotNet("Running");
        } else {
            this.DotNet.TellStart({ Kind: "Running" });
        }
    }

    /** The parts of the desktop app. */
    private DesktopParts(files: DesktopGameFiles): SystemParts {
        return {
            Window: this.Window,
            DotNet: this.DotNet.Setup(),
            DotNetStart: null,
            Settings: this.Storage.File(_settingsName),
            RandomizerSettings: this.Storage.File(_randomizerName),
            ReleasedSettings: this.Storage.File(_releasedName),
            GameFiles: files,
        };
    }

    /** The parts of the browser version. */
    private BrowserParts(files: BrowserGameFiles, obstacle: DotNetObstacle | null): SystemParts {
        return {
            Window: null,
            DotNet: obstacle,
            DotNetStart: obstacle === null ? this.DotNet.Start() : null,
            Settings: null,
            RandomizerSettings: null,
            ReleasedSettings: null,
            GameFiles: files,
        };
    }
}