import { ParsedSettings } from "../Settings/SavedSettings.ts";
import type { IRandomizerRules } from "./IRandomizerRules.ts";
import type { SettingType } from "./SettingType.ts";
import type { SettingValue } from "./SettingValue.ts";
import type { SettingValues } from "./SettingValues.ts";

/** A text without a value, which version 2.16.6 took for a missing file. */
const _noValue = /^\s*(?:null\s*)?$/;

/** A text that .NET reads as yes or no. */
const _booleanText = /^\s*(?:true|false)\s*$/i;

/** A text that .NET reads as a whole number. */
const _wholeText = /^\s*[+-]?\d+\s*$/;

/** A text that .NET reads as a decimal number. */
const _decimalText = /^\s*[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?\s*$/i;

/** The number above the greatest whole number of .NET, and the least one without its sign. */
const _wholeLimit = 2 ** 31;

/** The number above the greatest decimal number of .NET. */
const _decimalLimit = 2 ** 96;

/** The number that .NET reads in the text, when the value is one that the pattern matches, or else the value. */
function NumberIn(value: unknown, pattern: RegExp): unknown {
    return typeof value === "string" && pattern.test(value) ? Number(value) : value;
}

/** The yes or no for a text or a number, as .NET reads it, or else the value. */
function BooleanIn(value: unknown): unknown {
    if (typeof value === "string" && _booleanText.test(value)) {
        return value.trim().toLowerCase() === "true";
    }

    return typeof value === "number" ? value !== 0 : value;
}

/** The value in the type of the setting where version 2.16.6 converted it, or else the value. */
function Converted(type: SettingType, value: unknown): unknown {
    switch (type) {
        case "bool":
            return BooleanIn(value);
        case "int":
            return NumberIn(value, _wholeText);
        case "decimal":
            return NumberIn(value, _decimalText);
        case "choice":
            return typeof value === "number" || typeof value === "boolean" ? String(value) : value ?? "";
        case "int list":
            return Array.isArray(value) ? value.map((item: unknown) => Converted("int", item)) : value;
    }
}

/** Whether the converted value has the type of the setting. */
function HasType(type: SettingType, value: unknown): value is SettingValue {
    switch (type) {
        case "bool":
            return typeof value === "boolean";
        case "int":
            return Number.isInteger(value) && Number(value) >= -_wholeLimit && Number(value) < _wholeLimit;
        case "decimal":
            return typeof value === "number" && Math.abs(value) < _decimalLimit;
        case "choice":
            return typeof value === "string";
        case "int list":
            return Array.isArray(value) && value.every(item => HasType("int", item));
    }
}

/** The value of the setting. Throws when version 2.16.6 could not read it. */
function ReadValue(name: string, type: SettingType, value: unknown): SettingValue {
    const converted = Converted(type, value);

    if (!HasType(type, converted)) {
        throw new Error(`It holds ${JSON.stringify(value)} for ${name}, which is no value of the type ${type}.`);
    }

    return converted;
}

/**
 * The values of the settings that a file of version 2.x holds, by their internal names, before any correction. Reads
 * them as version 2.16.6 did: it left out unknown names, took names in any letter case, and refused the whole file for
 * one value that it could not convert to the type of its setting. Throws for such a file.
 */
export function ReleasedTemplate(settings: IRandomizerRules["Settings"], text: string): SettingValues {
    const held: object = _noValue.test(text) ? {} : ParsedSettings(text);
    const known = new Map(settings.map(setting => [setting.Name.toLowerCase(), setting] as const));
    return Object.fromEntries(Object.entries(held).flatMap(([heldName, value]: readonly [string, unknown]) => {
        const setting = known.get(heldName.toLowerCase());
        return setting === undefined ? [] : [[setting.Name, ReadValue(setting.Name, setting.Type, value)] as const];
    }));
}