import { Within } from "../../host-questions/Within.ts";
import type { IAppStart } from "../driver/IAppStart.ts";
import { InWords } from "../driver/InWords.ts";
import { Limits } from "../driver/Limits.ts";
import type { RunningApp } from "../driver/RunningApp.ts";

/** Ends an app whose start failed, which no check knows, and gives the error with what the app told. */
export async function EndFailedStart(app: RunningApp, start: IAppStart, error: unknown): Promise<Error> {
    await start.SaveFailed(app);
    app.Kill();
    const end = await Within("the end of the app", app.Ended, Limits.Load).then(() => "", InWords);
    return new Error(`the start of the app: ${end}\n${app.History}`, { cause: error });
}