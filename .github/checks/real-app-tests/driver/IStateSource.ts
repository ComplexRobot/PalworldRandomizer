import type { ICommand } from "./ICommand.ts";
import type { ICrashReport } from "./ICrashReport.ts";
import type { RunningApp } from "./RunningApp.ts";
import type { UserData } from "./UserData.ts";

/** How each system saves what an app does and what its crashed processes left. */
export interface IStateSource {
    /** The program of the app, whose exact build a debugger needs. */
    readonly Program: string;

    /** The processes that belong to the app, without its own one. They can be listed while the app hangs. */
    ProcessesOf(app: RunningApp): Promise<readonly Readonly<{ Id: number; Name: string }>[]>;

    /**
     * What saves the stacks of all threads of the process, which then runs on. It writes them to its output, or into a
     * file in its folder whose name starts with the label.
     */
    ProcessCommand(process: Readonly<{ Id: number; Name: string }>, label: string): ICommand;

    /** What the system and the web views of the users wrote about crashed processes since the tests began. */
    CrashReports(users: readonly UserData[]): readonly ICrashReport[];
}