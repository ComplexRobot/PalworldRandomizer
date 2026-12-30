import type { IWindowControls } from "./IWindowControls.ts";
import type { IWindowState } from "./IWindowState.ts";
import { ProbeOrder } from "./ProbeOrder.ts";

/** Hands an order of the letter with the text after it to the probe. */
type SendOrder = (kind: string, rest: string) => Promise<string>;

/** The orders of the probes of Windows and Linux for the dialogs, the messages and the window. */
export class WindowControls implements IWindowControls {
    /** Sends an order. */
    private readonly _order: SendOrder;

    /** Gives the state that the probe told last. */
    private readonly _state: () => IWindowState;

    /** Sends the orders with the function. */
    public constructor(order: SendOrder, state: () => IWindowState) {
        this._order = order;
        this._state = state;
    }

    /** IWindowControls. */
    public async Select(path: string): Promise<void> {
        await this._order(ProbeOrder.SelectFile, `${path}\n`);
    }

    /** IWindowControls. */
    public async ChooseType(name: string): Promise<void> {
        await this._order(ProbeOrder.ChooseType, `${name}\n`);
    }

    /** IWindowControls. */
    public async ClickMessageButton(label: string): Promise<void> {
        const labels = this._state().Dialogs.flatMap(dialog => dialog.Buttons);
        // A mark stands before the letter that the keyboard takes, another one on Linux than on Windows.
        const found = labels.find(shown => shown.replaceAll(/[_&]/gu, "") === label);

        if (found === undefined) {
            throw new Error(`No open message has the button ${label}. It has ${JSON.stringify(labels)}.`);
        }

        await this._order(ProbeOrder.ClickButton, `${found}\n`);
    }

    /** IWindowControls. */
    public async Minimize(): Promise<void> {
        await this._order(ProbeOrder.Minimize, "\n");
    }

    /** IWindowControls. */
    public async Restore(): Promise<void> {
        await this._order(ProbeOrder.Restore, "\n");
    }
}