import type { App } from "../driver/App.ts";
import type { DraggedValue } from "../driver/DraggedValue.ts";
import type { IDragSource } from "../driver/IDragSource.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import type { Stage } from "../driver/Stage.ts";
import type { GameFileNames } from "../driver/UserData.ts";
import { LookFor } from "../driver/Waits.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** What the error log says about files that are not those of the game, such as the one that DropFile drops. */
export const RefusedFiles = "GameFileException: The archive is ";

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

/** Presses in the window of another program, which holds the value, and moves until the system carries it. */
async function PickUp(source: IDragSource, app: App, value: DraggedValue): Promise<void> {
    const [left, top] = await source.Show(value);
    await app.Input({ Move: [left, top] }, { Down: 1 }, ...[5, 10, 15, 20].flatMap(way =>
        [{ Pause: 1 }, { Move: [left + way, top] as const }]));
    await source.WaitForDrag();
}

/** Drags the file from the window of another program to the element, and drops it once the page marks the box. */
export async function DropFrom(source: IDragSource, app: App, file: string, selector: string,
    box: string | null): Promise<void> {
    const goal = await app.Spot(selector);
    const archive = box === null ? await app.Spot(BoxOf("Archive")) : null;
    await PickUp(source, app, { File: file });

    // The page hears of a drag from its first moves on. Beside the boxes only the end of a mark tells that it did.
    if (archive !== null) {
        await HoldOver(app, archive, "Archive");
    }

    await HoldOver(app, goal, box);

    // WebKit on macOS tells the system with one move what the page answered to the one before. A release between the
    // two drops nothing.
    if (process.platform === "darwin") {
        await app.Input({ Move: [goal[0] + 2, goal[1]] }, { Pause: 4 }, { Move: [goal[0] + 3, goal[1]] });
        await app.Settled();
    }

    await app.Input({ Up: 1 });
    await source.End();
}

/** Does the same with a file that is none of the game. */
export function DropFile(stage: Stage, app: App, selector: string, box: string | null): Promise<void> {
    return DropFrom(stage.Source, app, stage.OtherFile(), selector, box);
}

/** Drops the value from the window of another program on the element of the class once the page hears it there. */
export async function DropOn(stage: Stage, app: App, value: DraggedValue, className: string): Promise<void> {
    const [left, top] = await app.Spot(`.${className}`);
    await app.Page(() => {
        probe.Heard.length = 0;
    });
    await PickUp(stage.Source, app, value);
    let step = 0;
    await LookFor(`a drag that the page hears over ${className}`, async () => {
        step++;
        await app.Input({ Move: [left + step % 2, top] });
        await app.Settled();
        return app.Page((wanted: string) => {
            const last = probe.Heard.findLast(event => event.Type === "dragenter");
            return last?.Target.includes(wanted) === true;
        }, className);
    });
    await app.Input({ Up: 1 });
    await stage.Source.End();
}