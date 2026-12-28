import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { GoBack, Visit } from "./History/HistoryRules.ts";
import type { IHostWindow } from "./Host/IHostWindow.js";
import { TestHost, TestWindow } from "./Host/TestHost.ts";
import { NoIcons } from "./Icons/TestIconFiles.ts";
import type { LanguageTexts } from "./Languages/LanguageTexts.ts";
import { NewLicenses } from "./Licenses/TestLicenses.ts";
import { LocalizedApp } from "./LocalizedApp.tsx";
import { AppPages } from "./Pages/AppPage.ts";
import { Scroller } from "./Pages/TestCategories.tsx";
import { AddPopovers } from "./PopUps/TestPopovers.ts";
import { NewRandomizer } from "./Randomizer/TestRandomizerStore.ts";
import type { ISettingsCommands } from "./Settings/ISettingsCommands.ts";
import { LanguagesOf, NewSettings } from "./Settings/TestSettings.ts";
import { HasFocus } from "./Shared/TestFocus.ts";
import { AddLayout } from "./Shared/TestLayout.ts";
import { TabCommands } from "./Tabs/TabCommands.ts";
import type { Texts } from "./Texts/Texts.ts";
import { ToastCommands } from "./Toasts/ToastCommands.ts";

/** The texts of the languages of the tests, of which German lacks most. */
const _languageTexts: LanguageTexts = Object.fromEntries<Texts>([
    ["en", EnglishTexts],
    ["de", {
        NewTabPageName: "Neuer Tab", SearchPagesHint: "Seiten suchen",
        MinimizeButtonName: "Minimieren", MaximizeButtonName: "Maximieren", CloseWindowButtonName: "Fenster zu",
        BackButtonName: "Vorige", ForwardButtonName: "Folgende", CloseTabButtonName: "Tab zu",
    }],
]);

/** How many rows the menu of an open tab has. */
const _openTabRows = 14;

/** What the tests change in the drawn UI. */
interface IDrawnApp {
    /** The tabs of the window. */
    readonly Tabs: TabCommands;

    /** The settings, which hold the chosen language. */
    readonly Settings: ISettingsCommands;
}

/** Draws the whole UI in English and with one tab, in the window of a host or in the browser. */
function DrawApp(frame: IHostWindow | null = null): IDrawnApp {
    const tabs = new TabCommands();
    const settings = NewSettings("en");
    render(<LocalizedApp Host={TestHost({ Window: frame })} Tabs={tabs} Licenses={NewLicenses()} GameFiles={null}
        Toasts={new ToastCommands()} Settings={settings} Randomizer={NewRandomizer()}
        Icons={NoIcons()} Languages={LanguagesOf("en", "fr", "de")} LanguageTexts={_languageTexts} />);
    return { Tabs: tabs, Settings: settings };
}

/** The accessible names of the buttons of the class, in their order. */
function ButtonNames(className: string): readonly (string | null)[] {
    return Array.from(document.getElementsByClassName(className), button => button.getAttribute("aria-label"));
}

/** The title and the character of the symbol of the first tab. */
function FirstTabLook(): readonly (string | undefined)[] {
    const [tab] = screen.getAllByRole("tab");
    return [".tab-title", ".symbol"].map(selector => tab?.querySelector(selector)?.textContent);
}

/** The buttons at the end of the strip. */
function EndButtons(): readonly HTMLElement[] {
    const [end] = document.getElementsByClassName("strip-end");
    Assert.ok(end instanceof HTMLElement);
    return within(end).getAllByRole("button");
}

/** Clicks the settings button. */
async function ClickGear(): Promise<void> {
    const gear = EndButtons().at(-1);
    Assert.ok(gear);
    await userEvent.click(gear);
}

/** The name of each tab, with a star after that of the selected one. */
function TabNames(): readonly string[] {
    return screen.getAllByRole("tab")
        .map(tab => `${tab.querySelector(".tab-title")?.textContent ?? ""}${tab.ariaSelected === "true" ? "*" : ""}`);
}

/** The texts of the rows of the open menu of the strip, or none while it is closed. */
function MenuTitles(): readonly (string | null)[] {
    return screen.queryAllByRole("menu", { name: "Tab strip menu" })
        .flatMap(menu => within(menu).getAllByRole("menuitem").map(row => row.textContent));
}

/** The accessible name of the search box of the page. */
function SearchBoxName(): string | null {
    return screen.getByRole("textbox").getAttribute("aria-label");
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("a choice in the language list changes every text at once, and English fills the gaps", async () => {
    DrawApp();
    Assert.deepEqual([TabNames(), SearchBoxName()], [["New Tab*"], "Search pages"]);
    await userEvent.click(screen.getByText("Language de"));
    Assert.deepEqual([TabNames(), SearchBoxName()], [["Neuer Tab*"], "Seiten suchen"]);
    Assert.ok(screen.getByRole("tabpanel", { name: "Neuer Tab" }));
    Assert.ok(screen.getByRole("button", { name: "Pal Spawn Editor" }));
});

await test("the page states the language of its texts from the start and after each choice", () => {
    document.documentElement.removeAttribute("lang");
    const { Settings: settings } = DrawApp();
    Assert.equal(document.documentElement.lang, "en");
    ["de", "fr"].forEach(code => {
        act(() => {
            settings.ChooseLanguage(code);
        });
        Assert.equal(document.documentElement.lang, code === "de" ? "de" : "en");
    });
});

await test("the settings button opens one tab with the Settings page and then selects it again", async () => {
    DrawApp();
    await ClickGear();
    Assert.deepEqual(TabNames(), ["New Tab", "Settings*"]);
    Assert.ok(screen.getByRole("tabpanel", { name: "Settings" }));
    Assert.ok(screen.queryByRole("textbox", { name: "Search pages" }) === null);
    await userEvent.click(screen.getByRole("button", { name: "New tab" }));
    Assert.deepEqual(TabNames(), ["New Tab", "Settings", "New Tab*"]);
    Assert.ok(screen.getByRole("tabpanel", { name: "New Tab" }));
    await ClickGear();
    Assert.deepEqual(TabNames(), ["New Tab", "Settings*", "New Tab"]);
});

await test("the settings button gives its page the focus, and a tab that Enter selects keeps it", async () => {
    DrawApp();
    await userEvent.click(screen.getByRole("tab"));
    EndButtons().at(-1)?.focus();
    await userEvent.keyboard("{Enter}");
    Assert.deepEqual(TabNames(), ["New Tab", "Settings*"]);
    Assert.ok(screen.getByRole("tabpanel", { name: "Settings" }).contains(Scroller()));
    Assert.ok(HasFocus(Scroller()));
    const [first] = screen.getAllByRole("tab");
    first?.focus();
    await userEvent.keyboard("{Enter}");
    Assert.deepEqual(TabNames(), ["New Tab*", "Settings"]);
    Assert.ok(HasFocus(first));
});

await test("the language button and the settings button follow the strip, in this order and outside its list", () => {
    DrawApp();
    const buttons = EndButtons();
    Assert.deepEqual(buttons.map(button => button.getAttribute("aria-label")), ["Language", "Settings"]);
    const [first] = buttons;
    Assert.ok(first);
    Assert.equal(screen.getByRole("tablist").compareDocumentPosition(first), Node.DOCUMENT_POSITION_FOLLOWING);
});

await test("a tab shows the title and the symbol of its page, also after the user chose another page", async () => {
    const { Tabs: tabs } = DrawApp();
    Assert.deepEqual(FirstTabLook(), ["New Tab", "\uF462"]);
    await userEvent.click(screen.getByRole("button", { name: "Pal Spawn Editor" }));
    Assert.deepEqual(FirstTabLook(), ["Pal Spawn Editor", "\uF2EF"]);
    const looks = AppPages.map(page => {
        act(() => {
            tabs.OpenPage(1, page);
        });
        return FirstTabLook();
    });
    Assert.deepEqual(looks, [
        ["Pal Spawn Randomizer Settings", "\uF587"], ["Pal Spawn Randomizer Generate", "\uEF36"],
        ["Pal Spawn Editor", "\uF2EF"], ["Settings", "\uF6A9"],
    ]);
});

await test("a tab that came back follows the language after the time of its Undo item is over", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const { Tabs: tabs, Settings: settings } = DrawApp();
    act(() => {
        tabs.Close(1);
    });
    act(() => {
        tabs.Restore(1);
        context.mock.timers.tick(30_000);
    });
    Assert.deepEqual(TabNames(), ["New Tab*", "New Tab"]);
    act(() => {
        settings.ChooseLanguage("de");
    });
    Assert.deepEqual(TabNames(), ["Neuer Tab*", "Neuer Tab"]);
});

await test("a change of the language renames the window buttons, the history buttons and the X of a tab", () => {
    const { Tabs: tabs, Settings: settings } = DrawApp(TestWindow([]));
    act(() => {
        tabs.ChangeHistory(1, history => GoBack(Visit(history, { Text: "Second" })));
    });
    const classNames = ["window-button", "history-button", "close-tab"];
    Assert.deepEqual(classNames.map(ButtonNames),
        [["Minimize", "Maximize", "Close"], ["Back", "Forward"], ["Close tab New Tab"]]);
    act(() => {
        settings.ChooseLanguage("de");
    });
    Assert.deepEqual(classNames.map(ButtonNames),
        [["Minimieren", "Maximieren", "Fenster zu"], ["Vorige", "Folgende"], ["Tab zu Neuer Tab"]]);
});

await test("each press on the empty space of the strip goes to the window once", async () => {
    const asked: string[] = [];
    DrawApp(TestWindow(asked));
    await userEvent.dblClick(screen.getByRole("tablist"));
    Assert.equal(asked.filter(name => name === "Move mousedown").length, 2);
});

await test("a right-click on a tab opens its menu without selecting it, also from its X, and lights it", async () => {
    const { Tabs: tabs } = DrawApp(TestWindow([]));
    act(() => {
        tabs.Add();
    });
    const [first] = screen.getAllByRole("tab");
    const [close] = document.getElementsByClassName("close-tab");

    for (const target of [first, close]) {
        Assert.ok(target);
        await userEvent.pointer({ keys: "[MouseRight]", target });
        Assert.equal(MenuTitles().length, _openTabRows);
        Assert.ok(target.closest(".strip-entry[data-menu-open]"));
        Assert.deepEqual(TabNames(), ["New Tab", "New Tab*"]);
    }

    await userEvent.click(screen.getByText("Close other tabs"));
    Assert.deepEqual([MenuTitles(), TabNames()], [[], ["New Tab*"]]);
});

await test("the menu of a focused tab marks no row after a right-click, and the first after the menu key", async () => {
    DrawApp();
    const tab = screen.getByRole("tab");
    tab.focus();
    await userEvent.pointer({ keys: "[MouseRight]", target: tab });
    Assert.equal(document.activeElement?.getAttribute("aria-label"), "Tab strip menu");
    await userEvent.keyboard("{Escape}");
    tab.focus();
    fireEvent.contextMenu(tab);
    Assert.equal(document.activeElement.textContent, "New tab");
});

await test("a menu goes with its Undo item or its tab, and the focus of the keyboard to a tab near it", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const { Tabs: tabs } = DrawApp();
    act(() => {
        tabs.Add();
        tabs.Add();
        tabs.Close(1);
    });
    const undo = screen.getByRole("button", { name: "Undo" });
    undo.focus();
    fireEvent.contextMenu(undo);
    Assert.deepEqual(MenuTitles(), ["Reopen closed tab"]);
    act(() => {
        context.mock.timers.tick(30_000);
    });
    const [second] = screen.getAllByRole("tab");
    Assert.ok(second);
    Assert.deepEqual(MenuTitles(), []);
    Assert.ok(HasFocus(second));
    const box = screen.getByRole("textbox");
    box.focus();
    fireEvent.contextMenu(second);
    Assert.equal(MenuTitles().length, _openTabRows);
    act(() => {
        tabs.Close(2);
    });
    Assert.deepEqual(MenuTitles(), []);
    Assert.ok(HasFocus(box));
});

await test("the menu on the empty space also acts on the window, and that on the plus does not", async () => {
    const asked: string[] = [];
    DrawApp(TestWindow(asked, {
        /** Tells at once that the window is maximized. */
        WatchMaximized(changed) {
            changed(true);
            return () => undefined;
        },
    }));
    await userEvent.pointer({ keys: "[MouseRight]", target: screen.getByRole("button", { name: "New tab" }) });
    Assert.deepEqual(MenuTitles(), ["New tabCtrl+T", "Reopen closed tabCtrl+Shift+T"]);
    await userEvent.pointer({ keys: "[MouseRight]", target: screen.getByRole("tablist") });
    Assert.deepEqual(MenuTitles().slice(2), ["Minimize", "Restore", "Close window"]);
    await userEvent.click(screen.getByText("Restore"));
    Assert.equal(asked.at(-1), "ToggleMaximized");
});

await test("the window has buttons to minimize, maximize and close it alone, which act on the release", async () => {
    const asked: string[] = [];
    DrawApp(TestWindow(asked));
    const [group] = document.getElementsByClassName("window-buttons");
    Assert.ok(group instanceof HTMLElement);
    const buttons = within(group).getAllByRole("button");
    Assert.deepEqual(buttons.map(button => button.getAttribute("aria-label")), ["Minimize", "Maximize", "Close"]);
    const user = userEvent.setup();

    for (const [place, command] of ["Minimize", "ToggleMaximized", "Close"].entries()) {
        const before = asked.length;
        const button = buttons[place];
        Assert.ok(button);
        await user.pointer({ keys: "[MouseLeft>]", target: button });
        Assert.deepEqual(asked.slice(before), []);
        await user.pointer({ keys: "[/MouseLeft]", target: button });
        Assert.deepEqual(asked.slice(before), [command]);
    }
});

await test("the window has one area that moves it, and no part of the window shows a tooltip", () => {
    DrawApp(TestWindow([]));
    Assert.equal(document.getElementsByClassName("move-area").length, 1);
    Assert.deepEqual(Array.from(document.querySelectorAll("[title], svg title"), element => element.outerHTML), []);
});