import { copyFileSync, mkdirSync, mkdtempSync, rmSync, unlinkSync, utimesSync } from "node:fs";
import Path from "node:path";
import { MillisecondsPerSecond } from "../../../../PalworldRandomizer.DomRenderer/Renderer/MillisecondsPerSecond.ts";
import { DiskName } from "../../../../PalworldRandomizer.DomRenderer/UI/GameFiles/GameFileNames.ts";

/** The names of the two game files, under which the user finds them. */
export const Archive = DiskName("Archive");
export const Mappings = DiskName("Mappings");

/** How many seconds later than now a replaced file says it changed, so that the browser sees that in any case. */
const _laterSeconds = 10;

/** A folder of one test with game files, which the test can change and remove. */
export class GameFolder {
    /** The folder with every made-up file. */
    private readonly _source: string;

    /** The folder of the test. */
    private readonly _folder: string;

    /** Makes a folder in the parent, with the pair of made-up files that works. */
    public constructor(source: string, parent: string) {
        mkdirSync(parent, { recursive: true });
        this._source = source;
        this._folder = mkdtempSync(Path.join(parent, "game-files-"));
        this.Put("archive.pak", Archive);
        this.Put("mappings.usmap", Mappings);
    }

    /** The path of the folder. */
    public get Folder(): string {
        return this._folder;
    }

    /** The path of the file of the name. */
    public PathOf(name: string): string {
        return Path.join(this._folder, name);
    }

    /** Puts the made-up file into the folder under the name, in the place of the one before, and gives its path. */
    public Put(madeUp: string, name: string): string {
        const path = this.PathOf(name);
        mkdirSync(Path.dirname(path), { recursive: true });
        copyFileSync(Path.join(this._source, madeUp), path);
        const later = Date.now() / MillisecondsPerSecond + _laterSeconds;
        utimesSync(path, later, later);
        return path;
    }

    /** Removes the file of the name. */
    public Remove(name: string): void {
        unlinkSync(this.PathOf(name));
    }

    /** Removes the folder. */
    public Delete(): void {
        rmSync(this._folder, { recursive: true });
    }
}