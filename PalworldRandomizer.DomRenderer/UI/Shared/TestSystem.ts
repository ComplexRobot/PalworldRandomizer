import type { TestContext } from "node:test";

/** Lets the page run on a Mac until the test ends. */
export function RunOnMac(context: TestContext): void {
    context.mock.getter(navigator, "userAgent", () => "Mac OS X");
}