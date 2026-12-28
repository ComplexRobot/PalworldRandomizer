import Assert from "node:assert/strict";
import { afterEach, test, type TestContext } from "node:test";
import { act, cleanup, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { DotNetState } from "../Host/DotNetState.js";
import type { IUIHost } from "../Host/IUIHost.js";
import { TestHost } from "../Host/TestHost.ts";
import { NoIcons } from "../Icons/TestIconFiles.ts";
import type { LanguageTexts } from "../Languages/LanguageTexts.ts";
import { NewLicenses } from "../Licenses/TestLicenses.ts";
import { LocalizedApp } from "../LocalizedApp.tsx";
import { Scroller } from "../Pages/TestCategories.tsx";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { NewRandomizer } from "../Randomizer/TestRandomizerStore.ts";
import { LanguagesOf, NewSettings } from "../Settings/TestSettings.ts";
import { HasFocus } from "../Shared/TestFocus.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import type { Texts } from "../Texts/Texts.ts";
import { ToastCommands } from "../Toasts/ToastCommands.ts";
import { ShowDotNetSetup } from "./DotNetToasts.ts";
import { TestDotNetSetup } from "./TestDotNetSetup.ts";

/** The texts of the language of the tests. */
const _languageTexts: LanguageTexts = Object.fromEntries<Texts>([["en", EnglishTexts]]);

/** The state of a failed installation. */
const _failed: DotNetState = { Kind: "Failed", Reason: "NoConnection" };

/** The state of an installation whose size the app does not know yet. */
const _installing: DotNetState = { Kind: "Installing", Percent: null };

/** Each state in which .NET is not installed and an installation runs or waits for the user. */
const _openStates: readonly DotNetState[] = [
    _installing, { Kind: "Installing", Percent: 42 }, _failed, { Kind: "Failed", Reason: "FullDisk" },
];

/**
 * Draws the whole UI on the host with Setup in as many tabs, of which the first is selected, and returns the tabs. The
 * end of the test closes the toasts, so that none leaves a timer.
 */
function DrawSetup(context: TestContext, dotNet: IUIHost["DotNet"], count = 1): TabCommands {
    const tabs = new TabCommands();
    const toasts = new ToastCommands();
    const ids = Array.from(Array(count).keys(), place => place + 1);
    ids.slice(1).forEach(() => {
        tabs.Add();
    });
    ids.forEach(id => {
        tabs.OpenPage(id, "Settings");
    });
    tabs.Select(1);

    if (dotNet !== null) {
        ShowDotNetSetup(dotNet, toasts);
    }

    render(<LocalizedApp Host={TestHost({ DotNet: dotNet })} Tabs={tabs} Licenses={NewLicenses()} Toasts={toasts}
        GameFiles={null} Settings={NewSettings("en")} Randomizer={NewRandomizer()} Languages={LanguagesOf("en")}
        Icons={NoIcons()} LanguageTexts={_languageTexts} />);
    context.after(() => {
        act(() => {
            toasts.State.getState().Toasts.forEach(toast => {
                toasts.Close(toast.Id);
            });
        });
    });
    return tabs;
}

/** Selects the tab at the place. */
function SelectAt(tabs: TabCommands, place: number): void {
    act(() => {
        tabs.SelectAt(place);
    });
}

/** The section about .NET that shows. */
function Section(): HTMLElement {
    return screen.getByRole("region", { name: ".NET" });
}

/** Whether a section about .NET shows. */
function HasSection(): boolean {
    return screen.queryByRole("region", { name: ".NET" }) !== null;
}

/** The only toast. */
function Toast(): HTMLElement {
    const toasts = Array.from(document.querySelectorAll<HTMLElement>(".toast"));
    const [toast] = toasts;
    Assert.ok(toast);
    Assert.equal(toasts.length, 1);
    return toast;
}

/** The texts of the parts of the element that the selector finds, then its progress and the names of its actions. */
function Shown(element: HTMLElement, texts: string): readonly (string | null)[] {
    return [
        ...Array.from(element.querySelectorAll(texts), part => part.textContent),
        ...Array.from(element.querySelectorAll("progress"), bar => bar.getAttribute("value") ?? "unknown"),
        ...Array.from(element.querySelectorAll(".toast-action"), button => button.textContent),
    ];
}

/** Checks that the section says and offers what the toast does. */
function CheckSameState(): void {
    const shown = Shown(Section(), "p");
    Assert.ok(shown.length > 2);
    Assert.deepEqual(shown, Shown(Toast(), ".toast-title, .toast-text"));
}

/** The button of the section that tries again. */
function TryAgain(): HTMLElement {
    return within(Section()).getByRole("button", { name: "Try again" });
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("the last section of Setup tells of the installation until .NET is installed", context => {
    const setup = new TestDotNetSetup();
    DrawSetup(context, setup);
    Assert.equal(HasSection(), false);
    setup.Change({ Kind: "Installing", Percent: 42 });
    Assert.ok(document.querySelector(".setup")?.lastElementChild === Section());
    Assert.equal(within(Section()).getByRole("progressbar", { name: "Installing .NET" }).getAttribute("value"), "42");
    setup.Change(_failed);
    Assert.match(Section().textContent, /could not be installed.*could not be reached/);
    Assert.ok(within(Section()).queryByRole("progressbar") === null);
    setup.Change({ Kind: "Installed" });
    Assert.equal(HasSection(), false);
});

await test("the buttons of the section try again and open Microsoft's page", async context => {
    const setup = new TestDotNetSetup();
    DrawSetup(context, setup);
    setup.Change(_failed);
    await userEvent.click(within(Section()).getByRole("button", { name: "Open download page" }));
    Assert.deepEqual([setup.PagesOpened, setup.Retries], [1, 0]);
    await userEvent.click(TryAgain());
    Assert.deepEqual([setup.PagesOpened, setup.Retries], [1, 1]);
});

await test("no section shows in the browser version, or when the app's program fails", context => {
    for (const dotNet of [null, "Blocked", "NotIsolated"] as const) {
        DrawSetup(context, dotNet);
        Assert.ok(document.querySelector(".setup"));
        Assert.equal(HasSection(), false);
        cleanup();
    }

    const setup = new TestDotNetSetup();
    DrawSetup(context, setup);
    setup.Change(_installing);
    Assert.equal(HasSection(), true);
    setup.Change({ Kind: "ProgramFailed" });
    Assert.equal(HasSection(), false);
});

await test("the toast and Setup in each of two tabs show the same state, also after a change", context => {
    const setup = new TestDotNetSetup();
    const tabs = DrawSetup(context, setup, 2);

    for (const state of _openStates) {
        setup.Change(state);
        CheckSameState();
        SelectAt(tabs, 1);
        CheckSameState();
        SelectAt(tabs, 0);
        CheckSameState();
    }

    setup.Change({ Kind: "Installed" });
    Assert.equal(HasSection(), false);
    SelectAt(tabs, 1);
    Assert.equal(HasSection(), false);
});

await test("after the X of the toast, a new toast tells that another try from Setup failed too", async context => {
    const setup = new TestDotNetSetup();
    DrawSetup(context, setup);
    setup.Change(_failed);
    await userEvent.click(within(Toast()).getByRole("button", { name: "Close notification" }));
    Assert.ok(document.querySelector(".toast") === null);
    await userEvent.click(TryAgain());
    Assert.equal(setup.Retries, 1);
    setup.Change(_installing);
    setup.Change(_failed);
    Assert.ok(screen.getByRole("alert") === Toast());
    CheckSameState();
});

await test("the focus goes from a section that goes to the next one or the page, and else stays", async context => {
    const setup = new TestDotNetSetup();
    DrawSetup(context, setup);
    setup.Change(_failed);
    TryAgain().focus();
    await userEvent.keyboard("{Enter}");
    Assert.equal(setup.Retries, 1);
    setup.Change(_installing);
    Assert.ok(HasFocus(Section()));
    setup.Change({ Kind: "Installed" });
    Assert.ok(HasFocus(Scroller()));
    const language = screen.getByRole("combobox", { name: "Language" });
    language.focus();
    setup.Change(_failed);
    setup.Change({ Kind: "Installed" });
    Assert.ok(HasFocus(language));
});

await test("a tab that comes back has the focus on the button, or on its page when the section went", context => {
    const setup = new TestDotNetSetup();
    const tabs = DrawSetup(context, setup, 2);
    setup.Change(_failed);
    const button = TryAgain();
    button.focus();
    SelectAt(tabs, 1);
    SelectAt(tabs, 0);
    Assert.ok(HasFocus(button));
    SelectAt(tabs, 1);
    setup.Change({ Kind: "Installed" });
    SelectAt(tabs, 0);
    Assert.equal(HasSection(), false);
    Assert.ok(HasFocus(Scroller()));
});

await test("only the toast tells a screen reader the state, and the section is named .NET alone", context => {
    const setup = new TestDotNetSetup();
    DrawSetup(context, setup);

    for (const state of _openStates) {
        setup.Change(state);
        const live = "[aria-live], [role=alert], [role=status], [role=log], output";
        Assert.ok(Toast().closest(live));
        Assert.ok(Section().closest(live) === null);
        Assert.ok(Section().querySelector(live) === null);
        const name = document.getElementById(Section().getAttribute("aria-labelledby") ?? "");
        Assert.equal(name?.textContent, ".NET");
        Assert.equal(Section().hasAttribute("aria-describedby"), false);
    }
});