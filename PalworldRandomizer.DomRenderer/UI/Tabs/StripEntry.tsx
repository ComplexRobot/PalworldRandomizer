import { type MouseEventHandler, type ReactNode, useLayoutEffect, useRef } from "react";

/** What an entry of the tab strip shows and tells. */
interface IStripEntryProperties {
    /** The controls of the entry. */
    readonly children: ReactNode;

    /** Whether the entry holds the selected tab. */
    readonly IsSelected: boolean;

    /** Takes each press of a mouse button on the entry. */
    readonly onMouseDown?: MouseEventHandler<HTMLElement>;

    /** Takes the entry when it leaves the strip while one of its controls shows the keyboard focus. */
    readonly OnFocusedLeave: (entry: Element) => void;
}

/** An entry of the tab strip. */
export function StripEntry(properties: IStripEntryProperties): ReactNode {
    const entry = useRef<HTMLDivElement>(null);
    const onFocusedLeave = properties.OnFocusedLeave;
    useLayoutEffect(() => {
        const element = entry.current;
        return () => {
            if (element?.querySelector(":focus-visible")) {
                onFocusedLeave(element);
            }
        };
    }, [onFocusedLeave]);
    return <div className="strip-entry" role="presentation" data-selected={properties.IsSelected} ref={entry}
        onMouseDown={properties.onMouseDown}>{properties.children}</div>;
}