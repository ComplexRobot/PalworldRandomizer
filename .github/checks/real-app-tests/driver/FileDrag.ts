import type { App } from "./App.ts";
import type { IDragSource } from "./IDragSource.ts";
import { Limits } from "./Limits.ts";

/** The names of the boxes for the files of the game in the page. */
type FileBox = "Archive" | "Mappings";

/** How far the first moves take the pointer from the press, so that the other program starts its drag. */
const _firstMoves = [5, 10, 15, 20] as const;

/** The milliseconds between two moves, in which the web view tells the page of the first one. */
const _movePause = 4;

/**
 * Drags the file from the window of another program over the box, and lets go there. The pointer goes back and forth by
 * a pixel until the page marks the box, because a web view tells the page of a drag only after a few moves (#729).
 */
export async function DropFile(app: App, source: IDragSource, file: string, box: FileBox): Promise<void> {
    const [fromX, fromY] = await source.Show({ File: file });
    const [left, top] = await app.Spot(`[data-game-file=${box}] .text-box`);
    await app.Input({ Move: [fromX, fromY] }, { Down: 1 },
        ..._firstMoves.flatMap(way => [{ Pause: 1 }, { Move: [fromX + way, fromY] }] as const));
    const end = performance.now() + Limits.Step;
    let isMarked = false;

    for (let count = 0; !isMarked; count++) {
        if (performance.now() > end) {
            throw new Error(`The page never marked the box ${box} under the dragged file.`);
        }

        await app.Input({ Move: [left + count % 2, top] }, { Pause: _movePause });
        await app.Settled();
        isMarked = await app.Page(name => document.querySelector("[data-dragged-over=true]")
            ?.getAttribute("data-game-file") === name, box);
    }

    // WebKit on macOS tells the system with one move what the page answered to the one before. A release between the
    // two drops nothing.
    await app.Input({ Move: [left + 2, top] }, { Pause: _movePause }, { Move: [left + 3, top] });
    await app.Settled();
    await app.Input({ Up: 1 });
    await source.End();
}