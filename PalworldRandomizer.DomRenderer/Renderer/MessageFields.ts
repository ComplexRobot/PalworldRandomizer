/** The fields of an object in a message by their names. */
export type MessageFields = Readonly<Record<string, unknown>>;

/** Whether the value is a number. */
export function IsNumber(value: unknown): value is number {
    return typeof value === "number";
}

/** Whether the value is a text. */
export function IsText(value: unknown): value is string {
    return typeof value === "string";
}

/** Whether the value is a text or null. */
export function IsTextOrNull(value: unknown): value is string | null {
    return value === null || IsText(value);
}

/** Whether the value is an object. */
function IsObject(value: unknown): value is MessageFields {
    return typeof value === "object" && value !== null;
}

/**
 * The fields of the value, which has to be an object. It is that object itself, because a copy of every object takes
 * much of the time in which the page reads the lists of a game.
 */
export function FieldsOf(value: unknown): MessageFields {
    if (!IsObject(value)) {
        throw new TypeError("It holds no object.");
    }

    return value;
}

/** The value of the field, which has to pass the check. */
export function ValueOf<Value>(fields: MessageFields, name: string,
    isValue: (value: unknown) => value is Value): Value {
    const value = fields[name];

    if (!isValue(value)) {
        throw new TypeError(`The field ${name} is missing or wrong.`);
    }

    return value;
}