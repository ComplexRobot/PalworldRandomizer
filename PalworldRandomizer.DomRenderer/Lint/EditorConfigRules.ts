import stylistic, { type UnprefixedRuleOptions } from "@stylistic/eslint-plugin";
import { parseSync } from "editorconfig";
import type { ESLint, Linter, Rule } from "eslint";

/** The values that `.editorconfig` gives one file, by key, as the editorconfig package reads them. */
type SettingValues = Readonly<Record<string, unknown>>;

/** A lint rule whose options come from the EditorConfig settings of the file it checks. */
interface ISettingRule {
    /** The name of the rule after the prefix editorconfig/. */
    readonly Name: string;

    /** The EditorConfig keys that the rule reads. */
    readonly Keys: readonly string[];

    /** The metadata of the rule, without options, since the settings of each file give them. */
    readonly Meta: Rule.RuleMetaData;

    /** Creates the listeners of the rule for one file from its context and its settings. */
    readonly Create: (context: Rule.RuleContext, settings: FileSettings) => Rule.RuleListener;
}

/** The EditorConfig settings of one file, each read with a check that `.editorconfig` gives it a supported value. */
class FileSettings {
    /** The path of the file. */
    private readonly _path: string;

    /** The values that `.editorconfig` gives the file, by key. */
    private readonly _values: SettingValues;

    /** Keeps the values that `.editorconfig` gives the file at the path. */
    private constructor(path: string, values: SettingValues) {
        this._path = path;
        this._values = values;
    }

    /** The settings of the file at the path, after a check that every key they hold is one a setting rule reads. */
    public static For(path: string): FileSettings {
        const read = _settingsByPath.get(path);

        if (read !== undefined) {
            return read;
        }

        const values: SettingValues = parseSync(path);
        const unknownKeys = Object.keys(values).filter(key => !_knownKeys.has(key));

        if (unknownKeys.length > 0) {
            throw new Error(`.editorconfig gives ${path} the keys ${unknownKeys.join(", ")}, which no lint rule reads`);
        }

        const settings = new FileSettings(path, values);
        _settingsByPath.set(path, settings);
        return settings;
    }

    /** Reads the key, whose value must be one of the choices. */
    public Choice<Value extends string>(key: string, choices: readonly Value[]): Value {
        const value = this.Read(key);
        const choice = choices.find(candidate => candidate === value);

        if (choice === undefined) {
            throw this.Unsupported(key, value, `one of ${choices.join(", ")}`);
        }

        return choice;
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

    /** Reads the key, whose value must be off or a whole number above zero, and gives null for off. */
    public LineLength(key: string): number | null {
        return this.Read(key) === "off" ? null : this.Count(key);
    }

    /** Reads the value of the key, which `.editorconfig` must set for the file. */
    private Read(key: string): unknown {
        const value = this._values[key];

        if (value === undefined || value === "unset") {
            throw new Error(`.editorconfig gives ${this._path} no value for ${key}, which a lint rule reads`);
        }

        return value;
    }

    /** The error for a key whose value is not one that the lint rules support. */
    private Unsupported(key: string, value: unknown, expected: string): Error {
        return new Error(`.editorconfig gives ${this._path} ${key} = ${String(value)}, not ${expected}`);
    }
}

/** Makes a setting rule that runs a rule of @stylistic with the options that the settings of each file give it. */
function Wrap<Name extends keyof UnprefixedRuleOptions>(name: Name, keys: readonly string[],
    options: (settings: FileSettings) => UnprefixedRuleOptions[Name] | null): ISettingRule {
    const rule = stylistic.rules[name];
    return {
        Name: name,
        Keys: keys,
        Meta: { ...rule.meta, schema: [], defaultOptions: [] },
        Create: (context, settings) => {
            const ruleOptions = options(settings);

            if (ruleOptions === null) {
                return {};
            }

            return rule.create(Object.create(context, { options: { value: ruleOptions } }) as Rule.RuleContext);
        },
    };
}

/** The lint rule that runs the setting rule on each file with the settings of that file. */
function ToRuleModule(rule: ISettingRule): Rule.RuleModule {
    return {
        meta: rule.Meta,
        create: context => rule.Create(context, FileSettings.For(context.physicalFilename)),
    };
}

/** The setting rule that a file starts with a byte order mark exactly when its charset is utf-8-bom. */
const _byteOrderMark: ISettingRule = {
    Name: "charset",
    Keys: ["charset"],
    Meta: { type: "layout", schema: [] },
    Create: (context, settings) => {
        const wanted = settings.Choice("charset", ["utf-8", "utf-8-bom"]) === "utf-8-bom";
        return {
            Program: () => {
                if (context.sourceCode.hasBOM !== wanted) {
                    context.report({
                        loc: { line: 1, column: 0 },
                        message: wanted ? "Expected a byte order mark." : "Unexpected byte order mark.",
                    });
                }
            },
        };
    },
};

/** The setting rules. A key of `.editorconfig` that applies to TypeScript files gets its rule here. */
const _settingRules: readonly ISettingRule[] = [
    _byteOrderMark,
    Wrap("linebreak-style", ["end_of_line"],
        settings => [settings.Choice("end_of_line", ["lf", "crlf"]) === "lf" ? "unix" : "windows"]),
    Wrap("indent", ["indent_style", "indent_size"], settings => [
        settings.Choice("indent_style", ["space", "tab"]) === "space" ? settings.Count("indent_size") : "tab",
    ]),
    Wrap("eol-last", ["insert_final_newline"],
        settings => [settings.Flag("insert_final_newline") ? "always" : "never"]),
    Wrap("no-trailing-spaces", ["trim_trailing_whitespace"],
        settings => settings.Flag("trim_trailing_whitespace") ? [] : null),
    Wrap("max-len", ["max_line_length", "tab_width"], settings => {
        const length = settings.LineLength("max_line_length");
        return length === null ? null : [{ code: length, tabWidth: settings.Count("tab_width") }];
    }),
];

/** The keys that the setting rules read, the only ones `.editorconfig` may give a TypeScript file. */
const _knownKeys: ReadonlySet<string> = new Set(_settingRules.flatMap(rule => rule.Keys));

/** The settings of each file already read, by path. */
const _settingsByPath = new Map<string, FileSettings>();

/** The plugin of the setting rules, which the lint configuration loads under the prefix editorconfig. */
export const EditorConfigPlugin: ESLint.Plugin = {
    rules: Object.fromEntries(_settingRules.map(rule => [rule.Name, ToRuleModule(rule)] as const)),
};

/** Every setting rule as an error. */
export const EditorConfigRules: Linter.RulesRecord = Object.fromEntries(
    _settingRules.map(rule => [`editorconfig/${rule.Name}`, "error"] as const));