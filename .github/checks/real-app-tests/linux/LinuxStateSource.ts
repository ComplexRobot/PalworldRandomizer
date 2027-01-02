import { readdirSync } from "node:fs";
import Path from "node:path";
import type { ICommand } from "../driver/ICommand.ts";
import type { ICrashReport } from "../driver/ICrashReport.ts";
import type { IStateSource } from "../driver/IStateSource.ts";
import { RecentFiles } from "../driver/RecentFiles.ts";
import type { RunningApp } from "../driver/RunningApp.ts";

/** The folder in which the machines of GitHub have the debugger of LLVM, and its name there, which has the version. */
const _programs = "/usr/bin";
const _debugger = /^lldb-\d+$/u;

/**
 * The folder in which systemd keeps the memory of each crashed process, and the names of those of the app, with the
 * number of the process before the time.
 */
const _crashFolder = "/var/lib/systemd/coredump";
const _crashDump = /^core\.(?:Palworld|WebKit).*\.(\d+)\.\d+(?:\.[a-z]\w*)?$/u;

/** Saves the stacks of the processes of the app on Linux as text. */
export class LinuxStateSource implements IStateSource {
    /** IStateSource. */
    public readonly Program: string;

    /** Takes the program of the app. */
    public constructor(program: string) {
        this.Program = program;
    }

    /** IStateSource. */
    public ProcessesOf(app: RunningApp): Promise<readonly Readonly<{ Id: number; Name: string }>[]> {
        return app.Family();
    }

    /** IStateSource. Linux lets root alone read a process that the debugger did not start. */
    public ProcessCommand({ Id: id }: Readonly<{ Id: number; Name: string }>): ICommand {
        const name = readdirSync(_programs).filter(file => _debugger.test(file)).toSorted().at(-1) ?? "lldb";
        return { Program: "sudo", Arguments: [name, "--batch", "--attach-pid", String(id), "--one-line",
            "thread backtrace all"] };
    }

    /** IStateSource. */
    public CrashReports(): readonly ICrashReport[] {
        return RecentFiles(_crashFolder, _crashDump).map(file => ({ File: file,
            Process: Number(_crashDump.exec(Path.basename(file))?.[1]) }));
    }
}