import type { App } from "./App.ts";
import type { IRepeatedInput } from "./IRepeatedInput.ts";
import type { ISystem } from "./ISystem.ts";
import { LateError } from "./LateError.ts";
import { Limits } from "./Limits.ts";

/**
 * Sends the input until it had its effect, and reports each repetition with what was wrong. A dialog shows a moment
 * before it takes keys, and no event tells when it does. Only an effect that is late counts as lost input.
 */
export async function RepeatInput(app: App<ISystem>, input: IRepeatedInput,
    onRepeat: (problem: unknown) => void): Promise<void> {
    const end = performance.now() + Limits.Step;

    for (;;) {
        await input.Send();

        try {
            await app.Window(input.What, () => input.HasWorked(), input.Limit);
            return;
        } catch (error: unknown) {
            if (!(error instanceof LateError) || performance.now() > end) {
                throw error;
            }

            onRepeat(error);
        }
    }
}