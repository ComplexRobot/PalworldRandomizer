import { beforeEach, mock, test } from "node:test";
import { FailOnLoggedErrors } from "./FailOnLoggedErrors.ts";
import { KeptState } from "./KeptState.ts";
import { LateErrors } from "./LateErrors.ts";
import { TestClock } from "./TestClock.ts";
import type { TestMessage } from "./TestMessage.ts";
import { TestPage } from "./TestPage.ts";
import { WatchChannels } from "./WatchChannels.ts";

/** Has React keep no stack and no mark for each element, which are for the tools of a browser and take time. */
function LeaveOutBrowserTools(): void {
    Reflect.deleteProperty(console, "createTask");
    Reflect.deleteProperty(console, "timeStamp");
}

/** Tells the process that started this one which test starts, so that it can name the test of a crash. */
function TellStarts(): void {
    beforeEach(context => {
        const message: TestMessage = { Kind: "TestStarted", Name: "name" in context ? context.name : "" };
        process.send?.(message);
    });
}

/**
 * Runs each test file that the messages name, until one of them names none. The process then ends by itself once the
 * work is done that no test waited for. The files are given with the functions that load them. The test runner of
 * Node.js counts a file as a test with those of the file in it. The components get a page, and the other files none.
 */
export async function RunTestFiles(files: Readonly<Record<string, () => Promise<unknown>>>,
    messages: AsyncIterable<unknown[]>): Promise<void> {
    const clock = new TestClock();
    clock.Start();
    LeaveOutBrowserTools();
    const lateErrors = new LateErrors();
    const checkLogged = FailOnLoggedErrors(lateErrors);
    const closeChannels = WatchChannels();
    TellStarts();
    const globals = new KeptState([globalThis, navigator]);
    let page: TestPage | null = null;

    for await (const [file] of messages) {
        const name = String(file);

        if (name === "") {
            break;
        }

        page ??= name.endsWith(".tsx") ? await TestPage.Make() : null;
        const activities = clock.Activities();
        await lateErrors.Run(name, () => test(name, async context => {
            // This comes after the last test of the file, which can run on after the file has loaded.
            context.after(async () => {
                await clock.RunOut(activities);
                closeChannels();
                mock.reset();

                if (page === null) {
                    globals.Restore();
                } else {
                    await page.Reset();
                }

                lateErrors.End();
                checkLogged();
            });
            await files[name]?.();
        }));
    }
}