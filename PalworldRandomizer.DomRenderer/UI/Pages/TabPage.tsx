import { memo, type ReactNode } from "react";
import type { ErrorLog } from "../Host/ErrorLog.js";
import { CategoryList } from "../Settings/CategoryList.tsx";
import { CurrentCategory, OpenCategory } from "../Settings/CategoryRules.ts";
import { DrawingGuard } from "../Shared/DrawingGuard.tsx";
import type { ITab } from "../Tabs/ITab.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IPageServices } from "./IPageServices.ts";
import { NewTabPage } from "./NewTabPage.tsx";
import { PageFrame } from "./PageFrame.tsx";
import { PageParts } from "./PageParts.tsx";
import { SettingsPage } from "./SettingsPage.tsx";

/** What the page of a tab shows and acts on. */
interface ITabPageProperties {
    /** The tab that shows the page. */
    readonly Tab: ITab;

    /** The tabs of the window. */
    readonly Tabs: Pick<ITabCommands, "SearchIn" | "OpenPage" | "ChangeHistory" | "ChangeArrangement" | "Use">;

    /** Whether the page is the one in use. */
    readonly IsInUse: boolean;

    /** What the pages of all tabs show and change together. */
    readonly Services: IPageServices;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** The log of the errors that the page meets. */
    readonly ErrorLog: ErrorLog;
}

/** The content of the main part of the page in the tab. That of a page of the app that is not built yet is empty. */
function PageContent(properties: ITabPageProperties): ReactNode {
    const { Tab: tab, Tabs: tabs, Texts: texts } = properties;

    if (tab.Page.Name === "Settings") {
        return <SettingsPage Category={CurrentCategory(tab.Page.History)} Services={properties.Services}
            Texts={texts} />;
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

/** What the panels of the page in the tab hold, by their names. A panel that is not built yet is not among them. */
function PanelContents(properties: ITabPageProperties): Readonly<Record<string, ReactNode>> {
    const { Tab: tab, Tabs: tabs } = properties;
    return tab.Page.Name !== "Settings" ? {} : {
        Categories: <CategoryList Current={CurrentCategory(tab.Page.History)} Texts={properties.Texts}
            OnOpen={category => {
                tabs.ChangeHistory(tab.Id, OpenCategory(category));
            }} />,
    };
}

/** The page that is open in the tab: the New Tab page, which has no panels, or the parts of a page of the app. */
function WholePage(properties: ITabPageProperties): ReactNode {
    const { Tab: tab, Tabs: tabs, Texts: texts } = properties;
    const content = <PageContent {...properties} />;

    if (tab.Page.Name === "NewTab") {
        return content;
    }

    return <PageParts Page={tab.Page} Panels={PanelContents(properties)} Texts={texts}
        OnChange={(change, isPassing) => {
            tabs.ChangeArrangement(tab.Id, change, isPassing);
        }}>
        {content}
    </PageParts>;
}

/** Draws the page that is open in the tab in a frame of its own, with a guard against errors of the page. */
function DrawTabPage(properties: ITabPageProperties): ReactNode {
    const { Tab: tab, Texts: texts, ErrorLog: errorLog } = properties;
    return <PageFrame key={tab.Page.Name} TabId={tab.Id} IsInUse={properties.IsInUse} Tabs={properties.Tabs}>
        <DrawingGuard Texts={texts} AdviceName="FailedPageText" ErrorLog={errorLog}>
            <WholePage {...properties} />
        </DrawingGuard>
    </PageFrame>;
}

/** The page that is open in a tab. React draws it anew only when one of its properties changes. */
export const TabPage: (properties: ITabPageProperties) => ReactNode = memo(DrawTabPage);