import Assert from "node:assert/strict";
import { test } from "node:test";
import type { KeyPress } from "../Shortcuts/KeyPress.ts";
import type { INumberRange } from "./INumberRange.ts";
import { EnteredNumber, LongestLength, NearestNumber, SteppedNumber } from "./NumberRules.ts";

/** A range of whole numbers. */
const _wholeNumbers: INumberRange = { Least: 1, Greatest: 9999 };

/** A range of numbers with decimals. */
const _decimals: INumberRange = { Least: 0, Greatest: 99999, IsDecimal: true };

/** The last number before each entry. */
const _last = 25;

/** A press of the key without a modifier key. */
function PressOf(key: string, code = key): KeyPress {
    return { key, code, ctrlKey: false, shiftKey: false, altKey: false, metaKey: false };
}

await test("a typed number counts, also in wide digits, with a sign and between spaces", () => {
    const entries: readonly (readonly [string, number])[] = [
        ["60", 60], [" 60 ", 60], ["+60", 60], ["060", 60], ["\uFF16\uFF10", 60], ["1.5", 2], ["7.", 7],
    ];
    entries.forEach(([text, number]) => {
        Assert.equal(EnteredNumber(text, _last, _wholeNumbers), number, text);
    });
});

await test("a number outside the limits becomes the nearest limit", () => {
    const entries: readonly (readonly [string, number])[] = [
        ["0", 1], ["-5", 1], ["0.2", 1], ["10000", 9999], ["9".repeat(400), 9999],
    ];
    entries.forEach(([text, number]) => {
        Assert.equal(EnteredNumber(text, _last, _wholeNumbers), number, text);
    });
});

await test("an entry that is no number brings back the last value", () => {
    ["", " ", "abc", "-", ".", "12a", "1e3", "0x10", "Infinity", "NaN", "1,5", "20,00", "2,0000", "0,125",
        "02,000", "1.2.3", "1.234.5", "2.000,5", ",000"].forEach(text => {
        Assert.equal(EnteredNumber(text, _last, _wholeNumbers), _last, text);
    });
    ["1.2.3", "1,2,3", ",", "1.000.000", "1,000,5", "2 5", "20 00"].forEach(text => {
        Assert.equal(EnteredNumber(text, _last, _decimals), _last, text);
    });
});

await test("separators between the thousands of a whole number change nothing", () => {
    const range: INumberRange = { Least: 1, Greatest: 9999999 };
    const entries: readonly (readonly [string, number])[] = [
        ["2,000", 2000], ["2.000", 2000], ["2 000", 2000], ["2\u00A0000", 2000], ["2\u202F000", 2000], ["+2,000", 2000],
        ["1,234,567", 1234567], ["1.234.567", 1234567], ["1 234 567", 1234567], ["2,000.4", 2000], ["-2,000", 1],
        ["12,345,678", 9999999], ["0.200", 1],
    ];
    entries.forEach(([text, number]) => {
        Assert.equal(EnteredNumber(text, _last, range), number, text);
    });
});

await test("a comma or a space separates thousands in a number with decimals, and a period does not", () => {
    const entries: readonly (readonly [string, number])[] = [
        ["2,000", 2000], ["10,000", 10000], ["2 000", 2000], ["1,000.5", 1000.5], ["1 000.5", 1000.5],
        ["1,234,567", 99999], ["2.000", 2], ["0,125", 0.125], ["1,25", 1.25], ["1234,567", 1234.567],
        ["1,2345", 1.2345],
    ];
    entries.forEach(([text, number]) => {
        Assert.equal(EnteredNumber(text, _last, _decimals), number, text);
    });
});

await test("a number with decimals takes a period or a comma, and keeps four decimals", () => {
    const entries: readonly (readonly [string, number])[] = [
        ["1.5", 1.5], ["1,5", 1.5], [".25", 0.25], ["0.12346", 0.1235], ["0.00001", 0], ["99999.5", 99999],
    ];
    entries.forEach(([text, number]) => {
        Assert.equal(EnteredNumber(text, _last, _decimals), number, text);
    });
});

await test("the arrow keys Up and Down change a number by one within the limits, also those of the number pad", () => {
    Assert.equal(SteppedNumber(_last, PressOf("ArrowUp"), _wholeNumbers), 26);
    Assert.equal(SteppedNumber(_last, PressOf("ArrowDown", "Numpad2"), _wholeNumbers), 24);
    Assert.equal(SteppedNumber(9999, PressOf("ArrowUp"), _wholeNumbers), 9999);
    Assert.equal(SteppedNumber(1, PressOf("ArrowDown"), _wholeNumbers), 1);
    Assert.equal(SteppedNumber(8.2, PressOf("ArrowDown"), _decimals), 7.2);
});

await test("other keys and an arrow key with a modifier key change no number", () => {
    const presses: readonly KeyPress[] = [
        PressOf("ArrowLeft"), PressOf("ArrowRight"), PressOf("8", "Numpad8"), PressOf("Home"),
        { ...PressOf("ArrowUp"), shiftKey: true }, { ...PressOf("ArrowDown"), altKey: true },
    ];
    presses.forEach(press => {
        Assert.equal(SteppedNumber(_last, press, _wholeNumbers), null, JSON.stringify(press));
    });
});

await test("a number becomes the nearest one of its range, and never the negative zero", () => {
    Assert.equal(NearestNumber(-0, _decimals), 0);
    Assert.equal(NearestNumber(7.199999999999999, _decimals), 7.2);
    Assert.equal(NearestNumber(7.6, _wholeNumbers), 8);
});

await test("the longest number of a range has the digits of its limits and its decimals", () => {
    Assert.equal(LongestLength(_wholeNumbers), 4);
    Assert.equal(LongestLength({ Least: 0, Greatest: 999999999 }), 9);
    Assert.equal(LongestLength(_decimals), "99999.0000".length);
});