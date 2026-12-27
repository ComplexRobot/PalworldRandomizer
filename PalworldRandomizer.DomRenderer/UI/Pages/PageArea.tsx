import { Activity, type ReactNode, useLayoutEffect, useRef, useState } from "react";
import { useStore } from "zustand";
import { useAreaSize } from "../Docking/AreaSize.tsx";
import { PlaceBesideBorders } from "../Docking/BorderSpace.ts";
import { FittedArrangement } from "../Docking/FittedArrangement.ts";
import { PlaceStyle } from "../Docking/PlaceStyle.ts";
import type { ErrorLog } from "../Host/ErrorLog.js";
import { LastFocus } from "../Shared/LastFocus.ts";
import { MiddlePartName, OpenArrangement, ShownPart } from "../Tabs/DockedTabs.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { AsShown } from "../Tabs/ShownTabs.ts";
import { TabsByAge } from "../Tabs/TabRules.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IPageServices } from "./IPageServices.ts";
import { PageAreaId } from "./PageAreaId.ts";
import { PageBorders } from "./PageBorders.tsx";
import { CallPageToFocus } from "./PageEvents.ts";
import { TabPage } from "./TabPage.tsx";

/** What the page area shows. */
interface IPageAreaProperties {
    /** What lies over the pages. */
    readonly children?: ReactNode;

    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** What the pages of all tabs show and change together. */
    readonly Services: IPageServices;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** The log of the errors that the pages meet. */
    readonly ErrorLog: ErrorLog;
}

/**
 * The page in the middle and those of the docked tabs at the edges around it. The pages of the other tabs stay hidden,
 * so that each keeps its caret. The pages lie in the document in the order in which their tabs came, and only their
 * style puts them in their places, because a page that changes its place in the document loses its scroll position.
 * The window scrolls as far as it must to show the area when the state of the tabs calls for the page. While the area
 * is too small for all these pages, it shows the page in use alone and leaves the state of the tabs as it is. Between
 * neighboring pages lie borders that change their sizes, and no page shows smaller than the least size of a part. A
 * border that goes while it has the focus leaves it to the page in use.
 */
export function PageArea(properties: IPageAreaProperties): ReactNode {
    const { Tabs: tabs, Texts: texts, ErrorLog: errorLog } = properties;
    const state = useStore(tabs.State);
    const area = useRef<HTMLDivElement>(null);
    const size = useAreaSize(area);
    const answeredCalls = useRef(state.PageCalls);
    useLayoutEffect(() => {
        if (answeredCalls.current !== state.PageCalls) {
            answeredCalls.current = state.PageCalls;
            area.current?.scrollIntoView({ block: "nearest" });
        }
    }, [state.PageCalls]);
    const [focus] = useState(() => new LastFocus());
    useLayoutEffect(() => area.current === null ? undefined : focus.Note(area.current), [focus]);
    useLayoutEffect(() => {
        if (focus.IsLost) {
            CallPageToFocus();
        }
    });
    const shown = AsShown(state, size);
    const arrangement = OpenArrangement(shown);
    const fitted = FittedArrangement(arrangement, size);
    return <div id={PageAreaId} className="page-area" data-is-divided={arrangement.Kind !== "Part"} ref={area}>
        <PageBorders Tabs={tabs} State={shown} Arrangement={arrangement} Shown={fitted} Size={size} Texts={texts} />
        {TabsByAge(state).map(tab => {
            const part = ShownPart(shown, tab.Id);
            const isInUse = tab.Id === state.SelectedId;
            return <Activity key={tab.Id} mode={part === null ? "hidden" : "visible"}>
                <div className="page-place" data-in-use={isInUse}
                    style={PlaceStyle(PlaceBesideBorders(fitted, part ?? MiddlePartName), true)}>
                    <TabPage Tab={tab} Tabs={tabs} IsInUse={isInUse} Services={properties.Services} Texts={texts}
                        ErrorLog={errorLog} />
                </div>
            </Activity>;
        })}
        {properties.children}
    </div>;
}