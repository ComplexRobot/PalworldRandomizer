import { type ReactNode, useLayoutEffect, useRef } from "react";
import { useStore } from "zustand";
import { useAreaSize } from "../Docking/AreaSize.tsx";
import { DropArea } from "../Docking/DropArea.tsx";
import type { FollowedState } from "../Shared/FollowedState.ts";
import { ScrollWindowTo } from "../Shared/ScrollWindowTo.ts";
import { DropPlace } from "./DropPlace.ts";
import type { IDropTarget } from "./IDropTarget.ts";
import type { ITabCommands } from "./ITabCommands.ts";
import type { ITabState } from "./ITabState.ts";

/** What the area that shows where a dragged tab goes follows. */
interface ITabDropAreaProperties {
    /** The tabs of the window. */
    readonly Tabs: Pick<ITabCommands, "State">;

    /** What a release does with the dragged tab, or null while it does nothing. */
    readonly Target: FollowedState<IDropTarget | null>;
}

/** What the layer over the pages shows. */
interface IDropLayerProperties {
    /** The state of the tabs. */
    readonly State: ITabState;

    /** What a release does with the dragged tab. */
    readonly Target: IDropTarget;
}

/**
 * The layer over all pages with the highlighted area. When it comes, the window scrolls as far as it must to show the
 * whole layer, or its top when it is higher than the room below the window buttons, as for a selected page. The end of
 * a tab strip that filled the window then still shows above it, so that the user can drag the tab back into the strip.
 */
function DropLayer(properties: IDropLayerProperties): ReactNode {
    const { State: state, Target: target } = properties;
    const layer = useRef<HTMLDivElement>(null);
    const size = useAreaSize(layer);
    useLayoutEffect(() => {
        ScrollWindowTo(layer.current);
    }, []);
    return <div className="tab-drop-layer" ref={layer}>
        <DropArea Place={DropPlace(state, target, size)} />
    </div>;
}

/** The highlighted area over the pages that shows, while the user drags a tab there, the place that its page gets. */
export function TabDropArea(properties: ITabDropAreaProperties): ReactNode {
    const target = useStore(properties.Target);
    const state = useStore(properties.Tabs.State);
    return target !== null && <DropLayer State={state} Target={target} />;
}