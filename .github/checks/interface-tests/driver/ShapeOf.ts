import type { BrowserName } from "../../host-questions/BrowserName.ts";
import type { IEngineShape } from "./IEngineShape.ts";

/**
 * What WebKit does without: the graphics card, which the processor would have to act for, the threads of that work, and
 * the compiler for scripts that run for long.
 */
const _webKitVariables: ReadonlyMap<string, string> = new Map([
    ["WEBKIT_SKIA_ENABLE_CPU_RENDERING", "1"], ["LP_NUM_THREADS", "0"], ["JSC_useDFGJIT", "0"],
]);

/** The variables of this process, which the variables of a browser replace. */
function DefinedVariables(): Record<string, string> {
    return Object.fromEntries(Object.entries(process.env)
        .filter((variable): variable is [string, string] => variable[1] !== undefined));
}

/**
 * The shape for the engine, measured on a runner with four cores. Firefox sends input only to the page in front, so
 * each of its pages has a browser of its own. Chromium and Firefox draw without a wait for the next frame of a screen,
 * and scroll at once. Playwright hides the scroll bars of Chromium, which take the page its room on a real screen.
 */
export function ShapeOf(engine: BrowserName): IEngineShape {
    switch (engine) {
        case "chromium":
            return {
                Name: "Chromium", Browsers: 4, Pages: 4,
                Options: {
                    args: ["--disable-frame-rate-limit", "--disable-gpu-vsync", "--disable-smooth-scrolling"],
                    ignoreDefaultArgs: ["--hide-scrollbars"],
                },
            };
        case "firefox":
            return {
                Name: "Firefox", Browsers: 3, Pages: 2,
                Options: { firefoxUserPrefs: { "layout.frame_rate": 400, "general.smoothScroll": false } },
            };
        case "webkit":
            return {
                Name: "WebKit", Browsers: 1, Pages: 4,
                Options: { env: { ...DefinedVariables(), ...Object.fromEntries(_webKitVariables) } },
            };
    }
}