import Assert from "node:assert/strict";
import { afterEach } from "node:test";
import { format } from "node:util";
import type { LateErrors } from "./LateErrors.ts";

/**
 * Fails each test during which something called console.error, unless the test put a mock in its place. jsdom logs the
 * uncaught errors of a page with it, and React its warnings. What comes late goes to the late errors. Returns the
 * function that throws an error when something was logged since the last test.
 */
export function FailOnLoggedErrors(lateErrors: LateErrors): () => void {
    const logged: string[] = [];
    console.error = (...values: unknown[]) => {
        const text = format(...values);

        if (lateErrors.IsLate) {
            lateErrors.Tell(text);
        } else {
            logged.push(text);
        }
    };

    /** Fails for what was logged so far. */
    const check: () => void = () => {
        Assert.deepEqual(logged.splice(0), []);
    };
    afterEach(check);
    return check;
}