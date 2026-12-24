import Assert from "node:assert/strict";
import { test } from "node:test";
import { render, screen } from "@testing-library/react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { ToastCommands } from "../Toasts/ToastCommands.ts";
import { ToastStack } from "../Toasts/ToastStack.tsx";
import { ShowDotNetSetup } from "./DotNetToasts.ts";

await test("a blocked .NET shows a toast, which stays and says what to do", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const toasts = new ToastCommands();
    ShowDotNetSetup("Blocked", toasts);
    context.mock.timers.tick(60_000);
    render(<ToastStack Toasts={toasts} Texts={EnglishTexts} />);
    const toast = screen.getByRole("alert");
    Assert.equal(toast.querySelector(".toast-title")?.textContent, "The browser blocks a part of the app");
    Assert.match(toast.querySelector(".toast-text")?.textContent ?? "", /allow cookies and site data .* reload it/);
});