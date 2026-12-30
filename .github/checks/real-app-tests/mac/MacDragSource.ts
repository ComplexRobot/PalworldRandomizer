import { type ChildProcess, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { pathToFileURL } from "node:url";
import type { DraggedValue } from "../driver/DraggedValue.ts";
import type { IDragSource } from "../driver/IDragSource.ts";
import { LookFor } from "../driver/Waits.ts";

/** The program of native/Mac/DragSource.rs, whose window lies over that of the app under test and never takes its keys. */
export class MacDragSource implements IDragSource {
    /** The left side, the top and the size of the window. */
    private readonly _place: readonly [number, number, number];

    /** The program. */
    private readonly _process: ChildProcess;

    /** What the program told and nobody waited for yet. */
    private readonly _words = new Set<string>();

    /** Starts the program, whose window will show at the place. */
    public constructor(program: string, place: readonly [number, number, number]) {
        this._place = place;
        this._process = spawn(program, [], { stdio: ["pipe", "pipe", "inherit"] });

        if (this._process.stdout !== null) {
            createInterface(this._process.stdout).on("line", word => {
                this._words.add(word);
            });
        }
    }

    /** IDragSource. */
    public async Show(value: DraggedValue): Promise<readonly [number, number]> {
        const [left, top, size] = this._place;
        const offer = "File" in value ? `address ${pathToFileURL(value.File).href}` : `text ${value.Text}`;
        this._process.stdin?.write(`show ${this._place.join(" ")} ${offer}\n`);
        await this.Hear("ready");
        return [left + size / 2, top + size / 2];
    }

    /** IDragSource. macOS takes a drag over at once. */
    public WaitForDrag(): Promise<void> {
        return Promise.resolve();
    }

    /** IDragSource. */
    public async End(): Promise<void> {
        await this.Hear("ended");
        this._process.stdin?.write("hide\n");
    }

    /** Ends the program. */
    public Close(): void {
        this._process.kill();
    }

    /** Waits until the program tells the word. */
    private async Hear(word: string): Promise<void> {
        await LookFor(`the other window to tell "${word}"`, () => this._words.delete(word));
    }
}