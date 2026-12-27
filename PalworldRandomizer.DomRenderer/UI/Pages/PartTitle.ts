import { ShownPart } from "../Tabs/DockedTabs.ts";
import type { ITabState } from "../Tabs/ITabState.ts";
import type { Texts } from "../Texts/Texts.ts";
import { PageTitle } from "./PageTexts.ts";

/** The title of the page that fills the part of the name in the arrangement of the tabs, by which its tab goes too. */
export function PartTitle(state: ITabState, part: string, texts: Texts): string {
    const tab = state.Tabs.find(open => ShownPart(state, open.Id) === part);

    if (tab === undefined) {
        throw new Error(`No page fills the part ${part}.`);
    }

    return PageTitle(tab.Page.Name, texts);
}