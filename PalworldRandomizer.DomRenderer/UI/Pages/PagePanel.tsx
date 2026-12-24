import { type ReactNode, useLayoutEffect, useRef, useState } from "react";
import { TabElementId } from "../Tabs/TabElementId.ts";
import { PagePlace } from "./PagePlace.ts";

/** What the panel of a page shows. */
interface IPagePanelProperties {
    /** The content of the page. */
    readonly children: ReactNode;

    /** The number of the tab that shows the page. */
    readonly TabId: number;
}

/**
 * The panel of a page, which goes by the title of its tab and scrolls by itself. When it comes on the screen, it is at
 * the place where the user left it. It then takes the focus, by which a screen reader tells its name, unless the user
 * moves through the tab strip by keyboard.
 */
export function PagePanel(properties: IPagePanelProperties): ReactNode {
    const panel = useRef<HTMLDivElement>(null);
    const [place] = useState(() => new PagePlace());
    useLayoutEffect(() => panel.current === null ? undefined : place.Keep(panel.current), [place]);
    return <div className="page" role="tabpanel" aria-labelledby={TabElementId(properties.TabId)} tabIndex={-1}
        ref={panel}>
        {properties.children}
    </div>;
}