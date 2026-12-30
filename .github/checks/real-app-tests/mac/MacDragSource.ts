import { type ChildProcess, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { pathToFileURL } from "node:url";
import type { DraggedValue } from "../driver/DraggedValue.ts";
import type { IDragSource } from "../driver/IDragSource.ts";
import { LookFor } from "../driver/Waits.ts";

/** The program while it runs. */
interface IRunningSource {
    /** The process. */
    readonly Process: ChildProcess;

    /** What the program told and nobody waited for yet. */
    readonly Words: Set<string>;
}

/** Starts the program and listens to it. */
function StartSource(program: string): IRunningSource {
    const source = { Process: spawn(program, [], { stdio: ["pipe", "pipe", "inherit"] }), Words: new Set<string>() };
    createInterface(source.Process.stdout).on("line", word => {
        source.Words.add(word);
    });
    return source;
}

/** The program of native/Mac/DragSource.rs, whose window lies over that of the app and never takes its keys. */
export class MacDragSource implements IDragSource {
    /** The left side, the top and the size of the window. */
    private readonly _place: readonly [number, number, number];

    /** The path of the program. */
    private readonly _program: string;

    /** The program and what it told and nobody waited for yet. */
    private _running: IRunningSource;

    /** Starts the program, whose window will show at the place. */
    public constructor(program: string, place: readonly [number, number, number]) {
        this._program = program;
        this._place = place;
        this._running = StartSource(program);
    }

    /** Starts the program anew. A drag that failed halfway can leave its window open and the word of its end behind. */
    public Renew(): void {
        this.Close();
        this._running = StartSource(this._program);
    }

    /** IDragSource. Offers a text that is an address as a browser offers a link, which a web view opens. */
    public async Show(value: DraggedValue): Promise<readonly [number, number]> {
        const [left, top, size] = this._place;
        const content = "File" in value ? pathToFileURL(value.File).href : value.Text;
        const offer = `${URL.canParse(content) ? "address" : "text"} ${content}`;
        this._running.Process.stdin?.write(`show ${this._place.join(" ")} ${offer}\n`);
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
        this._running.Process.stdin?.write("hide\n");
        await this.Hear("hidden");
    }

    /** Ends the program. */
    public Close(): void {
        this._running.Process.kill();
    }

    /** Waits until the program tells the word. */
    private async Hear(word: string): Promise<void> {
        await LookFor(`the other window to tell "${word}"`, () => this._running.Words.delete(word));
    }
}