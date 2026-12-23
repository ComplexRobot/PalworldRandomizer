import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render } from "@testing-library/react";
import EnglishTexts from "../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { App } from "./App.tsx";
import { Visit } from "./History/HistoryRules.ts";
import type { IUIHost } from "./Host/IUIHost.js";
import { TabCommands } from "./Tabs/TabCommands.ts";
import { ToastCommands } from "./Toasts/ToastCommands.ts";

/** The parts of the window whose order the tests check. */
const _parts = ".tab-strip, .title-row, .history-buttons, .page-area, .toast-stack, .status-bar";

/** Makes a host without a window, which fails the test on an error. */
function NewHost(): IUIHost {
    return {
        BuildKind: "Browser",
        Window: null,
        DotNet: null,

        /** Fails the test with the text. */
        ReportError(text) {
            Assert.fail(text);
        },
    };
}

/** The class names of the parts that the window holds, from the top. */
function PartNames(): readonly string[] {
    return Array.from(document.querySelectorAll(_parts), part => part.className);
}

afterEach(cleanup);

await test("the history buttons come between the title row and the page once the history holds a second entry", () => {
    const tabs = new TabCommands();
    render(<App Host={NewHost()} Version="1.2.3" Tabs={tabs} Toasts={new ToastCommands()} Texts={EnglishTexts} />);
    Assert.deepEqual(PartNames(), ["tab-strip", "title-row", "page-area", "toast-stack", "status-bar"]);
    act(() => {
        tabs.ChangeHistory(1, history => Visit(history, { Text: "Second" }));
    });
    Assert.deepEqual(PartNames(),
        ["tab-strip", "title-row", "history-buttons", "page-area", "toast-stack", "status-bar"]);
});