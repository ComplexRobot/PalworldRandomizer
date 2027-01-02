import { readFileSync } from "node:fs";
import { homedir } from "node:os";
import Path from "node:path";
import type { ICommand } from "../driver/ICommand.ts";
import type { ICrashReport } from "../driver/ICrashReport.ts";
import type { IProcess } from "../driver/IProcess.ts";
import type { IStateSource } from "../driver/IStateSource.ts";
import { RecentFiles } from "../driver/RecentFiles.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import { RunTool } from "../driver/RunTool.ts";

/** A line of launchctl with the number of a running process of WebKit and its name. */
const _webKitLine = /^\s*([1-9]\d*)\s+\S+\s+(com\.apple\.WebKit\.[A-Za-z]+)/u;

/** The names of the reports that macOS writes of the crashed processes of the app. */
const _crashReport = /^(?:PalworldRandomizer|com\.apple\.WebKit).*\.ips$/u;

/** The number of the crashed process in such a report. */
const _crashedProcess = /"pid"\s*:\s*(\d+)/u;

/** The seconds in which sample looks at a process again and again. */
const _sampleTime = 1;

/** The number of the crashed process in the report of the file. */
function CrashedProcess(file: string): ICrashReport["Process"] {
    const [, id] = _crashedProcess.exec(readFileSync(file, "utf8")) ?? [];
    return id === undefined ? "Unknown" : Number(id);
}

/** Saves the stacks of the processes of the app on macOS as text. */
export class MacStateSource implements IStateSource {
    /** IStateSource. */
    public readonly Program: string;

    /** Takes the program of the app. */
    public constructor(program: string) {
        this.Program = program;
    }

    /** IStateSource. The system starts the processes of the web view, and names them as services of the app. */
    public async ProcessesOf(app: RunningApp): Promise<readonly IProcess[]> {
        const { Output: services } = RunTool("sudo", ["launchctl", "print", `pid/${String(app.Process.pid)}`]);
        const webKit = services.split("\n").map(line => _webKitLine.exec(line)).filter(found => found !== null);
        return [...await app.Family(), ...webKit.map(([, id, name]) => ({ Id: Number(id), Name: name ?? "" }))];
    }

    /** IStateSource. macOS lets root alone read another process. */
    public ProcessCommand({ Id: id }: IProcess): ICommand {
        return { Program: "sudo", Arguments: ["sample", String(id), String(_sampleTime)] };
    }

    /** IStateSource. macOS writes the reports into the folder of the user who runs the tests. */
    public CrashReports(): readonly ICrashReport[] {
        return RecentFiles(Path.join(homedir(), "Library", "Logs", "DiagnosticReports"), _crashReport).map(file =>
            ({ File: file, Process: CrashedProcess(file) }));
    }
}