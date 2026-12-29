import { type ReactNode, useLayoutEffect, useRef, useState } from "react";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { TabElementId } from "../Tabs/TabElementId.ts";
import { WatchFreeFocus } from "./PageEvents.ts";
import { WatchRing } from "./PageFocus.ts";
import { PagePlace } from "./PagePlace.ts";
import { WatchUse } from "./PageUse.ts";
import type { ScrollPlaces } from "./ScrollPlaces.ts";

/** What the frame of a page shows. */
interface IPageFrameProperties {
    /** The content of the page. */
    readonly children: ReactNode;

    /** The number of the tab that shows the page. */
    readonly TabId: number;

    /** Whether the page is the one in use, that of the selected tab. */
    readonly IsInUse: boolean;

    /** How far the pages of the tab and what they show are scrolled. */
    readonly Scroll: ScrollPlaces;

    /** The tabs of the window. */
    readonly Tabs: Pick<ITabCommands, "Use">;
}

/**
 * The element around a whole page, which goes by the title of its tab and scrolls by itself. When it comes on the
 * screen, it is at the place where the user left it. When it comes into use, and when a control of the strip, a border
 * or a control in a page loses the focus while it is in use, it takes the focus as PagePlace says, unless the user
 * moves through the tab strip by keyboard. A click in it and a focus that moves into it bring it into use.
 */
export function PageFrame(properties: IPageFrameProperties): ReactNode {
    const { TabId: id, IsInUse: isInUse, Tabs: tabs } = properties;
    const frame = useRef<HTMLDivElement>(null);
    const [place] = useState(() => new PagePlace(properties.Scroll));
    useLayoutEffect(() => frame.current === null ? undefined : place.Keep(frame.current), [place]);
    useLayoutEffect(() => frame.current === null ? undefined : WatchRing(frame.current), []);
    useLayoutEffect(() => {
        const page = frame.current;

        if (page === null) {
            return undefined;
        }

        if (!isInUse) {
            return WatchUse(page, () => {
                tabs.Use(id);
            });
        }

        place.TakeFocus(page);
        return WatchFreeFocus(() => {
            place.TakeFocus(page);
        });
    }, [place, isInUse, tabs, id]);
    return <div className="page" role="tabpanel" aria-labelledby={TabElementId(id)} tabIndex={-1} ref={frame}>
        {properties.children}
    </div>;
}