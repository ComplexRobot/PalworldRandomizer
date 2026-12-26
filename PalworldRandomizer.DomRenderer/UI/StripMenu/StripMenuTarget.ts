import { PointOf } from "../Shared/IPoint.ts";
import { EntryPlace } from "../Tabs/EntryPlace.ts";
import type { ITabState } from "../Tabs/ITabState.ts";
import type { IStripMenuTarget } from "./IStripMenuTarget.ts";

/** The selector of an entry of the strip. */
const _entry = ".strip-entry";

/**
 * What the event of a context menu on the strip asks for. The browser gives an event of the keyboard a point of the
 * focused control.
 */
export function StripMenuTarget(event: Pick<MouseEvent, "target" | "clientX" | "clientY">,
    state: ITabState): IStripMenuTarget {
    const entry = event.target instanceof Element ? event.target.closest(_entry) : null;
    return {
        Point: PointOf(event),
        Entry: entry,
        TabId: state.Tabs[EntryPlace(entry)]?.Id ?? null,
    };
}