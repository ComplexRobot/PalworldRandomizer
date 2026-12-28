/** The value of a JSON text, which has to be an object. Throws when it is none. */
export function JsonObject(value: unknown): object {
    if (typeof value !== "object" || value === null || Array.isArray(value)) {
        throw new Error("It holds no JSON object.");
    }

    return value;
}

/** The object that the saved text holds, an empty one when nothing is saved. Throws when the text holds none. */
export function ParsedSettings(text: string | null): object {
    return JsonObject(text === null ? {} : JSON.parse(text));
}