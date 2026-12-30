import { type ChildProcess, execFileSync, spawn } from "node:child_process";
import { once } from "node:events";
import Path from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as Pause } from "node:timers/promises";
import { ErrorText } from "../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";
import { FieldsOf, IsNumber, ValueOf } from "../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import { ReleasedSettingsName } from "../../../PalworldRandomizer.DomRenderer/UI/Randomizer/RandomizerFiles.ts";
import { SettingsName } from "../../../PalworldRandomizer.DomRenderer/UI/Settings/SettingsName.ts";
import { type AppData, DataHome } from "./AppData.ts";
import { AskingApp } from "./AskingApp.ts";
import type { Deed } from "./Deed.ts";
import { LineTag, ReplyName } from "./DesktopNames.ts";
import { DesktopSystem } from "./DesktopSystem.ts";
import type { INumberedMessage } from "./INumberedMessage.ts";
import type { IStartOutcome } from "./IStartOutcome.ts";
import type { PageMessage } from "./PageMessage.ts";
import { PageOpenerVariables, ReadOpenedPage } from "./PageOpener.ts";
import { KeptFileNames } from "./QuestionFileNames.ts";
import type { QuestionFiles } from "./QuestionFiles.ts";
import { ReadMessage } from "./ReadMessage.ts";
import type { Situation } from "./Situation.ts";
import { StartRecord } from "./StartRecord.ts";
import { ReadWindowTitle } from "./WindowTitle.ts";

/** The name of the .NET program of the app. */
const _program = "PalworldRandomizer.AppProcess";

/** The milliseconds after which a start of the app with all questions counts as stuck. */
const _startLimit = 90_000;

/** The milliseconds in which the app ends once the page closed the window. */
const _endLimit = 10_000;

/** The variable that names a file with code that .NET runs before the program. .NET crashes without the file. */
const _hooks = "DOTNET_STARTUP_HOOKS";

/** Ends the .NET program of the app. */
function EndDotNet(): void {
    if (process.platform === "win32") {
        execFileSync("taskkill", ["/F", "/IM", `${_program}.exe`], { stdio: "ignore" });
    } else {
        execFileSync("pkill", ["-KILL", "-f", _program]);
    }
}

/** The message of the questions in a line of the output of the app, or null for another line. */
function MessageIn(line: string): INumberedMessage | null {
    const [, text] = new RegExp(`${LineTag}(\\{.*\\})`).exec(line) ?? [];

    if (text === undefined) {
        return null;
    }

    const fields = FieldsOf(JSON.parse(text));
    return { Number: ValueOf(fields, "Number", IsNumber), Message: ReadMessage(fields.Message) };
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
export class DesktopStart {
    /** The files of the questions. */
    private readonly _files: QuestionFiles;

    /** The data folder of the app. */
    private readonly _data: AppData;

    /** What the start meets. */
    private readonly _situation: Situation;

    /** What the page told so far. */
    private readonly _record = new StartRecord();

    /** The lines of the output without a message, for an error. */
    private readonly _output: string[] = [];

    /** Takes the files of the questions, the data folder and what the start meets. */
    public constructor(files: QuestionFiles, data: AppData, situation: Situation) {
        this._files = files;
        this._data = data;
        this._situation = situation;
    }

    /** Starts the app, does what the page asks for, and settles once the app has ended. */
    public async Run(): Promise<IStartOutcome> {
        this.Prepare();
        const app = this.Spawn();
        const end = once(app, "exit").then(() => [], (error: unknown) => [ErrorText(error)]);
        const stop = setTimeout(() => app.kill("SIGKILL"), _startLimit);

        try {
            const problem = await this.Follow(app).then(() => null, ErrorText);
            const late = problem === null ? await EndProblems(app) : [];
            app.kill("SIGKILL");
            const failed = await end;
            return this._record.Outcome(problem, [...late, ...failed], this._data.ReadLog());
        } finally {
            clearTimeout(stop);
            this._data.RemoveFaults();
        }
    }

    /**
     * Leaves the settings of an earlier session, in which the user chose both files, no log and no icons, and brings
     * about what the start shall meet.
     */
    private Prepare(): void {
        this._data.Clear();
        this._files.Restore();
        this.Reply(0, null);

        if (this._situation !== "FirstStart") {
            const kept = Object.entries(KeptFileNames).map(([name, file]) => [name, this._files.PathOf(file)] as const);
            this._data.SaveSettings(SettingsName, JSON.stringify(Object.fromEntries(kept)));
            this._data.SaveSettings(ReleasedSettingsName, "{}");
        }

        this._data.PlantFault(this._situation);
    }

    /** Starts the program of the app. */
    private Spawn(): ChildProcess {
        const hooks = this._situation === "CrashingDotNet" ? { [_hooks]: this._data.At("MissingHook.dll") } : {};
        return spawn(AskingApp, [], {
            stdio: ["ignore", "pipe", "pipe"],
            env: { ...process.env, ...hooks, ...PageOpenerVariables(), XDG_DATA_HOME: DataHome },
        });
    }

    /** Answers each message of the page until its last one. */
    private async Follow(app: ChildProcess): Promise<void> {
        if (app.stdout === null || app.stderr === null) {
            throw new Error("The app has no output.");
        }

        createInterface(app.stderr).on("line", line => this._output.push(line));

        for await (const line of createInterface(app.stdout)) {
            const numbered = MessageIn(line);

            if (numbered === null) {
                this._output.push(line);
                continue;
            }

            const { Number: number, Message: message } = numbered;
            this.Reply(number, this.AnswerTo(message, app.pid ?? 0));

            if (message.Kind === "End") {
                // Takes the later output, so that the app never waits for a reader.
                app.stdout.resume();
                return;
            }
        }

        throw new Error(`The app ended, or was ended after ${String(_startLimit)} ms, before it had all answers. `
            + `Its output:\n${this._output.join("\n")}`);
    }

    /** Writes the reply to the message of the number into the file that the page reads. */
    private Reply(number: number, reply: unknown): void {
        this._data.SaveSettings(ReplyName, JSON.stringify({ Number: number, Reply: reply }));
    }

    /** Does what the message asks for and gives the reply. */
    private AnswerTo(message: PageMessage, id: number): unknown {
        switch (message.Kind) {
            case "Begin":
                return {
                    System: DesktopSystem(), Situation: this._situation, Folder: `${this._files.Folder}${Path.sep}`,
                };
            case "Do":
                this.Do(message.Deed);
                return true;
            case "ReadLog":
                return this._data.ReadLog();
            case "ReadOpenedPage":
                return ReadOpenedPage();
            case "ReadTitle":
                return ReadWindowTitle(id);
            case "Answered":
                this._record.Note(message);
                return true;
            case "End":
                this._record.Note(message);

                if (this._situation === "HeldWebView") {
                    this._data.RequireNextWebView();
                }

                return true;
            case "Kept":
                throw new Error("The desktop app has no visit before the start.");
        }
    }

    /** Does the deed. */
    private Do(deed: Deed): void {
        switch (deed.Kind) {
            case "SetAccess":
                this._data.SetAccess(deed.File, deed.Access);
                break;
            case "Replace":
                this._files.Replace(deed.File);
                break;
            case "Remove":
                this._files.Remove(deed.File);
                break;
            case "LockIcon":
                this._data.LockIcon();
                break;
            case "EndDotNet":
                EndDotNet();
                break;
            case "Drag":
            case "Drop":
            case "Leave":
            case "PlanDialog":
            case "PickDropped":
                throw new Error(`The driver of the desktop app cannot do ${deed.Kind}.`);
        }
    }
}