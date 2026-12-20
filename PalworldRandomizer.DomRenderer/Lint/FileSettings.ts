import type { Rule } from "eslint";

/** The values that `.editorconfig` gives one file, by key, as the editorconfig package reads them. */
type SettingValues = Readonly<Record<string, unknown>>;

/** Reads the values that `.editorconfig` gives the file at the path. */
export type ReadSettings = (path: string) => SettingValues;

/** A lint rule whose options come from the EditorConfig settings of the file it checks. */
export interface ISettingRule {
    /** The name of the rule after the prefix editorconfig/. */
    readonly Name: string;

    /** The EditorConfig keys that the rule reads. */
    readonly Keys: readonly string[];

    /** The metadata of the rule, without options, since the settings of each file give them. */
    readonly Meta: Rule.RuleMetaData;

    /** Creates the listeners of the rule for one file from its context and its settings. */
    readonly Create: (context: Rule.RuleContext, settings: FileSettings) => Rule.RuleListener;
}

/** The failure to read a key that `.editorconfig` leaves out or gives a value that its lint rule does not support. */
export class SettingError extends Error {
}

/** The EditorConfig settings of one file, each read with a check that `.editorconfig` gives it a supported value. */
export class FileSettings {
    /** The path of the file. */
    private readonly _path: string;

    /** The values that `.editorconfig` gives the file, by key. */
    private readonly _values: SettingValues;

    /** Reads the settings of the file at the path. */
    public constructor(path: string, read: ReadSettings) {
        this._path = path;
        this._values = read(path);
    }

    /** The keys that `.editorconfig` gives the file. */
    public Keys(): readonly string[] {
        return Object.keys(this._values);
    }

    /** Reads the key, whose value must be one of the choices. */
    public Choice<Value extends string>(key: string, choices: readonly Value[]): Value {
        return this.Lookup(key, new Map(choices.map(choice => [choice, choice] as const)));
    }

    /** Reads the key, whose value must be a name in the table, and gives what the table holds for that name. */
    public Lookup<Value>(key: string, table: ReadonlyMap<string, Value>): Value {
        const value = this.Read(key);
        const named = typeof value === "string" ? table.get(value) : undefined;

        if (named === undefined) {
            throw this.Unsupported(key, value, `one of ${[...table.keys()].join(", ")}`);
        }

        return named;
    }

    /** Reads the key, whose value must be a whole number above zero. */
    public Count(key: string): number {
        const value = this.Read(key);

        if (typeof value !== "number" || !Number.isInteger(value) || value < 1) {
            throw this.Unsupported(key, value, "a whole number above zero");
        }

        return value;
    }

    /** Reads the key, whose value must be true or false. */
    public Flag(key: string): boolean {
        const value = this.Read(key);

        if (typeof value !== "boolean") {
            throw this.Unsupported(key, value, "true or false");
        }

        return value;
    }

    /** Reads the key, whose value must be true, the only value that the lint rule of the key supports. */
    public RequireTrue(key: string): void {
        if (!this.Flag(key)) {
            throw this.Unsupported(key, false, "true, the only value its lint rule supports");
        }
    }

    /** Reads the value of the key, which `.editorconfig` must set for the file. */
    private Read(key: string): unknown {
        const value = this._values[key];

        if (value === undefined || value === "unset") {
            throw new SettingError(`.editorconfig gives ${this._path} no value for ${key}, which a lint rule reads`);
        }

        return value;
    }

    /** The error for a key whose value is not one that the lint rules support. */
    private Unsupported(key: string, value: unknown, expected: string): SettingError {
        return new SettingError(`.editorconfig gives ${this._path} ${key} = ${String(value)}, not ${expected}`);
    }
}