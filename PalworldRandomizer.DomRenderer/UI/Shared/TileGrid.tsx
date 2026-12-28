import { type ReactNode, useLayoutEffect, useRef } from "react";
import { WatchTileKeys } from "./TileKeys.ts";

/** What a grid of tiles shows. */
interface ITileGridProperties {
    /** The tiles in their order, each a list item with a key of its own and one button. */
    readonly children: ReactNode;
}

/**
 * A grid with hundreds of tiles in a page that scrolls, as many beside each other as its width allows. The Tab key
 * reaches each tile, and the arrow keys go to the one beside, above or below.
 */
export function TileGrid(properties: ITileGridProperties): ReactNode {
    const grid = useRef<HTMLUListElement>(null);
    useLayoutEffect(() => grid.current === null ? undefined : WatchTileKeys(grid.current), []);
    return <ul className="tile-grid" ref={grid}>{properties.children}</ul>;
}