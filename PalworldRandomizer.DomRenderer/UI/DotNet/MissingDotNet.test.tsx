import Assert from "node:assert/strict";
import { test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { DotNetObstacle } from "../Host/DotNetObstacle.js";
import { ToastCommands } from "../Toasts/ToastCommands.ts";
import { ToastStack } from "../Toasts/ToastStack.tsx";
import { ShowDotNetSetup } from "./DotNetToasts.ts";

/** Each reason why .NET does not run, with the title and a part of the text of its toast. */
const _toasts: readonly (readonly [DotNetObstacle, string, RegExp])[] = [
    ["Blocked", "The browser blocks a part of the app", /allow cookies and site data .* reload it/],
    ["WorkerLate", "A part of the app did not start", /took too long .* Reload the page/],
    ["WorkerFailed", "A part of the app did not start", /did not load or start\. Reload the page/],
    ["NotIsolated", "A part of the app did not start", /does not let this page work .* Reload it, or try another/],
];

await test("a .NET that does not run shows a toast, which stays and says why and what to do", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });

    for (const [obstacle, title, text] of _toasts) {
        const toasts = new ToastCommands();
        ShowDotNetSetup(obstacle, toasts);
        context.mock.timers.tick(60_000);
        render(<ToastStack Toasts={toasts} Texts={EnglishTexts} />);
        const toast = screen.getByRole("alert");
        Assert.equal(toast.querySelector(".toast-title")?.textContent, title);
        Assert.match(toast.querySelector(".toast-text")?.textContent ?? "", text);
        cleanup();
    }
});