import { type ReactNode, useLayoutEffect, useRef } from "react";
import { WatchRowKeys } from "./RowKeys.ts";

/** What a long list shows. */
interface ILongListProperties {
    /** The rows in their order, each a list item with a key of its own and one input. */
    readonly children: ReactNode;
}

/**
 * A list of hundreds of rows in a page that scrolls. All rows are in the document, so that the Tab key and the
 * scrollbar reach each of them, and a row keeps its focus wherever the page scrolls. The style sheet has the browser
 * lay out and draw only the rows near the visible part. The Up and Down keys go from row to row.
 */
export function LongList(properties: ILongListProperties): ReactNode {
    const list = useRef<HTMLUListElement>(null);
    useLayoutEffect(() => list.current === null ? undefined : WatchRowKeys(list.current), []);
    return <ul className="long-list" ref={list}>{properties.children}</ul>;
}