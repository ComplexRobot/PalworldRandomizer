import type { ITabState } from "../Tabs/ITabState.ts";
import type { IStripMenuTarget } from "./IStripMenuTarget.ts";

/** The selector of an entry of the strip, whose place is that of its tab among the tabs, with the plus last. */
const _entry = ".strip-entry";

/**
 * What the event of a context menu on the strip asks for. The browser gives an event of the keyboard a point of the
 * focused control.
 */
export function StripMenuTarget(event: Pick<MouseEvent, "target" | "clientX" | "clientY">,
    state: ITabState): IStripMenuTarget {
    const entry = event.target instanceof Element ? event.target.closest(_entry) : null;
    const place = Array.from(entry?.parentElement?.children ?? []).findIndex(other => other === entry);
    return {
        Place: { Left: event.clientX, Top: event.clientY },
        Entry: entry,
        TabId: state.Tabs[place]?.Id ?? null,
    };
}