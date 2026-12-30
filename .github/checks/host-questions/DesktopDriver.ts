import { type ChildProcess, execFileSync, spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import Path from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as Pause } from "node:timers/promises";
import type { FileAccess } from "../made-up-host/FileAccess.ts";
import type { MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";
import { AskingApp } from "./AskingApp.ts";
import type { Deed } from "./Deed.ts";
import { ErrorEntries } from "./ErrorEntries.ts";
import type { HostReport } from "./HostReport.ts";
import type { IHostDriver } from "./IHostDriver.ts";
import type { INumberedMessage } from "./INumberedMessage.ts";
import { IsObject } from "./IsObject.ts";
import type { IStartOutcome } from "./IStartOutcome.ts";
import type { PageMessage } from "./PageMessage.ts";
import { QuestionFolderPath } from "./Paths.ts";
import { Allow, type QuestionFiles, Refuse } from "./QuestionFiles.ts";
import { RemoveFolder } from "./RemoveFolder.ts";
import type { Situation } from "./Situation.ts";
import { SmallDisk } from "./SmallDisk.ts";
import { TextOfError } from "./TextOfError.ts";

/** What a line of the script of the questions holds in the output of the app. */
const _line = /HostQuestions (\{.*\})/;

/** The name of the .NET program of the app. */
const _program = "PalworldRandomizer.AppProcess";

/** The milliseconds after which a start of the app with all questions counts as stuck. */
const _startLimit = 120_000;

/** The milliseconds in which the app ends once the page closed the window. */
const _endLimit = 10_000;

/** The mode of a folder that the app can use. */
const _folderMode = 0o700;

/** The mode of a file that the app can use. */
const _fileMode = 0o600;

/** The mode of a folder in which nothing can be made or removed. */
const _fixedFolderMode = 0o500;

/** The rights to make files and folders in a folder of Windows. */
const _makingRights = "WD,AD";

/** The folder in the data folder with the numbered folders of the web views. */
const _webViews = "WebView";

/** The path in the data folder of a file that the app removes from the first folder of the web views. */
const _heldFile = `${_webViews}/1/EBWebView/lockfile`;

/** The path in the data folder of the .NET that the app installed, by its version. */
const _installedDotNet = "DotNet/11.0";

/** The variable that names a file with code that .NET runs before the program. .NET crashes without the file. */
const _hooks = "DOTNET_STARTUP_HOOKS";

/** Where the desktop app runs on this computer. */
export function DesktopSystem(): MadeUpSystem {
    return process.platform === "win32" ? "Windows" : process.platform === "darwin" ? "Mac" : "Linux";
}

/** The data folder of the app. On Linux it is one of the questions. */
function FindDataFolder(): string {
    const parents = new Map<NodeJS.Platform, string>([
        ["win32", process.env.LOCALAPPDATA ?? ""], ["darwin", Path.join(homedir(), "Library/Application Support")],
    ]);
    return Path.join(parents.get(process.platform) ?? Path.join(QuestionFolderPath, "data"), "Palworld-Randomizer");
}

/** The data folder of the app. */
const _data = FindDataFolder();

/** The file in the second folder of the web views, which its web view has as long as it runs. */
const _nextFile = Path.join(_data, `${_webViews}/2/EBWebView/lockfile`);

/** The folder with the settings files. */
const _settings = Path.join(_data, "Config");

/** The folder of the icons. */
const _icons = Path.join(_data, "Images");

/** The icon that a deed refuses. */
const _lockedIcon = Path.join(_icons, "PalIcon/T_MadeUpPal.png");

/** The entries of the error log. */
function ReadLog(): readonly string[] {
    const log = Path.join(_data, "Logs/errors.log");
    return existsSync(log) ? ErrorEntries(readFileSync(log, "utf8")) : [];
}

/** Ends the .NET program of the app. */
function EndDotNet(): void {
    if (process.platform === "win32") {
        execFileSync("taskkill", ["/F", "/IM", `${_program}.exe`], { stdio: "ignore" });
    } else {
        execFileSync("pkill", ["-KILL", "-f", _program]);
    }
}

/** Lets the app read and save every settings file. */
function FreeSettings(disk: SmallDisk | null): void {
    Allow(_settings, _folderMode);
    disk?.Clear();
    readdirSync(_settings).forEach(file => {
        Allow(Path.join(_settings, file), _fileMode);
    });
}

/** Removes the settings, the log and the icons. The folder of the settings stays, as a small disk can lie in it. */
function ClearData(disk: SmallDisk | null): void {
    if (existsSync(_lockedIcon)) {
        Allow(_lockedIcon, _fileMode);
    }

    RemoveFolder(_icons);
    RemoveFolder(Path.join(_data, "Logs"));
    FreeSettings(disk);
    readdirSync(_settings).forEach(file => {
        RemoveFolder(Path.join(_settings, file));
    });
}

/** Whether the value is a message of the script of the questions. */
function IsNumberedMessage(value: unknown): value is INumberedMessage {
    return IsObject(value) && typeof value.Number === "number" && IsObject(value.Message);
}

/** The message in a line of the output. */
function ReadMessage(text: string): INumberedMessage {
    const message: unknown = JSON.parse(text);

    if (!IsNumberedMessage(message)) {
        throw new TypeError(`The page wrote no message: ${text}`);
    }

    return message;
}

/** Whether the app has ended, by itself or by a signal. */
function HasEnded(app: ChildProcess): boolean {
    return app.exitCode !== null || app.signalCode !== null;
}

/** Waits until the app ends, which the page asked its window for. Tells of an end that is late or has an error code. */
async function EndProblems(app: ChildProcess): Promise<readonly string[]> {
    if (!HasEnded(app)) {
        await Promise.race([once(app, "exit"), Pause(_endLimit, null, { ref: false })]);
    }

    if (!HasEnded(app)) {
        return [`The app still ran ${String(_endLimit)} ms after its window closed.`];
    }

    return app.exitCode === 0 ? []
        : [`The app ended with ${String(app.exitCode ?? app.signalCode)} after its window closed.`];
}

/** One start of the desktop app whose page asks the questions. */
class DesktopStart {
    /** The files of the questions. */
    private readonly _files: QuestionFiles;

    /** The small disk with the settings files, on Linux alone. */
    private readonly _disk: SmallDisk | null;

    /** What the start meets. */
    private readonly _situation: Situation;

    /** The last lines of the output, for an error. */
    private readonly _output: string[] = [];

    /** Takes the files of the questions, the small disk and what the start meets. */
    public constructor(files: QuestionFiles, disk: SmallDisk | null, situation: Situation) {
        this._files = files;
        this._disk = disk;
        this._situation = situation;
    }

    /** Starts the app, does what the page asks for, and settles once the app has ended. */
    public async Run(): Promise<IStartOutcome> {
        this.Prepare();
        const hooks = this._situation === "CrashingDotNet" ? { [_hooks]: Path.join(_data, "MissingHook.dll") } : {};
        const app = spawn(AskingApp, [], {
            stdio: ["ignore", "pipe", "pipe"], env: { ...process.env, ...hooks, XDG_DATA_HOME: Path.dirname(_data) },
        });
        const end = once(app, "exit");
        const stop = setTimeout(() => app.kill("SIGKILL"), _startLimit);

        try {
            const report = await this.Follow(app).catch(TextOfError);
            const late = typeof report === "string" ? [] : await EndProblems(app);
            app.kill("SIGKILL");
            await end;
            return { Report: report, Late: late, Entries: ReadLog() };
        } finally {
            clearTimeout(stop);
            this.RemoveFault();
        }
    }

    /**
     * Leaves the settings of an earlier session, in which the user chose both files, no log and no icons, and brings
     * about what the start shall meet.
     */
    private Prepare(): void {
        ClearData(this._disk);
        this._files.Restore();
        this.Reply(0, null);

        if (this._situation !== "FirstStart") {
            writeFileSync(Path.join(_settings, "Setup.json"), JSON.stringify({
                Archive: this._files.PathOf("Kept.pak"), Mappings: this._files.PathOf("Kept.usmap"),
            }));
            writeFileSync(Path.join(_settings, "AutoSavedTemplate.json"), "{}");
        }

        this.PlantFault();
    }

    /** Puts a file in the place of a folder, or a folder in the place of a file, where the situation has that. */
    private PlantFault(): void {
        if (this._situation === "FileForDotNet") {
            this.RemoveFault();
            mkdirSync(Path.join(_data, Path.dirname(_installedDotNet)), { recursive: true });
            writeFileSync(Path.join(_data, _installedDotNet), "");
        } else if (this._situation === "HeldWebView") {
            // Waits for the browser of the app before, which runs on for a moment. The app takes no folder in use.
            RemoveFolder(Path.join(_data, _webViews));
            mkdirSync(Path.join(_data, _heldFile), { recursive: true });
        }
    }

    /** Removes what PlantFault put into the place, and the file of the app there, which it holds until its end. */
    private RemoveFault(): void {
        if (this._situation === "FileForDotNet") {
            RemoveFolder(Path.join(_data, _installedDotNet));
        } else if (this._situation === "HeldWebView") {
            RemoveFolder(Path.join(_data, _heldFile));
        }
    }

    /** Answers each message of the page until it has all answers. */
    private async Follow(app: ChildProcess): Promise<HostReport> {
        if (app.stdout === null || app.stderr === null) {
            throw new Error("The app has no output.");
        }

        createInterface(app.stderr).on("line", line => this._output.push(line));

        for await (const line of createInterface(app.stdout)) {
            const [, text] = _line.exec(line) ?? [];

            if (text === undefined) {
                this._output.push(line);
                continue;
            }

            const { Number: number, Message: message } = ReadMessage(text);
            this.Reply(number, this.AnswerTo(message));

            if (message.Kind === "Answers") {
                // Takes the later output, so that the app never waits for a reader.
                app.stdout.resume();
                return message;
            }
        }

        throw new Error(`The app ended before it had all answers. Its output:\n${this._output.join("\n")}`);
    }

    /** Writes the reply to the message of the number into the file that the page reads. */
    private Reply(number: number, reply: unknown): void {
        writeFileSync(Path.join(_settings, "Reply.json"), JSON.stringify({ Number: number, Reply: reply }));
    }

    /** Does what the message asks for and gives the reply. */
    private AnswerTo(message: PageMessage): unknown {
        switch (message.Kind) {
            case "Begin":
                return {
                    System: DesktopSystem(), Situation: this._situation, Folder: `${this._files.Folder}${Path.sep}`,
                };
            case "Do":
                this.Do(message.Deed);
                return true;
            case "ReadLog":
                return ReadLog();
            case "Answers":
                this.RequireNextWebView();
                return true;
            case "Kept":
                return true;
        }
    }

    /** Fails when the app did not take the folder after the held one. Only WebView2 is sure to write there. */
    private RequireNextWebView(): void {
        if (this._situation === "HeldWebView" && process.platform === "win32" && !existsSync(_nextFile)) {
            throw new Error(`The app has no web view in the folder after the held one: ${_nextFile} is missing.`);
        }
    }

    /** Does the deed. */
    private Do(deed: Deed): void {
        switch (deed.Kind) {
            case "SetAccess":
                this.SetAccess(Path.join(_settings, deed.File), deed.Access);
                break;
            case "Replace":
                this._files.Replace(deed.File);
                break;
            case "Remove":
                this._files.Remove(deed.File);
                break;
            case "LockIcon":
                Refuse(_lockedIcon, "R", 0);
                break;
            case "EndDotNet":
                EndDotNet();
                break;
            case "Drag":
            case "Drop":
            case "Leave":
            case "PlanDialog":
                throw new Error(`The driver of the desktop app cannot do ${deed.Kind}.`);
        }
    }

    /** Lets the app read and save the settings file, or refuses what the access says. */
    private SetAccess(path: string, access: FileAccess): void {
        FreeSettings(this._disk);

        if (access === "Locked") {
            Refuse(path, "R", 0);
        } else if (access === "ReadOnly") {
            Refuse(_settings, _makingRights, _fixedFolderMode);
        } else if (access === "FullDisk") {
            this._disk?.Fill();
        }
    }
}

/** Starts the desktop app of this computer. */
export class DesktopDriver implements IHostDriver {
    /** Where the host runs. */
    public readonly System = DesktopSystem();

    /** The files of the questions. */
    private readonly _files: QuestionFiles;

    /** The small disk with the settings files, on Linux alone. */
    private readonly _disk: SmallDisk | null;

    /** Takes the files of the questions. */
    public constructor(files: QuestionFiles) {
        this._files = files;
        mkdirSync(_settings, { recursive: true, mode: _folderMode });
        this._disk = this.System === "Linux" ? new SmallDisk(_settings) : null;
    }

    /** Starts the app in the situation, and settles once it has ended. */
    public Ask(situation: Situation): Promise<IStartOutcome> {
        return new DesktopStart(this._files, this._disk, situation).Run();
    }

    /** Leaves nothing of the questions in the data folder, which later tests on this computer use too. */
    public End(): Promise<void> {
        ClearData(this._disk);
        this._disk?.Unmount();
        return Promise.resolve();
    }
}