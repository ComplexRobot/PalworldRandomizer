import { InvalidMessageError } from "./InvalidMessageError.ts";

/** Checks the value at the place in a message and gives it with its type, or throws an InvalidMessageError. */
export type FieldCheck<Value> = (value: unknown, place: string) => Value;

/** The checks of the fields of one object of a message, by the name of each field. */
type ObjectChecks = Readonly<Record<string, FieldCheck<unknown>>>;

/** The values that the checks give, by the name of each field. */
type CheckedObject<Checks extends ObjectChecks> = { readonly [Name in keyof Checks]: ReturnType<Checks[Name]> };

/** The checks of the fields of each kind of object, by the tag of the kind. */
export type KindChecks = Readonly<Record<string, ObjectChecks>>;

/** An object of one of the kinds, with its tag in the field Kind and the values that the checks of its kind give. */
export type TaggedObject<Kinds extends KindChecks> = {
    readonly [Kind in Extract<keyof Kinds, string>]: { readonly Kind: Kind } & CheckedObject<Kinds[Kind]>;
}[Extract<keyof Kinds, string>];

/** The largest whole number that a C# int holds, the largest number of a node, a sequence or a count of clicks. */
const _largestInteger = 2147483647;

/** The name of the field that holds the tag of an object. */
const _kindField = "Kind";

/** The place of the whole message, which the place of each value in it starts with. */
export const MessagePlace = "message";

/** The value of the text of a message, which must be JSON. */
export function ParseMessage(message: string): unknown {
    try {
        const value: unknown = JSON.parse(message);
        return value;
    } catch (error: unknown) {
        if (error instanceof SyntaxError) {
            throw new InvalidMessageError(`The ${MessagePlace} is not JSON: ${error.message}`);
        }

        throw error;
    }
}

/** The check that a value is a text. */
export const Text: FieldCheck<string> = (value, place) => {
    if (typeof value !== "string") {
        throw Mismatch(place, "a text");
    }

    return value;
};

/** The check that a value is true or false. */
export const Flag: FieldCheck<boolean> = (value, place) => {
    if (typeof value !== "boolean") {
        throw Mismatch(place, "true or false");
    }

    return value;
};

/** The check that a value is a finite number. */
export const Finite: FieldCheck<number> = (value, place) => {
    if (typeof value !== "number" || !Number.isFinite(value)) {
        throw Mismatch(place, "a finite number");
    }

    return value;
};

/** The check that a value is a finite number of 0 or more. */
export const Size: FieldCheck<number> = (value, place) => {
    const size = Finite(value, place);

    if (size < 0) {
        throw Mismatch(place, "0 or more");
    }

    return size;
};

/** The check that a value is a whole number from 1 to the largest that a C# int holds. */
export const PositiveInteger: FieldCheck<number> = (value, place) => {
    if (typeof value !== "number" || !Number.isInteger(value) || value < 1 || value > _largestInteger) {
        throw Mismatch(place, `a whole number from 1 to ${String(_largestInteger)}`);
    }

    return value;
};

/** The check that a value is the given text or number and nothing else. */
export function Exactly<Value extends string | number>(expected: Value): FieldCheck<Value> {
    return (value, place) => {
        if (value !== expected) {
            throw Mismatch(place, JSON.stringify(expected));
        }

        return expected;
    };
}

/** The check that a value is one of the names. */
export function Choice<Name extends string>(names: readonly Name[]): FieldCheck<Name> {
    return (value, place) => {
        const name = names.find(candidate => candidate === value);

        if (name === undefined) {
            throw Mismatch(place, `one of ${names.join(", ")}`);
        }

        return name;
    };
}

/** The check that a value is a list whose items each pass the check of an item. */
export function ListOf<Item>(item: FieldCheck<Item>): FieldCheck<readonly Item[]> {
    return (value, place) => {
        if (!Array.isArray(value)) {
            throw Mismatch(place, "a list");
        }

        const items: readonly unknown[] = value;
        return items.map((entry, index) => item(entry, `${place}[${String(index)}]`));
    };
}

/** The check that a value is a list of the names, each at most once. */
export function Choices<Name extends string>(names: readonly Name[]): FieldCheck<readonly Name[]> {
    const list = ListOf(Choice(names));
    return (value, place) => {
        const choices = list(value, place);

        if (new Set(choices).size !== choices.length) {
            throw Mismatch(place, "a list without repeats");
        }

        return choices;
    };
}

/** The check that a value is an object with exactly the fields of the checks, each of which passes its check. */
export function ObjectOf<Checks extends ObjectChecks>(checks: Checks): FieldCheck<CheckedObject<Checks>> {
    return (value, place) => {
        const checked: unknown = CheckFields(value, place, checks);
        return checked as CheckedObject<Checks>;
    };
}

/** The check that a value is an object whose field Kind names one of the kinds and whose fields pass its checks. */
export function OneOf<Kinds extends KindChecks>(kinds: Kinds): FieldCheck<TaggedObject<Kinds>> {
    return (value, place) => {
        const kind = Text(Fields(value, place)[_kindField], `${place}.${_kindField}`);
        const checks = Object.hasOwn(kinds, kind) ? kinds[kind] : undefined;

        if (checks === undefined) {
            throw Mismatch(`${place}.${_kindField}`, `one of ${Object.keys(kinds).join(", ")}`);
        }

        const checked: unknown = CheckFields(value, place, { [_kindField]: Exactly(kind), ...checks });
        return checked as TaggedObject<Kinds>;
    };
}

/** The fields of a value that must be an object with exactly the fields of the checks, each passing its check. */
function CheckFields(value: unknown, place: string, checks: ObjectChecks): Readonly<Record<string, unknown>> {
    const fields = Fields(value, place);
    const unknownNames = Object.keys(fields).filter(name => !Object.hasOwn(checks, name));

    if (unknownNames.length > 0) {
        throw new InvalidMessageError(`${place} holds the unknown fields ${unknownNames.join(", ")}`);
    }

    return Object.fromEntries(Object.entries(checks).map(([name, check]) => {
        if (!Object.hasOwn(fields, name)) {
            throw new InvalidMessageError(`${place} has no field ${name}`);
        }

        return [name, check(fields[name], `${place}.${name}`)] as const;
    }));
}

/** The fields of a value that must be an object that is not a list. */
function Fields(value: unknown, place: string): Readonly<Record<string, unknown>> {
    if (typeof value !== "object" || value === null || Array.isArray(value)) {
        throw Mismatch(place, "an object");
    }

    return value as Readonly<Record<string, unknown>>;
}

/** The error of the value at the place, which is not what was expected. */
function Mismatch(place: string, expected: string): InvalidMessageError {
    return new InvalidMessageError(`${place} is not ${expected}`);
}