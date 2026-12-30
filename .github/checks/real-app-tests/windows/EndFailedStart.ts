import { InWords } from "../driver/InWords.ts";
import { Limits } from "../driver/Limits.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import { Within } from "../driver/Waits.ts";

/** Ends an app whose start failed, which no check knows, and gives the error with what the app told. */
export async function EndFailedStart(app: RunningApp, error: unknown): Promise<Error> {
    app.Kill();
    const end = await Within(Limits.Load, "the end of the app", app.Ended).then(() => "", InWords);
    return new Error(`the start of the app: ${end}\n${app.History}`, { cause: error });
}