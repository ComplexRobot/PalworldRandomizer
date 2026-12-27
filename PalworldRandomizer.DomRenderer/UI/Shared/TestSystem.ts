import type { TestContext } from "node:test";

/** Lets the page run on a Mac until the test ends. */
export function RunOnMac(context: TestContext): void {
    context.mock.getter(navigator, "userAgent", () => "Mac OS X");
}

/** Lets the page count as one on a touch screen until the test ends, and returns the mock that says so. */
export function RunOnTouchScreen(context: TestContext) {
    const touchScreen: Partial<MediaQueryList> = { matches: true };
    return context.mock.method(window, "matchMedia", () => touchScreen);
}