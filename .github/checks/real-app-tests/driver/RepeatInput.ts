import type { App } from "./App.ts";
import { Limits } from "./Limits.ts";

/** The milliseconds after which input to a dialog counts as lost. */
const _answerLimit = 400;

/**
 * Sends the input to a dialog of the system until the test tells that it had its effect, and gives the number of
 * repetitions. A dialog shows a moment before it takes keys, and no event tells when it does.
 */
export async function RepeatInput(app: App, what: string, send: () => Promise<void>,
    test: () => boolean): Promise<number> {
    const end = performance.now() + Limits.Step;
    let count = 0;

    for (;;) {
        await send();

        try {
            await app.Window(what, test, _answerLimit);
            return count;
        } catch (error: unknown) {
            if (performance.now() > end) {
                throw new Error(`${what}: not after the input came ${String(count + 1)} times`, { cause: error });
            }
        }

        count++;
    }
}