import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Texts } from "../Texts/Texts.ts";
import { FileDateFormatFault, FirstFileDateFormat } from "./FileDateFormat.ts";

/** A short word for each text about a date format that is not good. */
const _texts: Texts = {
    EmptyFileDateFormatText: "Empty",
    RefusedCharacterText: "Refused {0}",
    InvisibleCharacterText: "Invisible",
    DeviceNameText: "Device",
    LongFileDateFormatText: "Long",
};

/** The word for what is wrong with each of the formats, or null for a good one. */
function FaultsOf(...formats: readonly string[]): readonly (string | null)[] {
    return formats.map(format => FileDateFormatFault(format)?.(_texts) ?? null);
}

await test("the first format, fixed texts, spaces, periods and letters of other languages are good", () => {
    const good = [FirstFileDateFormat, "yyyy.MM.dd HH-mm-ss", "h-mm tt", "Backup d", " d.", "yyyy\u5E74M\u6708d\u65E5"];
    Assert.deepEqual(FaultsOf(...good), good.map(() => null));
});

await test("an empty format and one of spaces alone are not good", () => {
    Assert.deepEqual(FaultsOf("", "  "), ["Empty", "Empty"]);
});

await test("each character that Windows refuses is named, the first one of several", () => {
    const refused = Array.from("<>:\"/\\|?*");
    Assert.deepEqual(FaultsOf(...refused.map(character => `MM${character}dd`)),
        refused.map(character => `Refused ${character}`));
    Assert.deepEqual(FaultsOf("MM/dd/yy HH:mm"), ["Refused /"]);
});

await test("a tab, a line break and the character with the number zero are not good", () => {
    Assert.deepEqual(FaultsOf("MM\tdd", "MM\ndd", "MM\0dd"), ["Invisible", "Invisible", "Invisible"]);
});

await test("a name that Windows keeps for a device is not good, also one that only some dates give", () => {
    const kept = ["CON", "prn", "Aux", "NUL.yyyy", "CON ", "LPT1", "LPTd", "LPTH.mm", "LPT\u00B2"];
    Assert.deepEqual(FaultsOf(...kept), kept.map(() => "Device"));
});

await test("a name that only begins or ends like that of a device is good", () => {
    const good = ["CON-dd", "CONyy", "dd CON", "LPTdd", "LPT0", "COM1"];
    Assert.deepEqual(FaultsOf(...good), good.map(() => null));
});

await test("a format is too long once its widest name leaves no room for the number and the ending", () => {
    Assert.deepEqual(FaultsOf("x".repeat(200), "x".repeat(201)), [null, "Long"]);
    Assert.deepEqual(FaultsOf(`${"x".repeat(198)}d`, `${"x".repeat(199)}d`), [null, "Long"]);
    Assert.deepEqual(FaultsOf("\u65E5".repeat(66), "\u65E5".repeat(67)), [null, "Long"]);
});