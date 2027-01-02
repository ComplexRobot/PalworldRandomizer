import Path from "node:path";
import type { ICommand } from "../driver/ICommand.ts";
import type { ICrashReport } from "../driver/ICrashReport.ts";
import type { IStateSource } from "../driver/IStateSource.ts";
import { RecentFiles } from "../driver/RecentFiles.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import type { UserData } from "../driver/UserData.ts";
import { BrowserFolders } from "./BrowserFolders.ts";

/** The end of the name of a process that runs a page, as WebView2 calls it. */
const _page = " renderer";

/** The word that has the helper add the memory of the process to a dump, as native/Program.rs knows it. */
const _withMemory = "memory";

/**
 * The names of the dumps that Windows writes of the crashed processes of the app, which end in the number of the
 * process, in the folder that tools.sh set.
 */
const _crashDump = /^PalworldRandomizer\..*\.(\d+)\.dmp$/u;
const _crashFolder = "crash-dumps";

/** The name of each file about a crash that WebView2 wrote. */
const _webViewReport = /./u;

/** Saves the processes of the app on Windows as dumps, which a debugger opens. */
export class WindowsStateSource implements IStateSource {
    /** IStateSource. */
    public readonly Program: string;

    /** The program of native/Windows, which also writes dumps. */
    private readonly _helper: string;

    /** Takes the program of the app and the helper. */
    public constructor(program: string, helper: string) {
        this.Program = program;
        this._helper = helper;
    }

    /** IStateSource. */
    public ProcessesOf(app: RunningApp): Promise<readonly Readonly<{ Id: number; Name: string }>[]> {
        return app.Family();
    }

    /**
     * IStateSource. A dump holds the stacks and times of all threads. That of a page also holds the memory that is its
     * own, because the names of its functions stand only there, and not the code of WebView2, which would be ten times
     * as large. The debugger of the Windows SDK can take more than 30 seconds for its first start on a busy machine.
     */
    public ProcessCommand({ Id: id, Name: name }: Readonly<{ Id: number; Name: string }>, label: string): ICommand {
        const words = name.endsWith(_page) ? [_withMemory] : [];
        return { Program: this._helper, Arguments: [`${label}.dmp`, String(id), ...words] };
    }

    /** IStateSource. WebView2 writes the dumps of its own processes into the folder of the user. */
    public CrashReports(users: readonly UserData[]): readonly ICrashReport[] {
        const dumps = RecentFiles(Path.join(Path.dirname(this._helper), _crashFolder), _crashDump).map(file =>
            ({ File: file, Process: Number(_crashDump.exec(Path.basename(file))?.[1]) }));
        return [...dumps, ...users.flatMap(BrowserFolders).flatMap(folder =>
            RecentFiles(Path.join(folder, "Crashpad", "reports"), _webViewReport)).map(file =>
            ({ File: file, Process: null }))];
    }
}