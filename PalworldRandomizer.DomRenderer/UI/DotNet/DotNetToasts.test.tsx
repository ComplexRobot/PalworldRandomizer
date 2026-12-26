import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { ReactNode } from "react";
import { useStore } from "zustand";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { DotNetFailure } from "../Host/DotNetFailure.js";
import type { DotNetState } from "../Host/DotNetState.js";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";
import { type LanguageTexts, TextsIn } from "../Languages/LanguageTexts.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { NewSettings } from "../Settings/TestSettings.ts";
import type { Texts } from "../Texts/Texts.ts";
import { MostToasts, ToastCommands } from "../Toasts/ToastCommands.ts";
import { ToastStack } from "../Toasts/ToastStack.tsx";
import { ShowDotNetSetup } from "./DotNetToasts.ts";

/** Every reason for a failure. */
const _reasons: readonly DotNetFailure[] = [
    "NoConnection", "BadAnswer", "WrongHash", "FullDisk", "NotSaved", "Unusable",
];

/** The texts of the languages of the tests, of which German lacks most. */
const _languageTexts: LanguageTexts = Object.fromEntries<Texts>([
    ["en", EnglishTexts],
    ["de", { DotNetInstallingTitle: ".NET wird installiert", DotNetRetryButtonName: "Erneut versuchen" }],
]);

/** An installation whose states a test sets, and which counts what the user asked for. */
class PlannedSetup implements IDotNetSetup {
    /** Takes each state. */
    private _changed: ((state: DotNetState) => void) | null = null;

    /** The number of tries that the user asked for. */
    public Retries = 0;

    /** The number of times that the user asked for the page. */
    public PagesOpened = 0;

    /** The address of a page. */
    public readonly DownloadPage = "https://example.com/dotnet";

    /** Hands the callback each state. */
    public Watch(changed: (state: DotNetState) => void): void {
        this._changed = changed;
    }

    /** Counts the try. */
    public Retry(): void {
        this.Retries += 1;
    }

    /** Counts the page. */
    public OpenDownloadPage(): void {
        this.PagesOpened += 1;
    }

    /** Tells the state. */
    public Change(state: DotNetState): void {
        act(() => {
            this._changed?.(state);
        });
    }
}

/** The toasts and the settings with their language. */
interface ILocalizedStackProperties {
    /** The toasts. */
    readonly Toasts: ToastCommands;

    /** The settings. */
    readonly Settings: ISettingsCommands;
}

/** The toasts in the language of the settings. */
function LocalizedStack(properties: ILocalizedStackProperties): ReactNode {
    const { Language: code } = useStore(properties.Settings.State);
    return <ToastStack Toasts={properties.Toasts} Texts={TextsIn(_languageTexts, code)} />;
}

/** Draws the toasts of an installation in the language of the settings, below those that show already. */
function DrawSetup(settings = NewSettings("en"), toasts = new ToastCommands()): PlannedSetup {
    const setup = new PlannedSetup();
    ShowDotNetSetup(setup, toasts);
    render(<LocalizedStack Toasts={toasts} Settings={settings} />);
    return setup;
}

/** Shows twice as many important toasts as the screen holds at once. */
function ShowManyToasts(toasts: ToastCommands): void {
    act(() => {
        Array.from(Array(2 * MostToasts).keys()).forEach(place => {
            toasts.Show({ Title: () => `Error ${String(place)}`, Text: () => "", Important: true });
        });
    });
}

/** The titles of the toasts that show, from the top. */
function Titles(): readonly string[] {
    return Array.from(document.querySelectorAll(".toast-title"), title => title.textContent);
}

afterEach(cleanup);

await test("one toast shows how far the download is, and stays without interrupting a screen reader", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const setup = DrawSetup();
    Assert.deepEqual(Titles(), []);
    setup.Change({ Kind: "Installing", Percent: null });
    const bar = screen.getByRole<HTMLProgressElement>("progressbar", { name: "Installing .NET" });
    Assert.equal(bar.hasAttribute("value"), false);
    setup.Change({ Kind: "Installing", Percent: 42 });
    context.mock.timers.tick(60_000);
    Assert.equal(bar.getAttribute("value"), "42");
    Assert.equal(bar.max, 100);
    Assert.ok(screen.queryByRole("alert") === null);
    Assert.deepEqual(Titles(), ["Installing .NET"]);
});

await test("the end of the installation takes the place of its progress and then leaves", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const setup = DrawSetup();
    setup.Change({ Kind: "Installing", Percent: 100 });
    setup.Change({ Kind: "Installed" });
    Assert.deepEqual(Titles(), [".NET is installed"]);
    Assert.ok(screen.queryByRole("progressbar") === null);
    act(() => {
        context.mock.timers.tick(60_000);
    });
    Assert.deepEqual(Titles(), []);
});

await test("a program that does not start or ends takes the toast of the installation away", () => {
    const setup = DrawSetup();
    setup.Change({ Kind: "Installing", Percent: null });
    Assert.deepEqual(Titles(), ["Installing .NET"]);
    setup.Change({ Kind: "ProgramFailed" });
    Assert.deepEqual(Titles(), []);
});

await test("each failure has a text of its own", () => {
    const setup = DrawSetup();
    const shown = _reasons.map(reason => {
        setup.Change({ Kind: "Installing", Percent: null });
        setup.Change({ Kind: "Failed", Reason: reason });
        return screen.getByRole("alert").querySelector(".toast-text")?.textContent;
    });
    Assert.equal(new Set(shown).size, _reasons.length);
    Assert.deepEqual(Titles(), [".NET could not be installed"]);
});

await test("a failure shows also after the user closed the progress, and its button tries again", async () => {
    const setup = DrawSetup();
    setup.Change({ Kind: "Installing", Percent: 10 });
    await userEvent.click(screen.getByRole("button", { name: "Close notification" }));
    setup.Change({ Kind: "Installing", Percent: 11 });
    Assert.deepEqual(Titles(), []);
    setup.Change({ Kind: "Failed", Reason: "NoConnection" });
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    Assert.equal(setup.Retries, 1);
    setup.Change({ Kind: "Installing", Percent: null });
    Assert.deepEqual(Titles(), ["Installing .NET"]);
});

await test("a failure stays with its ways out until the app installs again or .NET works", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const states: readonly DotNetState[] = [{ Kind: "Installing", Percent: null }, { Kind: "Installed" }];
    states.forEach(state => {
        const toasts = new ToastCommands();
        const setup = DrawSetup(NewSettings("en"), toasts);
        setup.Change({ Kind: "Failed", Reason: "NoConnection" });
        ShowManyToasts(toasts);
        const failure = screen.getAllByRole("alert").find(toast => toast.textContent.startsWith(".NET"));
        Assert.ok(failure);
        Assert.deepEqual(Array.from(failure.querySelectorAll("button"), button => button.textContent),
            ["Try again", "Open download page"]);
        setup.Change(state);
        Assert.equal(Titles().includes(".NET could not be installed"), false);
        cleanup();
    });
});

await test("a failure offers Microsoft's page for a download by hand, also as text", async () => {
    const setup = DrawSetup();
    setup.Change({ Kind: "Failed", Reason: "NoConnection" });
    Assert.match(screen.getByRole("alert").querySelector(".toast-text")?.textContent ?? "",
        /could not be reached.*\n.*https:\/\/example\.com\/dotnet by hand/);
    await userEvent.click(screen.getByRole("button", { name: "Open download page" }));
    Assert.deepEqual([setup.PagesOpened, setup.Retries], [1, 0]);
    Assert.deepEqual(Titles(), [".NET could not be installed"]);
});

await test("the toast takes the chosen language, also when it changes while the toast stands", () => {
    const settings = NewSettings("de");
    const setup = DrawSetup(settings);
    setup.Change({ Kind: "Installing", Percent: 42 });
    Assert.deepEqual(Titles(), [".NET wird installiert"]);
    act(() => {
        settings.ChooseLanguage("en");
    });
    Assert.deepEqual(Titles(), ["Installing .NET"]);
    Assert.equal(screen.getByRole("progressbar").getAttribute("value"), "42");
    setup.Change({ Kind: "Failed", Reason: "FullDisk" });
    act(() => {
        settings.ChooseLanguage("de");
    });
    Assert.ok(screen.getByRole("button", { name: "Erneut versuchen" }));
    Assert.deepEqual(Titles(), [".NET could not be installed"]);
});

await test("a closed toast stays closed when the language changes", async () => {
    const settings = NewSettings("en");
    DrawSetup(settings).Change({ Kind: "Installing", Percent: null });
    await userEvent.click(screen.getByRole("button", { name: "Close notification" }));
    act(() => {
        settings.ChooseLanguage("de");
    });
    Assert.deepEqual(Titles(), []);
});