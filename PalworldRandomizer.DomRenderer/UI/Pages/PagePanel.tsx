import { type ReactNode, useLayoutEffect, useRef, useState } from "react";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { TabElementId } from "../Tabs/TabElementId.ts";
import { PagePlace } from "./PagePlace.ts";
import { WatchUse } from "./PageUse.ts";

/** What the panel of a page shows. */
interface IPagePanelProperties {
    /** The content of the page. */
    readonly children: ReactNode;

    /** The number of the tab that shows the page. */
    readonly TabId: number;

    /** Whether the page is the one in use, that of the selected tab. */
    readonly IsInUse: boolean;

    /** The tabs of the window. */
    readonly Tabs: Pick<ITabCommands, "Use">;
}

/**
 * The panel of a page, which goes by the title of its tab and scrolls by itself. When it comes on the screen, it is at
 * the place where the user left it. When it comes into use, it takes the focus, by which a screen reader tells its
 * name, unless the user moves through the tab strip by keyboard. A click in it and a focus that moves into it bring it
 * into use.
 */
export function PagePanel(properties: IPagePanelProperties): ReactNode {
    const { TabId: id, IsInUse: isInUse, Tabs: tabs } = properties;
    const panel = useRef<HTMLDivElement>(null);
    const [place] = useState(() => new PagePlace());
    useLayoutEffect(() => panel.current === null ? undefined : place.Keep(panel.current), [place]);
    useLayoutEffect(() => {
        const page = panel.current;

        if (page === null) {
            return undefined;
        }

        if (isInUse) {
            place.TakeFocus(page);
            return undefined;
        }

        return WatchUse(page, () => {
            tabs.Use(id);
        });
    }, [place, isInUse, tabs, id]);
    return <div className="page" role="tabpanel" aria-labelledby={TabElementId(id)} tabIndex={-1} ref={panel}>
        {properties.children}
    </div>;
}