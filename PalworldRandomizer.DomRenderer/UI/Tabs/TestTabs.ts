import { TabCommands } from "./TabCommands.ts";

/** Makes a window with the tabs 1, 2 and 3, of which 3 is selected. */
export function NewThreeTabs(): TabCommands {
    const tabs = new TabCommands();
    tabs.Add();
    tabs.Add();
    return tabs;
}