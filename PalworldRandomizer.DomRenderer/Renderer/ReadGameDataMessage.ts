import type { GameDataState } from "../UI/Host/GameDataState.js";
import type { GameFileState } from "../UI/Host/GameFileState.js";

/** What .NET tells about a request. */
interface IGameDataMessage {
    /** The number of the request. */
    readonly Request: number;

    /** How far the request is. */
    readonly State: GameDataState;
}

/** The fields of a message by their names. */
type Fields = ReadonlyMap<string, unknown>;

/** Every state of a file. */
const _fileStates: Readonly<Record<GameFileState, true>> = {
    Passed: true, Unreadable: true, OutOfDate: true, NotTested: true, Unopened: true,
};

/** Whether the value is a number. */
function IsNumber(value: unknown): value is number {
    return typeof value === "number";
}

/** Whether the value is a text. */
function IsText(value: unknown): value is string {
    return typeof value === "string";
}

/** Whether the value is a text or null. */
function IsTextOrNull(value: unknown): value is string | null {
    return value === null || IsText(value);
}

/** Whether the value is the state of a file. */
function IsFileState(value: unknown): value is GameFileState {
    return IsText(value) && Object.hasOwn(_fileStates, value);
}

/** The fields of the JSON object in the text. */
function FieldsIn(text: string): Fields {
    const message: unknown = JSON.parse(text);

    if (typeof message !== "object" || message === null) {
        throw new TypeError("It holds no object.");
    }

    return new Map<string, unknown>(Object.entries(message));
}

/** The value of the field, which has to pass the check. */
function ValueOf<Value>(fields: Fields, name: string, isValue: (value: unknown) => value is Value): Value {
    const value = fields.get(name);

    if (!isValue(value)) {
        throw new TypeError(`The field ${name} is missing or wrong.`);
    }

    return value;
}

/** The state that the fields describe. */
function StateIn(fields: Fields): GameDataState {
    const kind = ValueOf(fields, "Kind", IsText);

    switch (kind) {
        case "Testing":
            return { Kind: "Testing" };
        case "Refused":
            return {
                Kind: "Refused",
                Archive: ValueOf(fields, "Archive", IsFileState),
                Mappings: ValueOf(fields, "Mappings", IsFileState),
                GameVersion: ValueOf(fields, "GameVersion", IsTextOrNull),
                Error: ValueOf(fields, "Error", IsText),
            };
        case "Loading":
            return { Kind: "Loading", GameVersion: ValueOf(fields, "GameVersion", IsText) };
        case "Ready":
            return { Kind: "Ready", GameVersion: ValueOf(fields, "GameVersion", IsText) };
        case "LoadingFailed":
            return {
                Kind: "LoadingFailed",
                GameVersion: ValueOf(fields, "GameVersion", IsText),
                Error: ValueOf(fields, "Error", IsText),
            };
        default:
            throw new TypeError(".NET has no state of this kind.");
    }
}

/** Reads the JSON text in which .NET tells a state of a request. Throws an error with the text when it holds none. */
export function ReadGameDataMessage(text: string): IGameDataMessage {
    try {
        const fields = FieldsIn(text);
        return { Request: ValueOf(fields, "Request", IsNumber), State: StateIn(fields) };
    } catch (error: unknown) {
        throw new Error(`.NET sent a message that is no state: ${text}\n${String(error)}`, { cause: error });
    }
}