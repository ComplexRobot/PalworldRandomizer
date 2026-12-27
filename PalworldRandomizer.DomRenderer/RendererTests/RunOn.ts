import type { TestContext } from "node:test";

/** The systems of the computers on which the app runs. */
type SystemName = "Windows" | "Mac" | "Linux";

/** The words of each system that its user agents hold. */
const _words: Readonly<Record<SystemName, string>> = { Windows: "Windows NT", Mac: "Mac OS X", Linux: "Linux" };

/**
 * Lets the page run on the system until the test ends, in the browser whose word the user agent then holds. Returns the
 * mock that says so.
 */
export function RunOn(context: TestContext, system: SystemName, browser = "") {
    return context.mock.getter(navigator, "userAgent", () => `${_words[system]} ${browser}`);
}