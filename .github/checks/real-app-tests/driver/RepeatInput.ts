import type { App } from "./App.ts";
import { Limits } from "./Limits.ts";

/** The milliseconds after which input to a dialog counts as lost. */
const _answerLimit = 400;

/**
 * Sends the input to a dialog of the system until the test tells that it had its effect, and reports each repetition
 * with what was wrong. A dialog shows a moment before it takes keys, and no event tells when it does.
 */
export async function RepeatInput(app: App, what: string, send: () => Promise<void>, test: () => boolean,
    onRepeat: (problem: unknown) => void): Promise<void> {
    const end = performance.now() + Limits.Step;

    for (;;) {
        await send();

        try {
            await app.Window(what, test, _answerLimit);
            return;
        } catch (error: unknown) {
            if (performance.now() > end) {
                throw error;
            }

            onRepeat(error);
        }
    }
}