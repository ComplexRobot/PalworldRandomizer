import { type ChildProcess, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { pathToFileURL } from "node:url";
import type { DraggedValue } from "../driver/DraggedValue.ts";
import type { IDragSource } from "../driver/IDragSource.ts";
import { Limits } from "../driver/Limits.ts";
import { LookFor } from "../driver/Waits.ts";

/** The place of the window beside that of the app, which xfwm4 and Mutter open in the middle of the screen. */
const _place = { Left: 1165, Top: 660, Size: 100 } as const;

/** The program of native/Linux/DragSource.rs, whose window the driver drags from. */
export class LinuxDragSource implements IDragSource {
    /** The program. */
    private readonly _process: ChildProcess;

    /** What the program told and nobody waited for yet. */
    private readonly _words = new Set<string>();

    /** Whether Mutter manages the windows. xfwm4 has no part in a drag. */
    private readonly _isUnderMutter: boolean;

    /** Starts the program on the screen of the environment. */
    public constructor(program: string, environment: Readonly<NodeJS.ProcessEnv>, isUnderMutter: boolean) {
        this._isUnderMutter = isUnderMutter;
        this._process = spawn(program, [], { env: environment, stdio: ["pipe", "pipe", "inherit"] });

        if (this._process.stdout !== null) {
            createInterface(this._process.stdout).on("line", word => {
                this._words.add(word);
            });
        }
    }

    /** IDragSource. */
    public async Show(value: DraggedValue): Promise<readonly [number, number]> {
        const { Left: left, Top: top, Size: size } = _place;
        const offer = "File" in value ? `address ${pathToFileURL(value.File).href}` : `text ${value.Text}`;
        this._process.stdin?.write(`show ${[left, top, size].join(" ")} ${offer}\n`);
        await this.Hear("ready");
        return [left + size / 2, top + size / 2];
    }

    /** IDragSource. */
    public async WaitForDrag(): Promise<void> {
        if (this._isUnderMutter) {
            await this.Hear("taken-over");
        }
    }

    /** IDragSource. */
    public async End(): Promise<void> {
        await this.Hear("ended");
        this._process.stdin?.write("hide\n");
        await this.Hear("hidden");
    }

    /** Ends the program. */
    public Close(): void {
        this._process.kill();
    }

    /** Waits until the program tells the word. */
    private async Hear(word: string): Promise<void> {
        await LookFor(`the other window to tell "${word}"`, () => this._words.delete(word), () => "", Limits.Step);
    }
}