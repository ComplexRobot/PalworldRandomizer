import { HasModifier, type KeyPress } from "../Shortcuts/KeyPress.ts";
import { Clamp } from "./Clamp.ts";
import type { INumberRange } from "./INumberRange.ts";

/** The most decimals of a number, as many as version 2.x let the user type. */
const _mostDecimals = 4;

/** A number as the user types it, with a period before its decimals. */
const _typedNumber = /^[+-]?(?:\d+\.?\d*|\.\d+)$/;

/**
 * A number with a comma or a space between its thousands. It begins with no 0, so that 0,125 stays a number with
 * decimals.
 */
const _groupedNumber = /^[+-]?[1-9]\d{0,2}(?:[, ]\d{3})+(?:\.\d*)?$/;

/** A whole number with a period between its thousands. */
const _periodGroupedNumber = /^[+-]?[1-9]\d{0,2}(?:\.\d{3})+$/;

/**
 * How far each key changes a number. The names of the keys are also those of the number pad while Num Lock is off.
 */
const _keySteps: ReadonlyMap<string, number> = new Map([["ArrowUp", 1], ["ArrowDown", -1]]);

/** The most decimals of the numbers of the range. */
function DecimalsOf(range: INumberRange): number {
    return range.IsDecimal === true ? _mostDecimals : 0;
}

/** The number of the range that is nearest to the value. */
export function NearestNumber(value: number, range: INumberRange): number {
    return Number(Clamp(value, range.Least, range.Greatest).toFixed(DecimalsOf(range)));
}

/**
 * The entry without the separators between its thousands, and with a period before its decimals. A period with three
 * digits after it separates thousands only in a whole number. A comma that separates no thousands stands before the
 * decimals, which only a number with decimals can have.
 */
function PlainNumber(entry: string, range: INumberRange): string {
    if (_groupedNumber.test(entry)) {
        return entry.replaceAll(/[, ]/g, "");
    }

    if (range.IsDecimal === true) {
        return entry.replace(",", ".");
    }

    return _periodGroupedNumber.test(entry) ? entry.replaceAll(".", "") : entry;
}

/**
 * The number of the range that is nearest to the one that the user typed, or the last number when the text is none. The
 * digits can be the wide ones of a Japanese or Chinese keyboard.
 */
export function EnteredNumber(text: string, last: number, range: INumberRange): number {
    const number = PlainNumber(text.normalize("NFKC").trim(), range);
    return _typedNumber.test(number) ? NearestNumber(Number(number), range) : last;
}

/** The number to which the key press changes the number, or null for a key that changes none. */
export function SteppedNumber(number: number, press: KeyPress, range: INumberRange): number | null {
    const step = HasModifier(press) ? undefined : _keySteps.get(press.key);
    return step === undefined ? null : NearestNumber(number + step, range);
}

/** The count of characters of the longest number of the range. */
export function LongestLength(range: INumberRange): number {
    return Math.max(...[range.Least, range.Greatest].map(limit => limit.toFixed(DecimalsOf(range)).length));
}