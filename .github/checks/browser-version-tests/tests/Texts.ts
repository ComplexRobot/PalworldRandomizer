import { Archive, Mappings } from "../driver/GameFolder.ts";
import type { Toast } from "../driver/Toast.ts";
import { Words } from "../driver/Words.ts";

/** The version of the game in the made-up archive, and that in the archives of a later one. */
export const GameVersion = "1.2.3.4";
export const LaterVersion = "1.2.4.5";

/** The text of an error that a test makes the page meet, and the toast that shows it. */
export const MadeUpError = "The test makes the page meet this error.";
export const MadeUpToast: Toast = [Words("UnhandledErrorTitle"), MadeUpError];

/** What Setup says once the data of the version is loaded. */
export function Ready(version: string): string {
    return Words("FilesReadyText", version);
}

/** What Setup says about the mapping file while the archive did not pass. */
const _untested = Words("FileNotTestedText", Mappings);

/** What Setup says about the files in the states other than Ready. */
export const Status = {
    Asking: Words("FilesNeedPermissionText"),
    Waiting: Words("FilesWaitingText"),
    Testing: Words("FilesTestingText"),
    Loading: Words("FilesLoadingText"),
    Stopped: Words("FilesStoppedText"),
    LoadingFailed: Words("GameDataFailedText"),
    OldMappings: Words("MappingsOutOfDateText"),
    BrokenArchive: `${Words("ArchiveUnreadableText")}\n${_untested}`,
    BrokenMappings: `${Words("FilePassedText", Archive)}\n${Words("MappingsUnreadableText")}`,
    GoneArchive: `${Words("FileUnopenedText", Archive)}\n${_untested}`,
} as const;

/** The toast for a file that the user did not choose yet. */
function MissingFile(name: string): Toast {
    return [Words("FileEmptyTitle", name), Words("FileEmptyText", name)];
}

/** The toasts of a visit without files. */
export const MissingFiles: readonly Toast[] = [MissingFile(Archive), MissingFile(Mappings)];

/** The toast for files that did not pass, with what Setup says. */
export function RefusedFiles(status: string): Toast {
    return [Words("FilesRefusedTitle"), status];
}

/** The toast for another version of the game, with an advice as long as the files have not passed. */
export function NewVersion(version: string, hasPassed: boolean): Toast {
    return [Words("NewGameVersionTitle"),
        Words(hasPassed ? "TestedGameVersionText" : "NewGameVersionText", version)];
}

/** The toast for a .NET that did not start, with the text of the name about the reason. */
function MissingDotNet(name: string): Toast {
    return [Words("DotNetMissingTitle"), Words(name)];
}

/** The toasts with one text. */
export const Toasts = {
    Passed: [Words("FilesPassedTitle"), Words("NewFilesPassedText")],
    PassedAgain: [Words("FilesPassedTitle"), Words("FilesPassedText")],
    LoadingFailed: [Words("GameDataFailedTitle"), Status.LoadingFailed],
    OldMappings: [Words("MappingsOutOfDateTitle"), Status.OldMappings],
    Ended: [Words("ProgramFaultTitle"), Words("DotNetEndedText")],
    Late: [Words("DotNetLateTitle"), Words("DotNetLateText")],
    NotLoaded: MissingDotNet("DotNetNotLoadedText"),
    NoMemory: MissingDotNet("DotNetNoMemoryText"),
    NotStarted: MissingDotNet("DotNetNotStartedText"),
    FailedWorker: MissingDotNet("DotNetWorkerFailedText"),
    NotIsolated: MissingDotNet("DotNetNotIsolatedText"),
    Asking: [Words("FilePermissionTitle"), Words("FilePermissionText")],
    Blocked: [Words("DotNetBlockedTitle"), Words("DotNetBlockedText")],
    SmallWindow: [Words("SmallWindowTitle"), Words("SmallWindowText")],
} as const satisfies Readonly<Record<string, Toast>>;