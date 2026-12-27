import type { GameFileName } from "../Host/GameFileName.js";

/** The game files, in the order in which Setup shows them. */
export const GameFileNames: readonly GameFileName[] = ["Archive", "Mappings"];

/** The name of each file on the disk. */
const _diskNames: Readonly<Record<GameFileName, string>> = {
    Archive: "Pal-Windows.pak",
    Mappings: "Mappings.usmap",
};

/** The name of the file on the disk, by which the texts call it in every language. */
export function DiskName(name: GameFileName): string {
    return _diskNames[name];
}

/** The ending of the name of the file on the disk, with its period. */
export function EndingOf(name: GameFileName): string {
    const diskName = DiskName(name);
    return diskName.slice(diskName.lastIndexOf("."));
}

/** Whether the text for the box of a file ends as the name of the file on the disk does, in any case. */
export function HasEnding(text: string, name: GameFileName): boolean {
    return text.toLowerCase().endsWith(EndingOf(name).toLowerCase());
}