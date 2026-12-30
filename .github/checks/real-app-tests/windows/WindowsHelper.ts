import { type ChildProcess, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import type { IDragSource } from "../driver/IDragSource.ts";
import type { IJsonReader } from "../driver/IJsonReader.ts";
import { LookFor } from "../driver/Waits.ts";
import { HasNoReader } from "./HasNoReader.ts";

/** A line of the helper that belongs to no app: the word of the window of the drags, or the answer to an order. */
interface IHelperLine {
    /** The word. */
    readonly Source?: string;

    /** The number of the order. */
    readonly Id?: number;

    /** The answer. */
    readonly Value?: string;

    /** Why the order failed. */
    readonly Error?: string;
}

/** The place of the window of the drags, in the corner that the window of the app leaves free. */
const _place = { Left: 1, Top: 1, Size: 60 } as const;

/** The number of an order whose answer nobody reads. */
const _unread = "0";

/**
 * The program of native/Windows/Helper.rs without an app: the window from which the driver drags, and changes of the
 * whole machine.
 */
export class WindowsHelper implements IDragSource {
    /** The program. */
    private readonly _process: ChildProcess;

    /** What the window told and nobody waited for yet. */
    private readonly _words = new Set<string>();

    /** The answers so far, by the numbers of their orders. */
    private readonly _answers = new Map<number, IHelperLine>();

    /** The number of the last order. */
    private _number = 0;

    /** Starts the program. */
    public constructor(program: string) {
        this._process = spawn(program, [], { stdio: ["pipe", "pipe", "inherit"] });

        this._process.stdin?.on("error", HasNoReader);

        if (this._process.stdout !== null) {
            createInterface(this._process.stdout).on("line", text => {
                this.Take(text);
            });
        }
    }

    /** Sends the order, and gives its answer. */
    public async Order(kind: string, rest: string): Promise<string> {
        const number = ++this._number;
        this._process.stdin?.write(`${kind} ${String(number)} ${rest}\n`);
        const line = await LookFor(`the answer to ${kind} ${rest}`, () => this._answers.get(number) ?? this.EndLine());

        if (line.Error !== undefined) {
            throw new Error(line.Error);
        }

        return line.Value ?? "";
    }

    /** IDragSource. */
    public async Show(value: Parameters<IDragSource["Show"]>[0]): Promise<readonly [number, number]> {
        const { Left: left, Top: top, Size: size } = _place;
        const offer = "File" in value ? `file ${value.File}` : `text ${value.Text}`;
        this._process.stdin?.write(`D ${_unread} ${[left, top, size].join(" ")} ${offer}\n`);
        await this.Hear("ready");
        return [left + size / 2, top + size / 2];
    }

    /** IDragSource. Windows leaves the drag to the program under the pointer, wherever that is. */
    public WaitForDrag(): Promise<void> {
        return Promise.resolve();
    }

    /** IDragSource. */
    public async End(): Promise<void> {
        await this.Hear("ended");
        this._process.stdin?.write(`D ${_unread} 0 0 0 text none\n`);
        await this.Hear("hidden");
    }

    /** Ends the program. */
    public Close(): void {
        this._process.kill();
    }

    /** Takes a line of the program. */
    private Take(text: string): void {
        const reader: IJsonReader<IHelperLine> = JSON;
        const line = reader.parse(text);

        if (line.Source !== undefined) {
            this._words.add(line.Source);
        } else if (line.Id !== undefined) {
            this._answers.set(line.Id, line);
        }
    }

    /** The answer in place of one that cannot come because the program ended, or null while it runs. */
    private EndLine(): IHelperLine | null {
        const { exitCode: code, signalCode: signal } = this._process;
        return code === null && signal === null ? null
            : { Error: `The helper of the machine ended with ${String(code ?? signal)}.` };
    }

    /** Waits until the window tells the word. */
    private async Hear(word: string): Promise<void> {
        await LookFor(`the other window to tell "${word}"`, () => this._words.delete(word));
    }
}