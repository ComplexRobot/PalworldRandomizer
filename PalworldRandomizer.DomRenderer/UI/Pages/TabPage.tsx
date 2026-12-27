import { memo, type ReactNode } from "react";
import type { ErrorLog } from "../Host/ErrorLog.js";
import type { ILicensesCommands } from "../Licenses/ILicensesCommands.ts";
import { DrawingGuard } from "../Shared/DrawingGuard.tsx";
import type { ITab } from "../Tabs/ITab.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import type { Texts } from "../Texts/Texts.ts";
import { NewTabPage } from "./NewTabPage.tsx";
import { PagePanel } from "./PagePanel.tsx";
import { PageParts } from "./PageParts.tsx";
import { SettingsPage } from "./SettingsPage.tsx";

/** What the page of a tab shows and acts on. */
interface ITabPageProperties {
    /** The tab that shows the page. */
    readonly Tab: ITab;

    /** The tabs of the window. */
    readonly Tabs: Pick<ITabCommands, "SearchIn" | "OpenPage" | "ChangeArrangement" | "Use">;

    /** Whether the page is the one in use. */
    readonly IsInUse: boolean;

    /** The licenses of everything of others that the app ships. */
    readonly Licenses: ILicensesCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** The log of the errors that the page meets. */
    readonly ErrorLog: ErrorLog;
}

/** The content of the main part of the page in the tab. That of a page of the app that is not built yet is empty. */
function PageContent(properties: ITabPageProperties): ReactNode {
    const { Tab: tab, Tabs: tabs, Texts: texts } = properties;

    if (tab.Page.Name === "Settings") {
        return <SettingsPage Texts={texts} Licenses={properties.Licenses} />;
    }

    if (tab.Page.Name !== "NewTab") {
        return null;
    }

    return <NewTabPage SearchText={tab.SearchText} Texts={texts}
        OnSearch={text => {
            tabs.SearchIn(tab.Id, text);
        }}
        OnOpen={page => {
            tabs.OpenPage(tab.Id, page);
        }} />;
}

/** The page that is open in the tab: the New Tab page, which has no panels, or the parts of a page of the app. */
function WholePage(properties: ITabPageProperties): ReactNode {
    const { Tab: tab, Tabs: tabs, Texts: texts } = properties;
    const content = <PageContent {...properties} />;

    if (tab.Page.Name === "NewTab") {
        return content;
    }

    return <PageParts Page={tab.Page} Texts={texts} OnChange={change => {
        tabs.ChangeArrangement(tab.Id, change);
    }}>
        {content}
    </PageParts>;
}

/** Draws the page that is open in the tab in a panel of its own, with a guard against errors of the page. */
function DrawTabPage(properties: ITabPageProperties): ReactNode {
    const { Tab: tab, Texts: texts, ErrorLog: errorLog } = properties;
    return <PagePanel key={tab.Page.Name} TabId={tab.Id} IsInUse={properties.IsInUse} Tabs={properties.Tabs}>
        <DrawingGuard Texts={texts} AdviceName="FailedPageText" ErrorLog={errorLog}>
            <WholePage {...properties} />
        </DrawingGuard>
    </PagePanel>;
}

/** The page that is open in a tab. React draws it anew only when one of its properties changes. */
export const TabPage: (properties: ITabPageProperties) => ReactNode = memo(DrawTabPage);