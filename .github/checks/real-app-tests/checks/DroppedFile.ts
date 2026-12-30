import type { App } from "../driver/App.ts";
import type { Stage } from "../driver/Stage.ts";
import type { GameFileNames } from "../driver/UserData.ts";
import { LookFor } from "../driver/Waits.ts";

/** The box of the file. */
export function BoxOf(name: keyof typeof GameFileNames): string {
    return `[data-game-file=${name}] .text-box`;
}

/** Moves the dragged file around the point until the page marks the box as the one that takes it. */
async function HoldOver(app: App, [left, top]: readonly [number, number], box: string | null): Promise<void> {
    let step = 0;
    await LookFor(`a mark at ${box ?? "no box"} while a file is over it`, async () => {
        step++;
        await app.Input({ Move: [left + step % 2, top] });
        await app.Settled();
        return app.Page((wanted: string | null) => (document.querySelector("[data-dragged-over=true]")
            ?.getAttribute("data-game-file") ?? null) === wanted, box);
    });
}

/** Drags the other file from the window of another program to the element, and drops it once the page marks the box. */
export async function DropFile(stage: Stage, app: App, selector: string, box: string | null): Promise<void> {
    const file = stage.OtherFile();
    const [left, top] = await app.Spot(selector);
    const [fromLeft, fromTop] = await stage.Source.Show({ File: file });
    await app.Input({ Move: [fromLeft, fromTop] }, { Down: 1 }, ...[5, 10, 15, 20].flatMap(way =>
        [{ Pause: 1 }, { Move: [fromLeft + way, fromTop] as const }]));
    await stage.Source.WaitForDrag();

    // The page hears of a drag from its first moves on. Beside the boxes only the end of a mark tells that it did.
    if (box === null) {
        await HoldOver(app, await app.Spot(BoxOf("Archive")), "Archive");
    }

    await HoldOver(app, [left, top], box);
    await app.Input({ Up: 1 });
    await stage.Source.End();
}