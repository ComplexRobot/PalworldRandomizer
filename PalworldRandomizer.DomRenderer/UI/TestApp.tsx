import { render } from "@testing-library/react";
import type { ReactNode } from "react";
import EnglishTexts from "../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { App } from "./App.tsx";
import { TestHost } from "./Host/TestHost.ts";
import { NewServices } from "./Pages/TestServices.ts";
import type { TabCommands } from "./Tabs/TabCommands.ts";
import { NewThreeTabs } from "./Tabs/TestTabs.ts";
import type { Texts } from "./Texts/Texts.ts";
import { ToastCommands } from "./Toasts/ToastCommands.ts";

/** The UI of the host with the tabs and the texts. */
export function TestApp(tabs: TabCommands, texts: Texts = EnglishTexts, host = TestHost()): ReactNode {
    return <App Host={host} Tabs={tabs} Services={NewServices()} Toasts={new ToastCommands()} Texts={texts} />;
}

/** Draws the UI of a browser with the tabs 1, 2 and 3, of which 3 is selected. */
export function DrawApp(): TabCommands {
    const tabs = NewThreeTabs();
    render(TestApp(tabs));
    return tabs;
}