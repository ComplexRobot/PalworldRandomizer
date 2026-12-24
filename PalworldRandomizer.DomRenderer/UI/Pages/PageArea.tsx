import { Activity, type ReactNode, useLayoutEffect, useRef } from "react";
import { useStore } from "zustand";
import type { ErrorLog } from "../Host/ErrorLog.js";
import type { ILicensesCommands } from "../Licenses/ILicensesCommands.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { TabsByAge } from "../Tabs/TabRules.ts";
import type { Texts } from "../Texts/Texts.ts";
import { PageAreaId } from "./PageAreaId.ts";
import { TabPage } from "./TabPage.tsx";

/** What the page area shows. */
interface IPageAreaProperties {
    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The licenses of everything of others that the app ships. */
    readonly Licenses: ILicensesCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** The log of the errors that the pages meet. */
    readonly ErrorLog: ErrorLog;
}

/**
 * The page of the selected tab. The pages of the other tabs stay hidden, so that each keeps its caret. The pages lie in
 * the order in which their tabs came, because a page that changes its place in the document loses its scroll position.
 * The window scrolls as far as it must to show the area when the state of the tabs calls for the page.
 */
export function PageArea(properties: IPageAreaProperties): ReactNode {
    const { Tabs: tabs, Texts: texts, ErrorLog: errorLog } = properties;
    const state = useStore(tabs.State);
    const area = useRef<HTMLDivElement>(null);
    const answeredCalls = useRef(state.PageCalls);
    useLayoutEffect(() => {
        if (answeredCalls.current !== state.PageCalls) {
            answeredCalls.current = state.PageCalls;
            area.current?.scrollIntoView({ block: "nearest" });
        }
    }, [state.PageCalls]);
    return <div id={PageAreaId} className="page-area" ref={area}>
        {TabsByAge(state).map(tab => <Activity key={tab.Id} mode={tab.Id === state.SelectedId ? "visible" : "hidden"}>
            <TabPage Tab={tab} Tabs={tabs} Licenses={properties.Licenses} Texts={texts} ErrorLog={errorLog} />
        </Activity>)}
    </div>;
}