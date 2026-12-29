import { type RefObject, useLayoutEffect, useRef } from "react";

/** The attribute under which TileGrid.css has the browser lay out all tiles, also those far from the view. */
const _wholeLayout = "data-lays-out-all";

/**
 * Has the browser lay out every tile in the element at its first drawing, so that the page has its full height at once
 * and can show the place at which the user left it. After two frames, the browser knows the height of each tile and
 * lays out only those near the view.
 */
export function useWholeLayout(): RefObject<HTMLDivElement | null> {
    const element = useRef<HTMLDivElement>(null);
    useLayoutEffect(() => {
        element.current?.setAttribute(_wholeLayout, "");
        let request = requestAnimationFrame(() => {
            request = requestAnimationFrame(() => {
                element.current?.removeAttribute(_wholeLayout);
            });
        });
        return () => {
            cancelAnimationFrame(request);
        };
    }, []);
    return element;
}