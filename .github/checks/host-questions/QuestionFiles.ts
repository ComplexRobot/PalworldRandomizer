import { execFileSync } from "node:child_process";
import { chmodSync, copyFileSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { QuestionFolder } from "./Deed.ts";
import { GameFileScript, QuestionFolderPath } from "./Paths.ts";
import { RemoveFolder } from "./RemoveFolder.ts";

/** The files of made_up_game_files.py that the questions use, by the names that the questions give them. */
const _gameFiles: Readonly<Record<string, string>> = {
    "Archive.pak": "archive.pak",
    "Gone.pak": "archive.pak",
    "Kept.pak": "archive.pak",
    "Kept.usmap": "mappings.usmap",
    "NoCages.pak": "archive_without_cages.pak",
    "Mappings.usmap": "mappings.usmap",
    "Old.usmap": "mappings_old.usmap",
};

/** The files that are no game files. */
const _otherFiles: readonly string[] = ["Other.pak", "Replace.pak", "Remove.pak", "Unseen.pak", "Locked.pak"];

/** The file that the system does not let the app read. */
const _lockedFile = "Locked.pak";

/** The group of all users of Windows, by the number that does not depend on the language. */
const _everyone = "*S-1-1-0";

/** Has the system refuse the rights, in the letters of icacls, to everyone on Windows, or set the mode elsewhere. */
export function Refuse(path: string, rights: string, mode: number): void {
    if (process.platform === "win32") {
        execFileSync("icacls", [path, "/deny", `${_everyone}:(${rights})`], { stdio: "ignore" });
    } else {
        chmodSync(path, mode);
    }
}

/** Takes back what Refuse did. */
export function Allow(path: string, mode: number): void {
    if (process.platform === "win32") {
        execFileSync("icacls", [path, "/remove:d", _everyone], { stdio: "ignore" });
    } else {
        chmodSync(path, mode);
    }
}

/** The files of the questions, which the deeds of the user and of other programs change. */
export class QuestionFiles {
    /** The folder of the files. */
    public readonly Folder = Path.join(QuestionFolderPath, "files");

    /** The folder with the made-up game files. */
    private readonly _source = Path.join(QuestionFolderPath, "game-files");

    /** Writes the files that no deed changes. The tests run one Python for all rounds, because its start takes long. */
    public constructor(python: string) {
        execFileSync(python, ["-B", GameFileScript, this._source], { stdio: "inherit" });
        RemoveFolder(this.Folder);
        mkdirSync(Path.join(this.Folder, QuestionFolder), { recursive: true });
        Object.entries(_gameFiles).forEach(([name, source]) => {
            copyFileSync(Path.join(this._source, source), this.PathOf(name));
        });
        _otherFiles.forEach(name => {
            this.Replace(name);
        });
        Refuse(this.PathOf(_lockedFile), "R", 0);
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
        Allow(this.PathOf(_lockedFile), 0o600);
    }

    /** Brings back what the deeds of a round changed. */
    public Restore(): void {
        copyFileSync(this.PathOf("Archive.pak"), this.PathOf("Gone.pak"));
        ["Remove.pak", "Unseen.pak"].forEach(name => {
            this.Replace(name);
        });
    }
}