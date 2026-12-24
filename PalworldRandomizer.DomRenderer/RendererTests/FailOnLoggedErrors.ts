import Assert from "node:assert/strict";
import { afterEach } from "node:test";
import { format } from "node:util";

/**
 * Fails each test during which something called console.error, unless the test put a mock in its place. jsdom logs the
 * uncaught errors of a page with it, and React its warnings. An error after the last check fails the test file.
 */
function FailOnLoggedErrors(): void {
    const write = console.error;
    const logged: string[] = [];
    console.error = (...values: unknown[]) => {
        logged.push(format(...values));
        write(...values);
    };
    afterEach(() => {
        Assert.deepEqual(logged.splice(0), []);
    });
    process.on("exit", () => {
        if (logged.length > 0) {
            process.exitCode = 1;
        }
    });
}

// The test runner loads this module into its own process too, which runs no test and lacks the variable.
if (process.env.NODE_TEST_CONTEXT !== undefined) {
    FailOnLoggedErrors();
}