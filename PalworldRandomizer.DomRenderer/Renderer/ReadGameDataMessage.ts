import type { GameDataState } from "../UI/Host/GameDataState.js";
import type { GameFileState } from "../UI/Host/GameFileState.js";
import { FieldsOf, IsNumber, IsText, IsTextOrNull, type MessageFields, ValueOf } from "./MessageFields.ts";
import { ReadGameLists } from "./ReadGameLists.ts";

/** What .NET tells about a request. */
interface IGameDataMessage {
    /** The number of the request. */
    readonly Request: number;

    /** How far the request is. */
    readonly State: GameDataState;
}

/** The most characters of a message that its error repeats, because the lists of a game make a message long. */
const _mostCharacters = 1000;

/** Every state of a file. */
const _fileStates: Readonly<Record<GameFileState, true>> = {
    Passed: true, Unreadable: true, OutOfDate: true, NotTested: true, Unopened: true,
};

/** Whether the value is the state of a file. */
function IsFileState(value: unknown): value is GameFileState {
    return IsText(value) && Object.hasOwn(_fileStates, value);
}

/** The state that the fields describe. */
function StateIn(fields: MessageFields): GameDataState {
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
            return {
                Kind: "Ready",
                GameVersion: ValueOf(fields, "GameVersion", IsText),
                Lists: ReadGameLists(fields.get("Lists")),
            };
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

/**
 * Reads the JSON text in which .NET tells a state of a request. Throws an error with the start of the text when it
 * holds none.
 */
export function ReadGameDataMessage(text: string): IGameDataMessage {
    try {
        const fields = FieldsOf(JSON.parse(text));
        return { Request: ValueOf(fields, "Request", IsNumber), State: StateIn(fields) };
    } catch (error: unknown) {
        const start = text.slice(0, _mostCharacters);
        throw new Error(`.NET sent a message that is no state: ${start}\n${String(error)}`, { cause: error });
    }
}