import { execFileSync, spawnSync } from "node:child_process";
import { closeSync, openSync, rmSync, writeSync } from "node:fs";
import { userInfo } from "node:os";
import Path from "node:path";

/** The size of the disk, which holds every settings file of the questions. */
const _size = "256k";

/** The file that fills the disk. */
const _filler = "Filler";

/** The number of bytes of one write into that file, which is the size of a block of the disk. */
const _blockSize = 4096;

/** The code of the error of a full disk. */
const _full = "ENOSPC";

/** A disk in the memory of Linux in the place of a folder, which can be full. */
export class SmallDisk {
    /** The folder. */
    private readonly _folder: string;

    /** Mounts the disk at the folder, which has to be there, in the place of one that a crashed driver left. */
    public constructor(folder: string) {
        this._folder = folder;

        while (spawnSync("mountpoint", ["-q", folder]).status === 0) {
            this.Unmount();
        }

        execFileSync("sudo", ["mount", "-t", "tmpfs", "-o", `size=${_size},mode=700,uid=${String(userInfo().uid)}`,
            "tmpfs", folder]);
    }

    /** Fills the disk to its last block. */
    public Fill(): void {
        const block = Buffer.alloc(_blockSize, "x");
        const file = openSync(Path.join(this._folder, _filler), "w");

        try {
            for (;;) {
                writeSync(file, block);
            }
        } catch (error: unknown) {
            if (!(error instanceof Error && "code" in error && error.code === _full)) {
                throw error;
            }
        } finally {
            closeSync(file);
        }
    }

    /** Makes room again. */
    public Clear(): void {
        rmSync(Path.join(this._folder, _filler), { force: true });
    }

    /** Takes the disk out of the folder. */
    public Unmount(): void {
        execFileSync("sudo", ["umount", "--lazy", this._folder]);
    }
}