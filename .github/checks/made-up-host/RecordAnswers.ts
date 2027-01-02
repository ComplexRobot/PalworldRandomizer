import type { IGameLists } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameLists.js";
import type { IUIHost } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IUIHost.js";
import { IsObject } from "./IsObject.ts";
import { ListKinds } from "./ListKinds.ts";

/** Takes the kind of an answer, such as GameFiles.Check gives Missing. */
type Note = (kind: string) => void;

/** The members whose text is one of a fixed set, so that the kind of the answer names it. */
const _fixedTexts: readonly string[] = ["GameFiles.Check"];

/** The fields whose text is one of a fixed set. */
const _fixedFields: readonly string[] = ["Archive", "Kind", "Mappings", "Obstacle", "Reason"];

/** The fields that an answer has in any case. ListKinds tells the kinds of the lists. */
const _plainFields: readonly string[] = ["Files", "Lists", "Place"];

/** Whether the state of a request has the lists of a loaded game. */
function HasLists(state: unknown): state is { readonly Lists: IGameLists } {
    return IsObject(state) && IsObject(state.Lists);
}

/** Whether the value is a function. */
function IsFunction(value: unknown): value is (...given: readonly unknown[]) => unknown {
    return typeof value === "function";
}

/** The kind of a single value. A text counts by itself when it is one of a fixed set. */
function KindOfValue(value: unknown, isFixed: boolean): string {
    if (typeof value === "string") {
        return isFixed ? value : "a text";
    }

    if (typeof value === "number") {
        return "a number";
    }

    return IsFunction(value) ? "a function" : String(value);
}

/** The kind of an object: a picture, a file, or its fields. */
function KindOfObject(value: Readonly<Record<string, unknown>>): string {
    if (value instanceof Blob) {
        return "a picture";
    }

    if (typeof value.Text === "string") {
        return "a file";
    }

    return Object.entries(value).filter(([field]) => !_plainFields.includes(field)).map(([field, part]) => {
        const kind = part instanceof Error ? "an error" : KindOfValue(part, _fixedFields.includes(field));
        return field === "Kind" ? kind : `${field} ${kind}`;
    }).join(", ");
}

/** The kind of what the member of the host gives or tells. */
function KindOf(member: string, value: unknown): string {
    return IsObject(value) ? KindOfObject(value) : KindOfValue(value, _fixedTexts.includes(member));
}

/** Notes each value that the host hands the callback. */
function RecordCallback(member: string, callback: (...given: readonly unknown[]) => unknown, note: Note) {
    return (...given: readonly unknown[]): unknown => {
        given.forEach(value => {
            note(`${member} tells ${KindOf(member, value)}`);

            if (HasLists(value)) {
                ListKinds(value.Lists).forEach(kind => {
                    note(`${member} lists ${kind}`);
                });
            }
        });
        return callback(...given);
    };
}

/** Notes what the call gives, now or once its promise settles. */
function RecordResult(member: string, result: unknown, note: Note): unknown {
    /** Notes the value. A call that gives nothing answers nothing. */
    function NoteValue(value: unknown): void {
        if (value !== undefined) {
            note(`${member} gives ${KindOf(member, value)}`);
        }
    }

    if (!(result instanceof Promise)) {
        NoteValue(result);
        return result;
    }

    return result.then((value: unknown) => {
        NoteValue(value);
        return value;
    }, (error: unknown) => {
        note(`${member} fails`);
        throw error;
    });
}

/** The part of the host with the name, which notes the kind of each answer of its members. */
function RecordPart(name: string, part: object, note: Note): object {
    const functions = new Map<string | symbol, unknown>();
    return new Proxy(part, {
        /**
         * Gives the member. A value is an answer by itself, and a function answers each call. A function stays the same
         * one, because React subscribes anew to another one.
         */
        get(target, key) {
            const value: unknown = Reflect.get(target, key);
            const member = `${name}.${String(key)}`;

            if (!IsFunction(value)) {
                note(`${member} is ${KindOfValue(value, true)}`);
                return value;
            }

            const recorded = functions.get(key) ?? ((...given: readonly unknown[]): unknown => {
                const taken = given.map(one => IsFunction(one) ? RecordCallback(member, one, note) : one);
                return RecordResult(member, Reflect.apply(value, target, taken), note);
            });
            functions.set(key, recorded);
            return recorded;
        },
    });
}

/**
 * The host with the same answers, which hands note the kind of each one that something asks for. Two answers are of one
 * kind when they differ only in a text, a number or a picture that a test chooses.
 */
export function RecordAnswers(host: IUIHost, note: Note): IUIHost {
    const parts = new Map<string | symbol, object>();
    return new Proxy(host, {
        /** Gives the part of the host, which stays the same one. */
        get(target, key) {
            const part: unknown = Reflect.get(target, key);
            const name = String(key);

            if (IsObject(part)) {
                const recorded = parts.get(key) ?? RecordPart(name, part, note);
                parts.set(key, recorded);
                return recorded;
            }

            if (!IsFunction(part)) {
                note(`${name} is ${KindOfValue(part, true)}`);
            }

            return part;
        },
    });
}