import { HasModifier, type KeyPress } from "../Shortcuts/KeyPress.ts";
import { Clamp } from "./Clamp.ts";
import type { INumberRange } from "./INumberRange.ts";

/** The most decimals of a number, as many as version 2.x let the user type. */
const _mostDecimals = 4;

/** A number as the user types it, with a period before its decimals. */
const _typedNumber = /^[+-]?(?:\d+\.?\d*|\.\d+)$/;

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
 * The number of the range that is nearest to the one that the user typed, or the last number when the text is none. The
 * digits can be the wide ones of a Japanese or Chinese keyboard. Only a number with decimals takes a comma for the
 * period, because the comma in a whole number would be one between thousands.
 */
export function EnteredNumber(text: string, last: number, range: INumberRange): number {
    const entry = text.normalize("NFKC").trim();
    const number = range.IsDecimal === true ? entry.replace(",", ".") : entry;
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