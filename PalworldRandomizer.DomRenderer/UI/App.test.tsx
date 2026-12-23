import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render } from "@testing-library/react";
import type { ReactNode } from "react";
import EnglishTexts from "../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { App } from "./App.tsx";
import { Visit } from "./History/HistoryRules.ts";
import type { IHostWindow } from "./Host/IHostWindow.js";
import type { IUIHost } from "./Host/IUIHost.js";
import { TabCommands } from "./Tabs/TabCommands.ts";
import type { Texts } from "./Texts/Texts.ts";
import { ToastCommands } from "./Toasts/ToastCommands.ts";

/** The parts of the window whose order the tests check. */
const _parts = ".tab-strip, .title-row, .history-buttons, .page-area, .toast-stack, .status-bar";

/** The title of the window in English. */
const _englishTitle = "Palworld Randomizer";

/** The title of the window in the other language of the tests. */
const _otherTitle = "Palworld-Zufallsgenerator";

/** Fails the test, because the UI asked the window for more than its title. */
function FailOnUse(): void {
    Assert.fail("The UI asked the window for more than its title.");
}

/** Makes a window that adds each title it gets to the list. */
function TitledWindow(titles: string[]): IHostWindow {
    return {
        ButtonSide: "Right",
        SetTitle: title => titles.push(title),
        Minimize: FailOnUse,
        ToggleMaximized: FailOnUse,
        Close: FailOnUse,
        StartMove: FailOnUse,
        StartResize: FailOnUse,
    };
}

/** Makes a host with the window, or without one, which fails the test on an error. */
function NewHost(frame: IHostWindow | null): IUIHost {
    return {
        BuildKind: "Browser",
        Window: frame,
        DotNet: null,

        /** Fails the test with the text. */
        ReportError(text) {
            Assert.fail(text);
        },
    };
}

/** The UI of the host with the tabs and the texts. */
function DrawnApp(host: IUIHost, tabs: TabCommands, texts: Texts): ReactNode {
    return <App Host={host} Version="1.2.3" Tabs={tabs} Toasts={new ToastCommands()} Texts={texts} />;
}

/** The class names of the parts that the window holds, from the top. */
function PartNames(): readonly string[] {
    return Array.from(document.querySelectorAll(_parts), part => part.className);
}

afterEach(cleanup);

await test("the history buttons come between the title row and the page once the history holds a second entry", () => {
    const tabs = new TabCommands();
    render(DrawnApp(NewHost(null), tabs, EnglishTexts));
    Assert.deepEqual(PartNames(), ["tab-strip", "title-row", "page-area", "toast-stack", "status-bar"]);
    act(() => {
        tabs.ChangeHistory(1, history => Visit(history, { Text: "Second" }));
    });
    Assert.deepEqual(PartNames(),
        ["tab-strip", "title-row", "history-buttons", "page-area", "toast-stack", "status-bar"]);
});

await test("the page and the window have the title of the language file, whichever page is open", () => {
    const titles: string[] = [];
    const tabs = new TabCommands();
    const host = NewHost(TitledWindow(titles));
    const { rerender: drawAgain } = render(DrawnApp(host, tabs, EnglishTexts));
    Assert.equal(document.title, _englishTitle);
    act(() => {
        tabs.OpenPage(1, "Settings");
    });
    Assert.equal(document.title, _englishTitle);
    Assert.deepEqual(titles, [_englishTitle]);
    drawAgain(DrawnApp(host, tabs, { ...EnglishTexts, WindowTitle: _otherTitle }));
    Assert.equal(document.title, _otherTitle);
    Assert.deepEqual(titles, [_englishTitle, _otherTitle]);
});

await test("the title of the page changes without a window of the host, and the parts stay", () => {
    const tabs = new TabCommands();
    const host = NewHost(null);
    const { rerender: drawAgain } = render(DrawnApp(host, tabs, EnglishTexts));
    const parts = PartNames();
    drawAgain(DrawnApp(host, tabs, { ...EnglishTexts, WindowTitle: _otherTitle }));
    Assert.equal(document.title, _otherTitle);
    Assert.deepEqual(PartNames(), parts);
});