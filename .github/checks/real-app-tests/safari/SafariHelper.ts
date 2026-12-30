import { type ChildProcess, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import type { IJsonReader } from "../driver/IJsonReader.ts";
import type { InputStep } from "../driver/InputStep.ts";
import { OrderOfStep } from "../driver/OrderOfStep.ts";
import { MacKeyCode } from "../mac/MacKeyCode.ts";
import type { ISafariDialog } from "./ISafariDialog.ts";

/** A line of the helper: what the watched dialog shows now, or the end of the order with the number. */
interface IHelperLine {
    /** The dialog, or null when none is open. */
    readonly Dialog?: ISafariDialog | null;

    /** The number of the order. */
    readonly Id?: number;

    /** Why the order failed. */
    readonly Error?: string;
}

/** The program of native/Mac/SafariHelper.rs. */
export class SafariHelper {
    /** The program. */
    private readonly _process: ChildProcess;

    /** Takes each change of the watched dialog. */
    private readonly _onDialog: (dialog: ISafariDialog | null) => void;

    /** The orders that are not done, by their numbers. */
    private readonly _open = new Map<number, PromiseWithResolvers<undefined>>();

    /** How the program ended, or null while it runs. */
    private _end: string | null = null;

    /** The number of the last order. */
    private _number = 0;

    /** Starts the program for the Safari of the process. */
    public constructor(program: string, safari: number, onDialog: (dialog: ISafariDialog | null) => void) {
        this._onDialog = onDialog;
        this._process = spawn(program, [String(safari)], { stdio: ["pipe", "pipe", "inherit"] });

        if (this._process.stdout !== null) {
            createInterface(this._process.stdout).on("line", line => {
                this.Take(line);
            });
        }

        // A program that ends breaks the last order off, which learns that from the end itself.
        this._process.stdin?.on("error", () => null);
        this._process.once("exit", (code, signal) => {
            this._end = `The program beside Safari ended with ${String(code ?? signal)}.`;
            this._open.forEach(order => {
                order.reject(new Error(this._end ?? ""));
            });
            this._open.clear();
        });
    }

    /** Sends the steps as input. */
    public Input(steps: readonly InputStep[]): Promise<void> {
        return this.Order("I", steps.map(step => OrderOfStep(step, MacKeyCode)).join(" "));
    }

    /** Gives the window in front the place, as its left, top, width and height. */
    public Place(place: readonly [number, number, number, number]): Promise<void> {
        return this.Order("W", place.join(" "));
    }

    /** Watches the dialog from now on, or no longer. */
    public WatchDialog(isWatched: boolean): Promise<void> {
        return this.Order("D", isWatched ? "1" : "0");
    }

    /** Ends the program. */
    public Close(): void {
        this._process.kill();
    }

    /** Sends the order of the letter, and returns once it is done. Fails when the program cannot do it or ends. */
    private Order(kind: string, rest: string): Promise<void> {
        if (this._end !== null) {
            return Promise.reject(new Error(this._end));
        }

        const number = ++this._number;
        const order = Promise.withResolvers<undefined>();
        this._open.set(number, order);
        this._process.stdin?.write(`${kind} ${String(number)} ${rest}\n`);
        return order.promise;
    }

    /** Takes a line of the program. */
    private Take(text: string): void {
        const reader: IJsonReader<IHelperLine> = JSON;
        const line = reader.parse(text);

        if (line.Id === undefined) {
            this._onDialog(line.Dialog ?? null);
            return;
        }

        const order = this._open.get(line.Id);
        this._open.delete(line.Id);

        if (line.Error === undefined) {
            order?.resolve(undefined);
        } else {
            order?.reject(new Error(`The program beside Safari failed: ${line.Error}`));
        }
    }
}