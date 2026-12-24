import Assert from "node:assert/strict";
import { afterEach, test, type TestContext } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { ReactNode } from "react";
import EnglishTexts from "../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { App } from "./App.tsx";
import { Visit } from "./History/HistoryRules.ts";
import type { IHostWindow } from "./Host/IHostWindow.js";
import type { IUIHost } from "./Host/IUIHost.js";
import { TabCommands } from "./Tabs/TabCommands.ts";
import type { Texts } from "./Texts/Texts.ts";
import { ToastCommands } from "./Toasts/ToastCommands.ts";

/** The selector of every part of the window and of its content. */
const _parts = ".window > *, .content > *";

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
        Buttons: "Drawn",
        NeedsEdgeCursors: false,
        SetTitle: title => titles.push(title),
        Minimize: FailOnUse,
        ToggleMaximized: FailOnUse,
        Close: FailOnUse,
        StartMove: FailOnUse,
        WatchFullScreen: () => undefined,
        WatchMaximized: () => undefined,
    };
}

/** Makes a host with the window, or without one, which fails the test on an error. */
function NewHost(frame: IHostWindow | null): IUIHost {
    return {
        Window: frame,
        DotNet: null,
        Settings: null,

        /** Fails the test with the text. */
        ReportError(text) {
            Assert.fail(text);
        },
    };
}

/** Makes a host with the window that adds each error to the list. */
function RecordingHost(frame: IHostWindow | null, errors: string[]): IUIHost {
    return { ...NewHost(frame), ReportError: text => errors.push(text) };
}

/** Keeps the errors out of the console that React writes there when a drawing guard catches them. */
function SilenceReact(context: TestContext): void {
    context.mock.method(console, "error", () => undefined);
}

/** The English texts without the one of the name, so that the part of the UI that shows it fails. */
function TextsWithout(name: string): Texts {
    return Object.fromEntries(Object.entries(EnglishTexts).filter(([key]) => key !== name));
}

/** The UI of the host with the tabs and the texts. */
function DrawnApp(host: IUIHost, tabs: TabCommands, texts: Texts): ReactNode {
    return <App Host={host} Tabs={tabs} Toasts={new ToastCommands()} Texts={texts} />;
}

/** Each part of the window, before the parts in it, from the top. */
function Parts(): readonly Element[] {
    return Array.from(document.querySelectorAll(_parts));
}

/** The class name of each part of the window, in the same order. */
function PartNames(): readonly string[] {
    return Parts().map(part => part.className);
}

afterEach(cleanup);

await test("only the history buttons of a history with two entries stand between the tabs and the page", () => {
    const tabs = new TabCommands();
    render(DrawnApp(NewHost(null), tabs, EnglishTexts));
    Assert.deepEqual(PartNames(), ["tab-strip", "content", "page-area", "toast-stack", "status-bar"]);
    act(() => {
        tabs.ChangeHistory(1, history => Visit(history, { Text: "Second" }));
    });
    Assert.deepEqual(PartNames(),
        ["tab-strip", "content", "history-buttons", "page-area", "toast-stack", "status-bar"]);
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
    const parts = Parts();
    drawAgain(DrawnApp(host, tabs, { ...EnglishTexts, WindowTitle: _otherTitle }));
    Assert.equal(document.title, _otherTitle);
    Assert.equal(Parts().length, parts.length);
    Assert.ok(Parts().every((part, place) => part === parts[place]));
});

await test("a page that fails leaves the other parts and the other tabs, and its error goes to the host", context => {
    SilenceReact(context);
    const errors: string[] = [];
    const tabs = new TabCommands();
    tabs.OpenPage(1, "SpawnEditor");
    render(DrawnApp(RecordingHost(null, errors), tabs, TextsWithout("SearchPagesHint")));
    const parts = PartNames();
    Assert.equal(screen.queryByRole("alert"), null);
    act(() => {
        tabs.Add();
    });
    Assert.deepEqual(PartNames(), parts);
    const message = screen.getByRole("alert");
    Assert.ok(screen.getByRole("tabpanel", { name: "New Tab" }).contains(message));
    Assert.equal(message.querySelector("h2")?.textContent, "Something went wrong");
    Assert.equal(message.querySelector("p")?.textContent, EnglishTexts.FailedPageText);
    Assert.equal(errors.length, 1);
    Assert.match(errors[0] ?? "", /^Error: .*SearchPagesHint.*\n\s+at /);
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.equal(screen.queryByRole("alert"), null);
});

await test("a part outside the pages that fails leaves the window buttons, and a message shows", async context => {
    SilenceReact(context);
    const errors: string[] = [];
    const closed: string[] = [];
    const frame: IHostWindow = { ...TitledWindow([]), Close: () => closed.push("Close") };
    render(DrawnApp(RecordingHost(frame, errors), new TabCommands(), TextsWithout("TabListName")));
    Assert.equal(screen.getByRole("alert").querySelector("p")?.textContent, EnglishTexts.FailedWindowText);
    Assert.equal(screen.queryByRole("tablist"), null);
    Assert.equal(errors.length, 1);
    Assert.match(errors[0] ?? "", /TabListName/);
    await userEvent.click(screen.getByRole("button", { name: "Close" }));
    Assert.deepEqual(closed, ["Close"]);
});

await test("the UI notes for its style whether a window with the buttons of the system is in full screen", () => {
    const watchers: ((isFullScreen: boolean) => void)[] = [];
    const frame: IHostWindow = {
        Buttons: "System",
        NeedsEdgeCursors: false,
        SetTitle: () => undefined,
        Minimize: Assert.fail,
        ToggleMaximized: Assert.fail,
        Close: Assert.fail,
        StartMove: () => Assert.fail(),
        WatchFullScreen: changed => watchers.push(changed),
        WatchMaximized: () => undefined,
    };
    render(DrawnApp(NewHost(frame), new TabCommands(), EnglishTexts));

    for (const isFullScreen of [true, false]) {
        act(() => {
            watchers.forEach(changed => {
                changed(isFullScreen);
            });
        });
        const element = document.querySelector("[data-window-buttons=System]");
        Assert.equal(element?.getAttribute("data-full-screen"), String(isFullScreen));
    }

    Assert.equal(watchers.length, 1);
});