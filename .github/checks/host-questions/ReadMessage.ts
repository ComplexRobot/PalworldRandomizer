import {
    FieldsOf, IsNumber, IsText, IsTextOrNull, type MessageFields, ValueOf,
} from "../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import type { FileAccess } from "../made-up-host/FileAccess.ts";
import type { Deed } from "./Deed.ts";
import type { IAnswer } from "./IAnswer.ts";
import type { PageMessage } from "./PageMessage.ts";

/** What the system can let the app do with a settings file. */
const _accesses: readonly FileAccess[] = ["Free", "ReadOnly", "FullDisk", "Locked"];

/** Whether the value is a list of texts. */
export function IsTextList(value: unknown): value is readonly string[] {
    return Array.isArray(value) && value.every(IsText);
}

/** Whether the value names what the system lets the app do. */
function IsAccess(value: unknown): value is FileAccess {
    return _accesses.some(access => access === value);
}

/** The deed in the fields. Throws for one of an unknown kind and for one with a missing or a wrong field. */
function ReadDeed(fields: MessageFields): Deed {
    const { Kind: kind } = fields;

    switch (kind) {
        case "SetAccess":
            return { Kind: kind, File: ValueOf(fields, "File", IsText), Access: ValueOf(fields, "Access", IsAccess) };
        case "Replace":
        case "Remove":
        case "PickDropped":
            return { Kind: kind, File: ValueOf(fields, "File", IsText) };
        case "Drag":
        case "Drop":
            return { Kind: kind, Files: ValueOf(fields, "Files", IsTextList) };
        case "PlanDialog":
            return { Kind: kind, File: ValueOf(fields, "File", IsTextOrNull) };
        case "Leave":
        case "LockIcon":
        case "EndDotNet":
            return { Kind: kind };
        default:
            throw new TypeError(`The page asked for an unknown deed: ${JSON.stringify(fields)}`);
    }
}

/** The answer in the value. JSON leaves out an answer that is undefined, which counts as null. */
function ReadAnswer(value: unknown): IAnswer {
    const fields = FieldsOf(value);
    return {
        Name: ValueOf(fields, "Name", IsText), Answer: fields.Answer ?? null,
        Failure: ValueOf(fields, "Failure", IsTextOrNull), Milliseconds: ValueOf(fields, "Milliseconds", IsNumber),
        Limit: ValueOf(fields, "Limit", IsNumber),
    };
}

/** The message of the page in the value. Throws for an unknown kind and for a missing or a wrong field. */
export function ReadMessage(value: unknown): PageMessage {
    const fields = FieldsOf(value);
    const { Kind: kind } = fields;

    switch (kind) {
        case "Begin":
        case "ReadLog":
        case "ReadOpenedPage":
        case "ReadTitle":
        case "Kept":
            return { Kind: kind };
        case "Do":
            return { Kind: kind, Deed: ReadDeed(FieldsOf(fields.Deed)) };
        case "Answered": {
            const pair = FieldsOf(fields.Pair);
            return {
                Kind: kind, Pair: { Real: ReadAnswer(pair.Real), MadeUp: ReadAnswer(pair.MadeUp) },
                Next: ValueOf(fields, "Next", IsTextOrNull),
            };
        }
        case "End":
            return { Kind: kind, Kinds: ValueOf(fields, "Kinds", IsTextList) };
        default:
            throw new TypeError(`The page sent an unknown message: ${JSON.stringify(value)}`);
    }
}