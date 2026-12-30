import { IsText } from "../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import { IsObject } from "../made-up-host/IsObject.ts";
import type { MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";
import type { Situation } from "./Situation.ts";

/** What the driver of the app tells the script of the questions at the start of the page. */
export interface IQuestionStart {
    /** Where the host runs. */
    readonly System: MadeUpSystem;

    /** What the start meets, or that this visit only has the browser remember two files for the next one. */
    readonly Situation: Situation | "VisitBefore";

    /** The start of the path of each file of the questions, which ends with the separator. It is empty in a browser. */
    readonly Folder: string;
}

/** Whether the value is what the driver tells at the start. */
export function IsQuestionStart(value: unknown): value is IQuestionStart {
    return IsObject(value) && ["System", "Situation", "Folder"].every(field => IsText(value[field]));
}