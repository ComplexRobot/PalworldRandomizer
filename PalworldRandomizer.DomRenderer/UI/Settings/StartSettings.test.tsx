import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import { ToastCommands } from "../Toasts/ToastCommands.ts";
import { ToastStack } from "../Toasts/ToastStack.tsx";
import type { ISettingsCommands } from "./ISettingsCommands.ts";
import { SettingsKey } from "./PageStorage.ts";
import { StartSettings } from "./StartSettings.ts";
import { LanguagesOf, MemoryStorage, SavedText } from "./TestSettings.ts";

/** The settings of a start, and the texts of the errors that its host got. */
type StartedSettings = readonly [ISettingsCommands, readonly string[]];

/** Reads the settings of a host that keeps them in the storage, or in the page, and draws the toasts. */
async function Start(storage: ISettingsStorage | null): Promise<StartedSettings> {
    const errors: string[] = [];
    const toasts = new ToastCommands();
    const settings = await StartSettings({
        Window: null,
        DotNet: null,
        Settings: storage,

        /** Adds the text to the list. */
        ReportError(text) {
            errors.push(text);
        },
    }, toasts, LanguagesOf("en", "de"), Object.fromEntries([["en", EnglishTexts]]));
    render(<ToastStack Toasts={toasts} Texts={EnglishTexts} />);
    return [settings, errors];
}

/** The titles and texts of the toasts that stay until the user closes them. */
function Messages(): readonly (string | null)[] {
    return screen.queryAllByRole("alert").flatMap(toast =>
        Array.from(toast.querySelectorAll(".toast-title, .toast-text"), part => part.textContent));
}

afterEach(() => {
    cleanup();
    window.localStorage.clear();
});

await test("damaged settings in the storage of the page show a message, are logged and stay as they are", async () => {
    window.localStorage.setItem(SettingsKey, "{");
    const [settings, errors] = await Start(null);
    Assert.equal(settings.State.getState().Language, "en");
    Assert.deepEqual(Messages(), ["Settings could not be read",
        "Setup.json could not be read. Its settings start with their default values."]);
    Assert.equal(errors.length, 1);
    Assert.match(errors[0] ?? "", /^Error: Setup\.json could not be read\. SyntaxError: /);
    Assert.equal(window.localStorage.getItem(SettingsKey), "{");
});

await test("the storage of a host takes the place of that of the page, and good settings show no message", async () => {
    window.localStorage.setItem(SettingsKey, "{");
    const [settings, errors] = await Start(MemoryStorage([SavedText("de")]));
    Assert.equal(settings.State.getState().Language, "de");
    Assert.deepEqual(Messages(), []);
    Assert.deepEqual(errors, []);
});