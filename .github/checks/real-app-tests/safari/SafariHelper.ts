import { type ChildProcess, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import {
    FieldsOf, IsTextOrNull, ValueOf,
} from "../../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import { Within } from "../../host-questions/Within.ts";
import type { InputStep } from "../driver/InputStep.ts";
import { Limits } from "../driver/Limits.ts";
import { OpenOrders } from "../driver/OpenOrders.ts";
import { OrderOfStep } from "../driver/OrderOfStep.ts";
import { ReadAnswer } from "../driver/ReadAnswer.ts";
import { IsYesOrNo } from "../driver/ReadWindowState.ts";
import { MacKeyCode } from "../mac/MacKeyCode.ts";
import type { ISafariDialog } from "./ISafariDialog.ts";
import { SafariOrder } from "./SafariOrder.ts";

/** The dialog in the value, or null when none is open. Throws for one with a missing or a wrong field. */
function ReadDialog(value: unknown): ISafariDialog | null {
    if (value === null) {
        return null;
    }

    const fields = FieldsOf(value);
    return { HasPathBox: ValueOf(fields, "HasPathBox", IsYesOrNo), IsReady: ValueOf(fields, "IsReady", IsYesOrNo),
        File: ValueOf(fields, "File", IsTextOrNull) };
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
        return this.Order(SafariOrder.SendInput, steps.map(step => OrderOfStep(step, MacKeyCode)).join(" "));
    }

    /** Gives the window in front the place, as its left, top, width and height. */
    public Place(place: readonly [number, number, number, number]): Promise<void> {
        return this.Order(SafariOrder.PlaceWindow, place.join(" "));
    }

    /** Watches the dialog from now on, or no longer. */
    public WatchDialog(isWatched: boolean): Promise<void> {
        return this.Order(SafariOrder.WatchDialog, isWatched ? "1" : "0");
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

    /**
     * Takes a line of the program: what the watched dialog shows now, or the answer to an order. Throws for one with a
     * missing or a wrong field.
     */
    private Take(text: string): void {
        const line: unknown = JSON.parse(text);
        const fields = FieldsOf(line);

        if ("Dialog" in fields) {
            this._onDialog(ReadDialog(fields.Dialog));
            return;
        }

        const { Error: error, ...answer } = ReadAnswer(fields);
        const failure = error === undefined ? {} : { Error: `The program beside Safari failed: ${error}` };
        this._orders.Take({ ...answer, ...failure });
    }
}