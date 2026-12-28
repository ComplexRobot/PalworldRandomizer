import { ParsedSettings } from "../Settings/JsonObject.ts";
import type { IRandomizerRules } from "./IRandomizerRules.ts";
import { IsNumberOf, ReadBoolean } from "./ReadableValue.ts";
import type { SettingType } from "./SettingType.ts";
import type { SettingValue } from "./SettingValue.ts";
import type { SettingValues } from "./SettingValues.ts";

/** How version 2.16.6 read the values of a type. */
interface ITypeReader {
    /** Gives the value in the type where version 2.16.6 converted it, or else the value. */
    readonly Convert: (value: unknown) => unknown;

    /** Whether the converted value has the type. */
    readonly HasType: (value: unknown) => value is SettingValue;
}

/** The reader of each type, under the names that Settings.yaml gives the types. */
declare interface ITypeReaders {
    /** The reader of yes or no. */
    readonly bool: ITypeReader;

    /** The reader of a whole number. */
    readonly int: ITypeReader;

    /** The reader of a decimal number. */
    readonly decimal: ITypeReader;

    /** The reader of a choice. */
    readonly choice: ITypeReader;

    /** The reader of a list of whole numbers. */
    readonly "int list": ITypeReader;
}

/** A text without a value, which version 2.16.6 took for a missing file. */
const _noValue = /^\s*(?:null\s*)?$/;

/** A text that .NET reads as a whole number. */
const _wholeText = /^\s*[+-]?\d+\s*$/;

/** A text that .NET reads as a decimal number. */
const _decimalText = /^\s*[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?\s*$/i;

/** The number that .NET reads in the text, when the value is one that the pattern matches, or else the value. */
function WithNumberRead(value: unknown, pattern: RegExp): unknown {
    return typeof value === "string" && pattern.test(value) ? Number(value) : value;
}

/** The whole number that .NET reads in the value, or else the value. */
function WithWholeRead(value: unknown): unknown {
    return WithNumberRead(value, _wholeText);
}

/** Whether the value is a whole number that .NET can hold. */
function IsWhole(value: unknown): value is number {
    return typeof value === "number" && IsNumberOf("int", value);
}

/** How version 2.16.6 read the values of each type. */
const _readers: ITypeReaders = {
    bool: {
        Convert: value => ReadBoolean(value, value),
        HasType: (value): value is boolean => typeof value === "boolean",
    },
    int: { Convert: WithWholeRead, HasType: IsWhole },
    decimal: {
        Convert: value => WithNumberRead(value, _decimalText),
        HasType: (value): value is number => typeof value === "number" && IsNumberOf("decimal", value),
    },
    choice: {
        Convert: value => typeof value === "number" || typeof value === "boolean" ? String(value) : value ?? "",
        HasType: (value): value is string => typeof value === "string",
    },
    "int list": {
        Convert: value => Array.isArray(value) ? value.map(WithWholeRead) : value,
        HasType: (value): value is readonly number[] => Array.isArray(value) && value.every(IsWhole),
    },
};

/** The value of the setting. Throws when version 2.16.6 could not read it. */
function ReadValue(name: string, type: SettingType, value: unknown): SettingValue {
    const reader = _readers[type];
    const converted = reader.Convert(value);

    if (!reader.HasType(converted)) {
        throw new Error(`It holds ${JSON.stringify(value)} for ${name}, which is no value of the type ${type}.`);
    }

    return converted;
}

/**
 * The values of the settings that a file of version 2.x holds, by their internal names, before any correction. Reads
 * each file that version 2.x wrote as version 2.16.6 did: it left out unknown names, took names in any letter case, and
 * refused the whole file for one value that it could not convert to the type of its setting. Throws for such a file.
 *
 * Only files that a user has edited by hand can be read in another way. Version 2.16.6 read a comma after the last
 * value, comments and single quotes, for which this function throws. It refused a whole number written as 5.0 or 1e1,
 * which this function reads.
 */
export function ReleasedSettings(settings: IRandomizerRules["Settings"], text: string): SettingValues {
    const held: object = _noValue.test(text) ? {} : ParsedSettings(text);
    const known = new Map(settings.map(setting => [setting.Name.toLowerCase(), setting] as const));
    return Object.fromEntries(Object.entries(held).flatMap(([heldName, value]: readonly [string, unknown]) => {
        const setting = known.get(heldName.toLowerCase());
        return setting === undefined ? [] : [[setting.Name, ReadValue(setting.Name, setting.Type, value)] as const];
    }));
}