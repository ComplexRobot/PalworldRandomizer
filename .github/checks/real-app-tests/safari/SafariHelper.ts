import { type ChildProcess, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { Within } from "../../host-questions/Within.ts";
import type { IJsonReader } from "../driver/IJsonReader.ts";
import type { InputStep } from "../driver/InputStep.ts";
import { Limits } from "../driver/Limits.ts";
import { OpenOrders } from "../driver/OpenOrders.ts";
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

    /** The orders that are not done. */
    private readonly _orders = new OpenOrders();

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
            this._orders.End(new Error(`The program beside Safari ended with ${String(code ?? signal)}.`));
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
    private async Order(kind: string, rest: string): Promise<void> {
        const done = this._orders.Add(number => {
            this._process.stdin?.write(`${kind} ${String(number)} ${rest}\n`);
        });
        await Within(`the order ${kind} to the program beside Safari`, done, Limits.Load);
    }

    /** Takes a line of the program. */
    private Take(text: string): void {
        const reader: IJsonReader<IHelperLine> = JSON;
        const { Id: id, Error: error, Dialog: dialog = null } = reader.parse(text);

        if (id === undefined) {
            this._onDialog(dialog);
        } else {
            const failure = error === undefined ? {} : { Error: `The program beside Safari failed: ${error}` };
            this._orders.Take({ Id: id, ...failure });
        }
    }
}