/**
 * A value in the JSON text of a file. Each method that reads it fails with the file and the field when the value is not
 * what the caller expects there.
 */
export class JsonValue {
    /** The path of the file, or what else holds the JSON text. */
    private readonly _source: string;

    /** The value, as JSON.parse gives it. */
    private readonly _value: unknown;

    /** The names of the fields that lead to the value, and the numbers of the items of lists on the way. */
    private readonly _path: readonly string[];

    /** Names the source of the value and the way to it. */
    private constructor(source: string, value: unknown, path: readonly string[]) {
        this._source = source;
        this._value = value;
        this._path = path;
    }

    /** The value that the JSON text of the source describes. */
    public static Parse(source: string, text: string): JsonValue {
        try {
            return new JsonValue(source, JSON.parse(text), []);
        } catch (error: unknown) {
            throw new Error(`${source} holds no JSON.`, { cause: error });
        }
    }

    /** The value of the field, which must be there. */
    public Field(name: string): JsonValue {
        const field = this.OptionalField(name);

        if (field === null) {
            throw this.Below(name, undefined).Unexpected("there");
        }

        return field;
    }

    /** The value of the field, or null when the object has no field of the name. */
    public OptionalField(name: string): JsonValue | null {
        const field = this.Entries().find(([key]) => key === name);
        return field === undefined ? null : this.Below(...field);
    }

    /** The values of all fields, by their names. */
    public Fields(): ReadonlyMap<string, JsonValue> {
        return new Map(this.Entries().map(([name, field]) => [name, this.Below(name, field)] as const));
    }

    /** The items of the list. */
    public Items(): readonly JsonValue[] {
        if (!Array.isArray(this._value)) {
            throw this.Unexpected("a list");
        }

        return this._value.map((item: unknown, index) => this.Below(String(index), item));
    }

    /** The text. */
    public Text(): string {
        if (typeof this._value !== "string") {
            throw this.Unexpected("a text");
        }

        return this._value;
    }

    /** The number. */
    public Count(): number {
        if (typeof this._value !== "number") {
            throw this.Unexpected("a number");
        }

        return this._value;
    }

    /** Whether the value is null. */
    public IsNull(): boolean {
        return this._value === null;
    }

    /** Whether the value is a text. */
    public IsText(): boolean {
        return typeof this._value === "string";
    }

    /** The names and values of the fields of the object. */
    private Entries(): readonly (readonly [string, unknown])[] {
        if (typeof this._value !== "object" || this._value === null || Array.isArray(this._value)) {
            throw this.Unexpected("an object");
        }

        return Object.entries(this._value);
    }

    /** The value one step below this one. */
    private Below(name: string, value: unknown): JsonValue {
        return new JsonValue(this._source, value, [...this._path, name]);
    }

    /** The error for a value that is not what the reader expects. */
    private Unexpected(expected: string): Error {
        const place = this._path.length === 0 ? "the whole text" : `the field ${this._path.join(" > ")}`;
        return new Error(`${this._source}: ${place} is not ${expected}.`);
    }
}