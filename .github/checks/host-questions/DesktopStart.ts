import { type ChildProcess, spawn } from "node:child_process";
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
import { EndDotNet, EndPrograms, HasEnded } from "./EndPrograms.ts";
import type { INumberedMessage } from "./INumberedMessage.ts";
import type { IStartOutcome } from "./IStartOutcome.ts";
import type { PageMessage } from "./PageMessage.ts";
import { PageOpener } from "./PageOpener.ts";
import { WorkFolder } from "./Paths.ts";
import { KeptFileNames } from "./QuestionFileNames.ts";
import type { QuestionFiles } from "./QuestionFiles.ts";
import { ReadMessage } from "./ReadMessage.ts";
import type { Situation } from "./Situation.ts";
import { StartMilliseconds } from "./StartMilliseconds.ts";
import { StartRecord } from "./StartRecord.ts";
import { ReadWindowTitle } from "./WindowTitle.ts";

/** The milliseconds in which the app ends once the page closed the window. */
const _endLimit = 10_000;

/** The variable that names a file with code that .NET runs before the program. .NET crashes without the file. */
const _hooks = "DOTNET_STARTUP_HOOKS";

/** The message of the questions in a line of the output of the app, or null for another line. */
function MessageIn(line: string): INumberedMessage | null {
    const [, text] = new RegExp(`${LineTag}(\\{.*\\})`).exec(line) ?? [];

    if (text === undefined) {
        return null;
    }

    const fields = FieldsOf(JSON.parse(text));
    return { Number: ValueOf(fields, "Number", IsNumber), Message: ReadMessage(fields.Message) };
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

    /** What opens the pages of the app on Linux. */
    private readonly _opener = new PageOpener(Path.join(WorkFolder, "page-opener"));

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

        try {
            const problem = await this.Follow(app).then(() => null, ErrorText);
            const late = problem === null ? [...await EndProblems(app)] : [];

            if (problem !== null || late.length > 0) {
                EndPrograms(app);
            }

            late.push(...await end);
            return this._record.Outcome(problem, late, this.ReadEntries(late));
        } finally {
            this._data.RemoveFaults();
        }
    }

    /** The entries of the error log after the end. Gives none when the log cannot be read, and notes the reason. */
    private ReadEntries(late: string[]): readonly string[] {
        try {
            return this._data.ReadLog();
        } catch (error: unknown) {
            late.push(`The error log cannot be read: ${ErrorText(error)}`);
            return [];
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

    /** Starts the program of the app, on Linux and macOS as the first one of a group, which ends as a whole. */
    private Spawn(): ChildProcess {
        const hooks = this._situation === "CrashingDotNet" ? { [_hooks]: this._data.At("MissingHook.dll") } : {};
        return spawn(AskingApp, [], {
            stdio: ["ignore", "pipe", "pipe"], detached: process.platform !== "win32",
            env: { ...process.env, ...hooks, ...this._opener.Install(), XDG_DATA_HOME: DataHome },
        });
    }

    /**
     * Answers each message of the page until its last one. Fails when the output of the app ends before, and when the
     * start takes too long. The output can stay open after the end of the app, as long as a program that it started
     * runs.
     */
    private async Follow(app: ChildProcess): Promise<void> {
        const { pid: id, stdout: output, stderr: errors } = app;

        if (id === undefined || output === null || errors === null) {
            throw new Error("The app did not start.");
        }

        createInterface(errors).on("line", line => this._output.push(line));

        const signal = AbortSignal.timeout(StartMilliseconds);

        for await (const line of createInterface({ input: output, signal })) {
            const numbered = MessageIn(line);

            if (numbered === null) {
                this._output.push(line);
                continue;
            }

            const { Number: number, Message: message } = numbered;
            this.Reply(number, this.AnswerTo(message, id));

            if (message.Kind === "End") {
                // Takes the later output, so that the app never waits for a reader.
                output.resume();
                return;
            }
        }

        const reason = signal.aborted ? `The app did not have all answers after ${String(StartMilliseconds)} ms.`
            : "The app ended before it had all answers.";
        throw new Error(`${reason} Its output:\n${this._output.join("\n")}`);
    }

    /** Writes the reply to the message of the number into the file that the page reads. */
    private Reply(number: number, reply: unknown): void {
        this._data.SaveSettings(ReplyName, JSON.stringify({ Number: number, Reply: reply }));
    }

    /** Does what the message of the app with the number asks for and gives the reply. */
    private AnswerTo(message: PageMessage, id: number): unknown {
        switch (message.Kind) {
            case "Begin":
                return {
                    System: DesktopSystem(), Situation: this._situation, Folder: `${this._files.Folder}${Path.sep}`,
                };
            case "Do":
                this.Do(message.Deed, id);
                return true;
            case "ReadLog":
                return this._data.ReadLog();
            case "ReadOpenedPage":
                return this._opener.Opened;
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

    /** Does the deed around the app of the number. */
    private Do(deed: Deed, id: number): void {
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
                EndDotNet(id);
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