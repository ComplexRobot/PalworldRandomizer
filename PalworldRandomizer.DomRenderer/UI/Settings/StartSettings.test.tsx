import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import type { IUIHost } from "../Host/IUIHost.js";
import { TestHost } from "../Host/TestHost.ts";
import { ToastCommands } from "../Toasts/ToastCommands.ts";
import { ToastStack } from "../Toasts/ToastStack.tsx";
import type { ISettingsCommands } from "./ISettingsCommands.ts";
import { StorageKey } from "./PageStorage.ts";
import { SettingsName } from "./SettingsName.ts";
import { StartSettings } from "./StartSettings.ts";
import { LanguagesOf, MemoryStorage, SavedText } from "./TestSettings.ts";

/** The settings of a start, and the texts of the errors that its host got. */
type StartedSettings = readonly [ISettingsCommands, readonly string[]];

/** The key of the settings in the storage of the page. */
const _settingsKey = StorageKey(SettingsName);

/** The title and the text of the message about settings that could not be read. */
const _unreadable: readonly string[] = ["Settings could not be read",
    "Setup.json could not be read. Its settings start with their default values."];

/** The title and the text of the message about settings that could not be saved. */
const _unsaved: readonly string[] = ["Settings could not be saved",
    "Setup.json could not be saved. Your change works until the next start."];

/** A storage that the browser blocks. */
const _blockedStorage: ISettingsStorage = {
    Read: () => Promise.reject(new DOMException("Access is denied.", "SecurityError")),
    Change: () => Promise.resolve(),
};

/**
 * Reads the settings of a host that keeps them in the storage, or in the page, and whose browser can block .NET, and
 * draws the toasts.
 */
async function Start(storage: ISettingsStorage | null, dotNet: IUIHost["DotNet"] = null): Promise<StartedSettings> {
    const errors: string[] = [];
    const toasts = new ToastCommands();
    const host = TestHost({ DotNet: dotNet, Settings: storage, ReportError: text => errors.push(text) });
    const settings = await StartSettings(host, toasts, LanguagesOf("en", "de"));
    render(<ToastStack Toasts={toasts} Texts={EnglishTexts} />);
    return [settings, errors];
}

/** Chooses German and waits until the choice is saved or reported. */
async function ChooseGerman(settings: ISettingsCommands): Promise<void> {
    await act(async () => {
        settings.ChooseLanguage("de");
        await new Promise(resolve => {
            setTimeout(resolve);
        });
    });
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
    window.localStorage.setItem(_settingsKey, "{");
    const [settings, errors] = await Start(null);
    Assert.equal(settings.State.getState().Language, "en");
    Assert.deepEqual(Messages(), _unreadable);
    Assert.equal(errors.length, 1);
    Assert.match(errors[0] ?? "", /^Error: Setup\.json could not be read\. SyntaxError: /);
    Assert.equal(window.localStorage.getItem(_settingsKey), "{");
});

await test("a blocked storage is logged, and shows a message only when .NET is not blocked too", async () => {
    const [, errors] = await Start(_blockedStorage, "Blocked");
    Assert.deepEqual(Messages(), []);
    Assert.equal(errors.length, 1);
    Assert.match(errors[0] ?? "", /^Error: Setup\.json could not be read\. SecurityError: /);
    await Start(_blockedStorage);
    Assert.deepEqual(Messages(), _unreadable);
});

await test("damaged settings show their message also when .NET is blocked", async () => {
    window.localStorage.setItem(_settingsKey, "{");
    await Start(null, "Blocked");
    Assert.deepEqual(Messages(), _unreadable);
});

await test("the storage of a host takes the place of that of the page, and good settings show no message", async () => {
    window.localStorage.setItem(_settingsKey, "{");
    const [settings, errors] = await Start(MemoryStorage([SavedText("de")]));
    Assert.equal(settings.State.getState().Language, "de");
    Assert.deepEqual(Messages(), []);
    Assert.deepEqual(errors, []);
});

await test("a language that cannot be saved shows a message and is logged, and a saved one shows none", async () => {
    const [settings, errors] = await Start({ ...MemoryStorage(), Change: () => Promise.reject(new Error("refused")) });
    await ChooseGerman(settings);
    Assert.equal(settings.State.getState().Language, "de");
    Assert.deepEqual(Messages(), _unsaved);
    Assert.equal(errors.length, 1);
    Assert.match(errors[0] ?? "", /^Error: refused/);
    cleanup();
    const [saved] = await Start(MemoryStorage());
    await ChooseGerman(saved);
    Assert.deepEqual(Messages(), []);
});