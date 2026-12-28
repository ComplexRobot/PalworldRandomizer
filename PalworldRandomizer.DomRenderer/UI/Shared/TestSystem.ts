import type { TestContext } from "node:test";
import { RunOn } from "../../RendererTests/RunOn.ts";

/** Lets the page run on a Mac until the test ends. */
export function RunOnMac(context: TestContext): void {
    RunOn(context, "Mac");
}

/** Lets the page count as one on a touch screen until the test ends, and returns the mock that says so. */
export function RunOnTouchScreen(context: TestContext) {
    const touchScreen: Partial<MediaQueryList> = { matches: true };
    return context.mock.method(window, "matchMedia", () => touchScreen);
}