import { existsSync } from "node:fs";
import { copyFile, cp, mkdir, readdir, writeFile } from "node:fs/promises";
import Path from "node:path";
import { Within } from "../../host-questions/Within.ts";
import { TimeLeft } from "../../test-report/Deadline.ts";
import { InWords } from "./InWords.ts";
import type { ICrashReport } from "./ICrashReport.ts";
import type { IProcess } from "./IProcess.ts";
import type { IStateSource } from "./IStateSource.ts";
import { Limits } from "./Limits.ts";
import { RunIntoFile } from "./RunIntoFile.ts";
import type { RunningApp } from "./RunningApp.ts";
import type { UserData } from "./UserData.ts";
import { LookFor } from "./Waits.ts";

/** The folder that tests.yml uploads, and the shared Mac as APP_STATE of step_notes.py. */
const _folder = Path.resolve(".build", "app-state");

/**
 * The most milliseconds for everything that Save does, and the most of the time until the report, which the tries after
 * it need. The programs that it starts get a part of that, so that the files which they made can still be listed.
 */
const _limit = 40_000;
const _shareOfTime = 0.25;
const _shareOfPrograms = 0.75;

/** The most milliseconds that the end of the run waits for the reports of crashes. */
const _reportLimit = 30_000;

/** The signals with which the driver ends an app. */
const _ownSignals: readonly (NodeJS.Signals | null)[] = ["SIGKILL", "SIGTERM"];

/** The least exit code of a program that Windows ended because it crashed. */
const _leastCrashCode = 0xC0000000;

/** Whether the app crashed: a signal ended it that the driver does not send, or Windows ended it for its fault. */
function HasCrashed({ Process: { exitCode: code, signalCode: signal } }: RunningApp): boolean {
    return signal !== null && !_ownSignals.includes(signal) || code !== null && code >= _leastCrashCode;
}

/** The label of the process, which no other process has. */
function LabelOf({ Id: id, Name: name }: IProcess): string {
    return `${Path.basename(name).replaceAll(/[^\w.]+/gu, "-")}-${String(id)}`;
}

/**
 * Saves what the apps do at the first failed try of a check in this run, for a developer who looks for the cause later,
 * also when the check passes on its next try. It never fails, and changes the result of no check.
 */
export class AppStateSaver {
    /** How this system saves it. */
    private readonly _source: IStateSource;

    /** Whether a try had its turn. */
    private _isTaken = false;

    /** What could not be saved. */
    private _problems: string[] = [];

    /** The apps whose state Save saved. */
    private _apps: readonly RunningApp[] = [];

    /**
     * The numbers of their processes. It also holds null, so that a report about the web view of a user counts as one
     * about a saved process.
     */
    private readonly _processes = new Set<number | null>([null]);

    /** Saves as the source says. */
    public constructor(source: IStateSource) {
        this._source = source;
    }

    /**
     * Saves the state of the apps, their processes among them, what the apps left in the folders of the users, and what
     * the programs of the screen wrote. Only the first call with an app does so, and gives true. The apps of other
     * checks run on, because a debugger stops what it reads.
     */
    public async Save(apps: readonly RunningApp[], users: readonly UserData[], screenOutput: string): Promise<boolean> {
        if (this._isTaken || apps.length === 0) {
            return false;
        }

        this._isTaken = true;
        this._apps = apps;
        const start = performance.now();
        const limit = Math.round(Math.min(_limit, TimeLeft() * _shareOfTime));
        await this.Try("everything", () => Within("the state of the app",
            this.SaveAll(users, screenOutput, AbortSignal.timeout(Math.round(limit * _shareOfPrograms))), limit));
        const files = existsSync(_folder) ? await readdir(_folder) : [];
        console.log(`Saved the state of the app at the first failed try in ${String(Math.round(performance.now()
            - start))} of at most ${String(limit)} ms: ${files.join(", ")}`);
        this.TellProblems();
        return true;
    }

    /**
     * Copies the reports of crashes that the system wrote after Save, at the end of the run. A Mac can take 40 seconds
     * for its first one. Only then it is known which of the apps crashed, because on Linux an app counts as running
     * until the system wrote its memory.
     */
    public async Finish(): Promise<void> {
        if (!this._isTaken) {
            return;
        }

        await Promise.all(this._apps.filter(HasCrashed).map(({ Process: { pid: id } }) =>
            this.Try("the crash of the app", () => LookFor(`a report of ${String(id)}`, () => this.HasReport(id),
                () => "", Math.min(_reportLimit, TimeLeft())))));
        await this.Try("the reports of crashes", () => this.SaveCrashReports([]));
        this.TellProblems();
    }

    /** Tells what could not be saved since the last call. */
    private TellProblems(): void {
        this._problems.forEach(problem => {
            console.log(`::warning::A part of the state of the app is missing: ${problem.replaceAll(/\s+/gu, " ")}`);
        });
        this._problems = [];
    }

    /** Saves everything. The signal ends the programs that do it. */
    private async SaveAll(users: readonly UserData[], screenOutput: string, end: AbortSignal): Promise<void> {
        await mkdir(_folder, { recursive: true });
        await Promise.all([
            this.Try("the program", () => copyFile(this._source.Program,
                Path.join(_folder, Path.basename(this._source.Program)))),
            ...screenOutput === "" ? [] : [this.Try("the output of the screen", () =>
                writeFile(Path.join(_folder, "Screen.txt"), screenOutput))],
            ...this._apps.map(app => this.SaveApp(app, end)),
            ...users.map(user => user.LogFolder).filter(existsSync).map((folder, index) => this.Try("the log", () =>
                cp(folder, Path.join(_folder, `Logs-${String(index + 1)}`), { recursive: true }))),
        ]);
        await this.Try("the reports of crashes", () => this.SaveCrashReports(users));
    }

    /** Saves what the app told, a picture of its screen and the stacks of its processes. */
    private async SaveApp(app: RunningApp, end: AbortSignal): Promise<void> {
        const own = { Id: app.Process.pid ?? 0, Name: this._source.Program };
        const label = LabelOf(own);
        const others: IProcess[] = [];
        await this.Try("the history", () => writeFile(Path.join(_folder, `${label}-history.txt`),
            `${app.History}\n\nThe whole output:\n${app.Output}`));

        if (!app.HasEnded) {
            await this.Try("the list of processes", async () => {
                others.push(...await Within("the processes of the app", this._source.ProcessesOf(app), Limits.Step));
            });
        }

        [own, ...others].forEach(({ Id: id }) => this._processes.add(id));
        await Promise.all([
            this.Try("the picture", () => RunIntoFile(app.PictureCommand(`${label}.png`), _folder,
                Path.join(_folder, `${label}-picture.txt`), end)),
            ...[...app.HasEnded ? [] : [own], ...others].map(process => {
                const name = LabelOf(process);
                return this.Try(name, () => RunIntoFile(this._source.ProcessCommand(process, name), _folder,
                    Path.join(_folder, `${name}.txt`), end));
            }),
        ]);
    }

    /** Whether the system wrote its report about the crashed process of the number. */
    private HasReport(id: number | undefined): boolean {
        return this._source.CrashReports([]).some(({ Process: crashed }) => crashed === id);
    }

    /** Copies the reports of crashes that are there. */
    private async SaveCrashReports(users: readonly UserData[]): Promise<void> {
        await Promise.all(this._source.CrashReports(users).map(report => this.Try(report.File, () =>
            copyFile(report.File, Path.join(_folder, this.NameOf(report))))));
    }

    /**
     * The name of the copy of the report. It tells when the crashed process was none of the saved ones, and when the
     * report does not name it. One that was not saved is a program that a check crashed on purpose, or one of the saved
     * app that ended before the save.
     */
    private NameOf({ File: file, Process: id }: ICrashReport): string {
        const name = Path.basename(file);

        if (id === "Unknown") {
            return `Crash-of-unknown-process-${name}`;
        }

        return `${this._processes.has(id) ? "Crash" : "Crash-of-no-saved-process"}-${name}`;
    }

    /** Does the act, and notes why it failed. */
    private async Try(what: string, act: () => Promise<unknown>): Promise<void> {
        try {
            await act();
        } catch (error: unknown) {
            this._problems.push(`${what}: ${InWords(error)}`);
        }
    }
}