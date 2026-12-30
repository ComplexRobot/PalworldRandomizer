import {
    FieldsOf, IsNumber, IsText, ValueOf,
} from "../../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import type { IProbeLine } from "./IProbeLine.ts";
import { ReadWindowState } from "./ReadWindowState.ts";

/** The line in the text. Throws for one with a missing or a wrong field. */
export function ReadProbeLine(text: string): IProbeLine {
    const line: unknown = JSON.parse(text);
    const fields = FieldsOf(line);

    if ("State" in fields) {
        return { State: ReadWindowState(fields.State) };
    }

    if ("Source" in fields) {
        return { Source: ValueOf(fields, "Source", IsText) };
    }

    const number = ValueOf(fields, "Id", IsNumber);
    return "Error" in fields ? { Id: number, Error: ValueOf(fields, "Error", IsText) }
        : { Id: number, Value: ValueOf(fields, "Value", IsText) };
}