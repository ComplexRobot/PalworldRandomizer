import { HasModifier } from "../Shortcuts/KeyPress.ts";
import { ScrollWindowTo } from "./ScrollWindowTo.ts";
import { WatchEvents } from "./WatchEvents.ts";

/** The number of tiles that stand beside each other in a full line. */
function ColumnCount(tiles: readonly HTMLElement[]): number {
    const lines = tiles.map(tile => tile.getBoundingClientRect().top);
    return lines.filter(line => line === lines[0]).length;
}

/** How many places in the order of the tiles the key moves the focus, below 0 for back, or undefined for no arrow. */
function StepOf(key: string, tiles: readonly HTMLElement[]): number | undefined {
    switch (key) {
        case "ArrowLeft":
            return -1;
        case "ArrowRight":
            return 1;
        case "ArrowUp":
            return -ColumnCount(tiles);
        case "ArrowDown":
            return ColumnCount(tiles);
        default:
            return undefined;
    }
}

/** The tile to which the key press moves the focus, past the disabled ones, or undefined when it moves none. */
function TileAfterKey(grid: HTMLElement, press: KeyboardEvent): HTMLElement | undefined {
    const tiles = Array.from(grid.querySelectorAll("button"));
    const step = HasModifier(press) ? undefined : StepOf(press.key, tiles);

    if (step === undefined) {
        return undefined;
    }

    const start = tiles.findIndex(tile => tile === press.target);
    const reached = tiles.filter((tile, place) =>
        !tile.disabled && (place - start) % step === 0 && (place - start) / step > 0);
    return reached.at(step > 0 ? 0 : -1);
}

/**
 * Has the arrow keys move the focus from tile to tile in the grid, until the returned call. Each tile is a button. At
 * an edge of the grid, the key scrolls the page. The page shows the whole tile that an arrow key or the Tab key
 * reaches, because Firefox does not scroll by itself to a control of which a part shows already.
 */
export function WatchTileKeys(grid: HTMLElement): () => void {
    const endKeys = WatchEvents(grid, "keydown", press => {
        const tile = TileAfterKey(grid, press);

        if (tile !== undefined) {
            press.preventDefault();
            tile.focus({ preventScroll: true });
            ScrollWindowTo(tile);
        }
    });
    const endTab = WatchEvents(grid, "keyup", press => {
        // The Tab key with Control changes the tab of the app, whose page stays where it was.
        if (press.key === "Tab" && !press.ctrlKey && press.target instanceof Element) {
            ScrollWindowTo(press.target);
        }
    });
    return () => {
        endKeys();
        endTab();
    };
}