import type { GameFileName } from "../Host/GameFileName.js";
import type { IPoint } from "../Shared/IPoint.ts";
import { GameFileNames } from "./GameFileNames.ts";

/** The file whose box lies at the place of the page, also below another part of the page, or null when none does. */
export function BoxAt(place: IPoint): GameFileName | null {
    const elements = document.elementsFromPoint(place.Left, place.Top);
    return GameFileNames.find(name => elements.some(element => element.matches(`[data-game-file=${name}]`))) ?? null;
}