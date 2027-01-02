import { FileNames } from "./QuestionFileNames.ts";

/** The game files that each start finds, each kind with the names of its files. A question has one removed. */
export const FilesByKind = [
    // An archive that .NET loads.
    ["Archive", [FileNames.Archive, FileNames.Gone, FileNames.KeptArchive]],
    // An archive that .NET loads, with every kind of character.
    ["Kinds", [FileNames.Kinds]],
    // An archive that passes the test and that .NET cannot load.
    ["NoCages", [FileNames.NoCages]],
    // A mapping file for these archives.
    ["Mappings", [FileNames.Mappings, FileNames.KeptMappings]],
    // A mapping file from before an update of the game.
    ["OldMappings", [FileNames.OldMappings]],
] as const;

/** What a game file of the questions is. */
export type GameFileKind = (typeof FilesByKind)[number][0];