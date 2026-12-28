import type { SettingType } from "./SettingType.ts";

/** A text that .NET reads as a whole or decimal number. */
const _numberText = /^\s*[+-]?\d+(?:\.\d+)?\s*$/;

/** A text that .NET reads as true or false. */
const _booleanText = /^\s*(?:true|false)\s*$/i;

/** The least whole number that the randomizer can hold. */
const _leastWhole = -(2 ** 31);

/** The greatest whole number that the randomizer can hold. */
const _greatestWhole = 2 ** 31 - 1;

/** The number above which no decimal number of the randomizer lies. */
const _greatestDecimal = 2 ** 96;

/** The yes or no that a file holds, also as a text or a number, or the other value when it holds none. */
export function ReadBoolean<Other>(saved: unknown, other: Other): boolean | Other {
    if (typeof saved === "string" && _booleanText.test(saved)) {
        return saved.trim().toLowerCase() === "true";
    }

    return typeof saved === "boolean" || typeof saved === "number" ? Boolean(saved) : other;
}

/**
 * The number that a file holds for a setting of the type, also as a text, or the other number when it holds none that
 * the randomizer can take.
 */
export function ReadNumber(saved: unknown, type: SettingType, other: number): number {
    const value = typeof saved === "string" && _numberText.test(saved) ? Number(saved) : saved;

    if (typeof value !== "number") {
        return other;
    }

    const isReadable = type === "decimal" ? Math.abs(value) < _greatestDecimal
        : Number.isInteger(value) && value >= _leastWhole && value <= _greatestWhole;
    return isReadable ? value : other;
}