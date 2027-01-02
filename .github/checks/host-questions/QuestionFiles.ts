import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { GameFileScript, WorkFolder } from "./Paths.ts";
import { FileNames, GameFileKinds, OtherFiles } from "./QuestionFileNames.ts";
import { RemoveFolder } from "./RemoveFolder.ts";
import { Allow, FileMode, Refuse } from "./SystemRights.ts";

/** The file of made_up_game_files.py for each kind of game file. */
const _sources: Readonly<Record<keyof typeof GameFileKinds, string>> = {
    Archive: "archive.pak",
    Kinds: "archive_kinds.pak",
    NoCages: "archive_without_cages.pak",
    Mappings: "mappings.usmap",
    OldMappings: "mappings_old.usmap",
};

/** The files of the questions, which the deeds of the user and of other programs change. */
export class QuestionFiles {
    /** The folder of the files. */
    public readonly Folder = Path.join(WorkFolder, "files");

    /** Has Python write the made-up game files, copies those of the questions and writes the other files. */
    public constructor(python: string) {
        const written = Path.join(WorkFolder, "game-files");
        execFileSync(python, ["-B", GameFileScript, written], { stdio: "inherit" });
        RemoveFolder(this.Folder);
        mkdirSync(this.PathOf(FileNames.Folder), { recursive: true });
        (["Archive", "Kinds", "NoCages", "Mappings", "OldMappings"] as const).forEach(kind => {
            GameFileKinds[kind].forEach(name => {
                copyFileSync(Path.join(written, _sources[kind]), this.PathOf(name));
            });
        });
        OtherFiles.forEach(name => {
            this.Replace(name);
        });
        Refuse(this.PathOf(FileNames.Locked), "R", 0);
    }

    /** The path of the file. */
    public PathOf(name: string): string {
        return Path.join(this.Folder, name);
    }

    /** Writes something into the file that differs from what it held before. */
    public Replace(name: string): void {
        writeFileSync(this.PathOf(name), `This is no game file. ${String(performance.now())}`);
    }

    /** Removes the file. */
    public Remove(name: string): void {
        rmSync(this.PathOf(name));
    }

    /** Lets the system read each file again, so that later steps can work with the folder. */
    public Unlock(): void {
        Allow(this.PathOf(FileNames.Locked), FileMode);
    }

    /** Brings back each file that the deeds of a start removed. */
    public Restore(): void {
        copyFileSync(this.PathOf(FileNames.Archive), this.PathOf(FileNames.Gone));
        [FileNames.Remove, FileNames.Unseen].forEach(name => {
            this.Replace(name);
        });
    }
}