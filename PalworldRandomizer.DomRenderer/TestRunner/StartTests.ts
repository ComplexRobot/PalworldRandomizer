// A process of the tests, which RunTests.ts starts while it still bundles them. Loads jsdom meanwhile, which stays
// outside the bundle. The first message names the bundle, and each one after it a test file. An empty one ends the
// process.
import { on } from "node:events";
import { setTimeout as StartRealTimer } from "node:timers";
import { pathToFileURL } from "node:url";
import "jsdom";

/** The most milliseconds that the process may go on after its last test file. */
const _longestEnd = 5000;

/** The exit code of a process that went on for longer. That of the test runner of Node.js for a failed test is 1. */
const _unended = 2;

/** What the bundle gives. */
interface ITests {
    /** Runs the test files that the messages name. */
    readonly RunAll: (messages: AsyncIterable<unknown[]>) => Promise<void>;
}

/** Whether the module is the bundle of the tests. */
function IsTests(value: unknown): value is ITests {
    return typeof value === "object" && value !== null && "RunAll" in value;
}

/** Loads the bundle that the first message names, and hands it the messages after that. */
async function StartTests(): Promise<void> {
    const messages: AsyncIterable<unknown[]> = on(process, "message", { close: ["disconnect"] });

    for await (const [bundle] of messages) {
        const tests: unknown = await import(pathToFileURL(String(bundle)).href);

        if (!IsTests(tests)) {
            throw new Error(`${String(bundle)} is no bundle of tests.`);
        }

        await tests.RunAll(messages);
    }

    StartRealTimer(() => {
        process.stderr.write("Something that the tests started went on after the last test file of the process.\n");
        process.exit(_unended);
    }, _longestEnd).unref();
}

await StartTests();