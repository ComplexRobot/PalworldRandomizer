import { spawnSync } from "node:child_process";
import { closeSync, openSync, rmSync, writeSync } from "node:fs";
import { userInfo } from "node:os";
import Path from "node:path";
import { HasCode } from "../real-app-tests/driver/HasCode.ts";
import { CommandLimit, OutputOf } from "./OutputOf.ts";

/** The size of the disk, which holds every settings file of the questions. */
const _size = "256k";

/** The file that fills the disk. */
const _filler = "Filler";

/** The number of bytes of one write into that file, which is the size of a block of the disk. */
const _blockSize = 4096;

/** The code of the error of a full disk. */
const _full = "ENOSPC";

/** What ends a command of root after 5 seconds. Node cannot, because it runs as another user. */
const _limited: readonly string[] = ["timeout", "--kill-after=1", "5"];

/** Whether a disk is mounted at the folder. */
function IsMounted(folder: string): boolean {
    const { error, status } = spawnSync("mountpoint", ["-q", folder], { timeout: CommandLimit, killSignal: "SIGKILL" });

    if (error !== undefined) {
        throw error;
    }

    return status === 0;
}

/** A disk in the memory of Linux in the place of a folder, which can be full. */
export class SmallDisk {
    /** The folder. */
    private readonly _folder: string;

    /** Mounts the disk at the folder, which has to be there, in the place of one that a crashed driver left. */
    public constructor(folder: string) {
        this._folder = folder;

        this.Unmount();
        OutputOf("sudo", [..._limited, "mount", "-t", "tmpfs", "-o",
            `size=${_size},mode=700,uid=${String(userInfo().uid)}`, "tmpfs", folder]);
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
            if (!HasCode(error, _full)) {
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

    /** Takes each disk out of the folder, if one is still there. */
    public Unmount(): void {
        while (IsMounted(this._folder)) {
            OutputOf("sudo", [..._limited, "umount", "--lazy", this._folder]);
        }
    }
}