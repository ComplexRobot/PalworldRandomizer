import type { GameFileName } from "../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileName.js";

/** The files of the questions, by their names in the folder of the questions. */
export const FileNames = {
    Archive: "Archive.pak", Folder: "Folder.pak", Gone: "Gone.pak", KeptArchive: "Kept.pak", KeptMappings: "Kept.usmap",
    Kinds: "Kinds.pak", Locked: "Locked.pak", Mappings: "Mappings.usmap", NoCages: "NoCages.pak",
    OldMappings: "Old.usmap", Other: "Other.pak", Remove: "Remove.pak", Replace: "Replace.pak", Unseen: "Unseen.pak",
} as const;

/** The files that the user chose in an earlier session. */
export const KeptFileNames: Readonly<Record<GameFileName, string>> =
    { Archive: FileNames.KeptArchive, Mappings: FileNames.KeptMappings };

/** The files that no program changes, by what each of them is. */
export const GameFileKinds = {
    /** An archive that .NET loads. */
    Archive: [FileNames.Archive, FileNames.Gone, FileNames.KeptArchive],
    /** An archive that .NET loads, with every kind of character. */
    Kinds: [FileNames.Kinds],
    /** An archive that passes the test and that .NET cannot load. */
    NoCages: [FileNames.NoCages],
    /** A mapping file for these archives. */
    Mappings: [FileNames.Mappings, FileNames.KeptMappings],
    /** A mapping file from before an update of the game. */
    OldMappings: [FileNames.OldMappings],
} as const;

/** The files that are no game files. The system does not let the app read the last one. */
export const OtherFiles: readonly string[] =
    [FileNames.Other, FileNames.Replace, FileNames.Remove, FileNames.Unseen, FileNames.Locked];