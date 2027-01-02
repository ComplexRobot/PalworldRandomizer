import { FieldsOf, IsText, ValueOf } from "../../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import type { IProbeLine } from "./IProbeLine.ts";
import type { IWindowState } from "./IWindowState.ts";
import { ReadAnswer } from "./ReadAnswer.ts";

/** The line in the text, whose state the function reads. Throws for one with a missing or a wrong field. */
export function ReadProbeLine(text: string, readState: (value: unknown) => IWindowState): IProbeLine {
    const line: unknown = JSON.parse(text);
    const fields = FieldsOf(line);

    if ("State" in fields) {
        return { State: readState(fields.State) };
    }

    if ("Source" in fields) {
        return { Source: ValueOf(fields, "Source", IsText) };
    }

    return ReadAnswer(fields);
}