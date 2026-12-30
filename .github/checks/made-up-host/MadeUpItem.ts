import type { IGameLists } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameLists.js";

/** What lies at a path of the made-up disk. Nothing lies at a path that the disk does not hold. */
export type MadeUpItem = {
    /** A folder. */
    readonly Kind: "Folder";
} | {
    /** A file that the system does not let the app read. */
    readonly Kind: "Locked";
} | {
    /** A file that is neither an archive nor a mapping file, or a damaged one. */
    readonly Kind: "Other";
} | {
    /** An archive of the game that .NET can read. */
    readonly Kind: "Archive";

    /** The version of the game in it. */
    readonly GameVersion: string;

    /** What .NET loads from it, or null when the loading fails. */
    readonly Game: IGameLists | null;

    /** The pictures that .NET saves during the loading, by their names. */
    readonly Icons: Readonly<Record<string, Blob>>;
} | {
    /** A mapping file that .NET can read. */
    readonly Kind: "Mappings";

    /** Whether it lacks what the archive needs, as after an update of the game. */
    readonly IsOld: boolean;
};

/** An item that a program can open and read. */
type ReadableItem = Exclude<MadeUpItem, { readonly Kind: "Folder" | "Locked" }>;

/** Whether the item is a file that the system lets the app read. */
export function IsReadable(item: MadeUpItem | null): item is ReadableItem {
    return item !== null && item.Kind !== "Folder" && item.Kind !== "Locked";
}