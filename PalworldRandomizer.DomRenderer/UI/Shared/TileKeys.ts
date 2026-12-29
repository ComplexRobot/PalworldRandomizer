import { HasModifier } from "../Shortcuts/KeyPress.ts";
import { ScrollWindowTo } from "./ScrollWindowTo.ts";
import { WatchEvents } from "./WatchEvents.ts";

/** The number of tiles in a full line, by their places, because the browser lays out only the tiles near the view. */
function ColumnCount(grid: HTMLElement): number {
    const lines = Array.from(grid.children, place => place.getBoundingClientRect().top);
    return lines.filter(line => line === lines[0]).length;
}

/** How many tiles of the grid the key moves the focus onwards, below 0 for back, or undefined for no arrow. */
function StepOf(key: string, grid: HTMLElement): number | undefined {
    switch (key) {
        case "ArrowLeft":
            return -1;
        case "ArrowRight":
            return 1;
        case "ArrowUp":
            return -ColumnCount(grid);
        case "ArrowDown":
            return ColumnCount(grid);
        default:
            return undefined;
    }
}

/** For how many frames the page keeps showing a tile that a key reached. */
const _settlingFrames = 10;

/**
 * Scrolls to the tile, and again in each of the next frames while it has the focus. In these, the browser lays out the
 * tiles that came near the view, whose heights can move this one.
 */
function ShowTile(tile: Element, frames = _settlingFrames): void {
    ScrollWindowTo(tile);

    if (frames > 0) {
        requestAnimationFrame(() => {
            if (tile.matches(":focus")) {
                ShowTile(tile, frames - 1);
            }
        });
    }
}

/** The tile to which the key press moves the focus, past the disabled ones, or undefined when it moves none. */
function TileAfterKey(grid: HTMLElement, press: KeyboardEvent): HTMLElement | undefined {
    const tiles = Array.from(grid.querySelectorAll("button"));
    const step = HasModifier(press) ? undefined : StepOf(press.key, grid);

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
            ShowTile(tile);
        }
    });
    const endTab = WatchEvents(grid, "keyup", press => {
        // The Tab key with Control changes the tab of the app, whose page stays where it was.
        if (press.key === "Tab" && !press.ctrlKey && press.target instanceof Element) {
            ShowTile(press.target);
        }
    });
    return () => {
        endKeys();
        endTab();
    };
}