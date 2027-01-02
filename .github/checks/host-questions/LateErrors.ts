import { setImmediate as NextTurn } from "node:timers/promises";
import { ErrorText } from "../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";

/** The errors that nothing in this program handles, such as that of a promise which rejects late. */
export class LateErrors {
    /** The errors since the last call of Take. */
    private readonly _errors: string[] = [];

    /** Keeps this program from its end at such an error, so that the report can name the start in which it came. */
    public constructor() {
        process.on("uncaughtException", error => {
            this._errors.push(`Nothing in the driver handled this error: ${ErrorText(error)}`);
        });
    }

    /** Gives the errors since the last call, once those of the present turn have come. */
    public async Take(): Promise<readonly string[]> {
        await NextTurn();
        return this._errors.splice(0);
    }
}