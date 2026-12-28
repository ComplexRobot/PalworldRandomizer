/** The fields of an object in a message by their names. */
export type MessageFields = ReadonlyMap<string, unknown>;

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

/** The fields of the value, which has to be an object. */
export function FieldsOf(value: unknown): MessageFields {
    if (typeof value !== "object" || value === null) {
        throw new TypeError("It holds no object.");
    }

    return new Map<string, unknown>(Object.entries(value));
}

/** The value of the field, which has to pass the check. */
export function ValueOf<Value>(fields: MessageFields, name: string,
    isValue: (value: unknown) => value is Value): Value {
    const value = fields.get(name);

    if (!isValue(value)) {
        throw new TypeError(`The field ${name} is missing or wrong.`);
    }

    return value;
}