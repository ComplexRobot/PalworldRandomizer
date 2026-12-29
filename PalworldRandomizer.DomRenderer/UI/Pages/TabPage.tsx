import { memo, type ReactNode, useState } from "react";
import { OpenSetup } from "../GameFiles/OpenSetup.ts";
import type { ErrorLog } from "../Host/ErrorLog.js";
import { type GroupsViews, NewGroupsViews } from "../Randomizer/GroupsViews.ts";
import { CategoriesOf } from "../Settings/CategoriesOf.ts";
import { CategoryList } from "../Settings/CategoryList.tsx";
import { CurrentCategory, OpenCategory } from "../Settings/CategoryRules.ts";
import type { PageCategories } from "../Settings/PageCategories.ts";
import { DrawingGuard } from "../Shared/DrawingGuard.tsx";
import type { ITab } from "../Tabs/ITab.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IPageServices } from "./IPageServices.ts";
import type { ITabLayout } from "./ITabLayout.ts";
import { NewTabLayout } from "./NewTabLayout.ts";
import { NewTabPage } from "./NewTabPage.tsx";
import { PageFrame } from "./PageFrame.tsx";
import type { PageName } from "./PageName.ts";
import { PageParts } from "./PageParts.tsx";
import type { PanelContents } from "./PanelContents.ts";
import { RandomizerSettingsPage } from "./RandomizerSettingsPage.tsx";
import { SettingsPage } from "./SettingsPage.tsx";

/** What the page of a tab shows and acts on. */
interface ITabPageProperties {
    /** The tab that shows the page. */
    readonly Tab: ITab;

    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** Whether the page is the one in use. */
    readonly IsInUse: boolean;

    /** What the pages of all tabs show and change together. */
    readonly Services: IPageServices;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** The log of the errors that the page meets. */
    readonly ErrorLog: ErrorLog;
}

/** What a page draws with: what its tab gives it, and what the tab keeps while it is open. */
interface IOpenPageProperties extends ITabPageProperties {
    /** What the tab remembers of its pages. */
    readonly Layout: ITabLayout;

    /** What the user looks for in the lists of the areas and the characters. */
    readonly Views: GroupsViews;
}

/** What a page draws. */
interface IPageDrawing {
    /** The content of the main part of the page in the tab. */
    readonly Main: (properties: IOpenPageProperties) => ReactNode;

    /** What the panels of the page in the tab hold, or null for a page without panels. */
    readonly Panels: ((properties: IOpenPageProperties) => PanelContents) | null;
}

/** The New Tab page. */
const _newTab: IPageDrawing = {
    Main: ({ Tab: tab, Tabs: tabs, Texts: texts }) => <NewTabPage SearchText={tab.SearchText} Texts={texts}
        OnSearch={text => {
            tabs.SearchIn(tab.Id, text);
        }}
        OnOpen={page => {
            tabs.OpenPage(tab.Id, page);
        }} />,
    Panels: null,
};

/** The panel of the page in the tab with the list of its categories, which opens each of them in this tab. */
function CategoryPanel(categories: PageCategories, properties: IOpenPageProperties): PanelContents {
    const { Tab: tab, Tabs: tabs, Texts: texts } = properties;
    return {
        Categories: <CategoryList Categories={categories} Current={CurrentCategory(categories, tab.Page.History)}
            Texts={texts} OnOpen={category => {
                tabs.ChangeHistory(tab.Id, OpenCategory(category));
            }} />,
    };
}

/** The page Randomizer Settings. */
const _randomizerSettings: IPageDrawing = {
    Main: ({ Tab: tab, Tabs: tabs, Services: services, Views: views, Texts: texts }) => <RandomizerSettingsPage
        Category={CurrentCategory(CategoriesOf.RandomizerSettings, tab.Page.History)} Services={services} Views={views}
        Texts={texts} OnOpenSetup={() => {
            OpenSetup(tabs);
        }} />,
    Panels: properties => CategoryPanel(CategoriesOf.RandomizerSettings, properties),
};

/** The Settings page. */
const _settings: IPageDrawing = {
    Main: ({ Tab: tab, Services: services, Layout: layout, Texts: texts }) => <SettingsPage
        Category={CurrentCategory(CategoriesOf.Settings, tab.Page.History)} Services={services}
        Layout={layout.Settings} Texts={texts} />,
    Panels: properties => CategoryPanel(CategoriesOf.Settings, properties),
};

/** A page of the app that is not built yet, whose parts are empty. */
const _unbuilt: IPageDrawing = { Main: () => null, Panels: () => ({}) };

/** What each page draws. */
const _pages: Readonly<Record<PageName, IPageDrawing>> = {
    NewTab: _newTab,
    RandomizerSettings: _randomizerSettings,
    RandomizerGenerate: _unbuilt,
    SpawnEditor: _unbuilt,
    Settings: _settings,
};

/** The page that is open in the tab: its content alone when it has no panels, or else its main part and its panels. */
function WholePage(properties: IOpenPageProperties): ReactNode {
    const { Tab: tab, Tabs: tabs } = properties;
    const { Main: drawMain, Panels: drawPanels } = _pages[tab.Page.Name];
    const content = drawMain(properties);

    if (drawPanels === null) {
        return content;
    }

    return <PageParts Page={tab.Page} Panels={drawPanels(properties)} Scroll={properties.Layout.Scroll}
        Texts={properties.Texts} OnChange={(change, isPassing) => {
            tabs.ChangeArrangement(tab.Id, change, isPassing);
        }}>
        {content}
    </PageParts>;
}

/** Draws the page that is open in the tab in a frame of its own, with a guard against errors of the page. */
function DrawTabPage(properties: ITabPageProperties): ReactNode {
    const { Tab: tab, Texts: texts, ErrorLog: errorLog } = properties;
    const [layout] = useState(NewTabLayout);
    const [views] = useState(NewGroupsViews);
    return <PageFrame key={tab.Page.Name} TabId={tab.Id} IsInUse={properties.IsInUse} Scroll={layout.Scroll}
        Tabs={properties.Tabs}>
        <DrawingGuard Texts={texts} AdviceName="FailedPageText" ErrorLog={errorLog}>
            <WholePage {...properties} Layout={layout} Views={views} />
        </DrawingGuard>
    </PageFrame>;
}

/** The page that is open in a tab. React draws it anew only when one of its properties changes. */
export const TabPage: (properties: ITabPageProperties) => ReactNode = memo(DrawTabPage);