import Assert from "node:assert/strict";
import { test } from "node:test";
import { ClockOf, DateOrderOf, DateTimeFormat } from "./DateForm.ts";
import { FirstDateSettings } from "./FirstDateSettings.ts";
import { FormattedDate } from "./FormattedDate.ts";

/** An afternoon whose day, month and hour differ in each order and on each clock. */
const _afternoon = new Date(2026, 11, 31, 17, 8, 9).getTime();

await test("the order and the clock are those of the language, and dates have slashes", () => {
    const formats = ["en", "de", "ja", "ko", "th"].map(language => DateTimeFormat(FirstDateSettings, language));
    Assert.deepEqual(formats,
        ["MM/dd/yyyy h:mm tt", "dd/MM/yyyy HH:mm", "yyyy/MM/dd HH:mm", "yyyy/MM/dd h:mm tt", "dd/MM/yyyy HH:mm"]);
});

await test("a chosen order and a chosen clock each stay in every language, and leave the other to it", () => {
    const ordered = { ...FirstDateSettings, DateOrder: "YearMonthDay" } as const;
    const clocked = { ...FirstDateSettings, Clock: "TwelveHours" } as const;
    Assert.deepEqual(["en", "de"].map(language => [DateOrderOf(ordered, language), ClockOf(ordered, language)]),
        [["YearMonthDay", "TwelveHours"], ["YearMonthDay", "TwentyFourHours"]]);
    Assert.deepEqual(["en", "de"].map(language => [DateOrderOf(clocked, language), ClockOf(clocked, language)]),
        [["MonthDayYear", "TwelveHours"], ["DayMonthYear", "TwelveHours"]]);
});

await test("a date has hyphens when the user chose them", () => {
    const format = DateTimeFormat({ ...FirstDateSettings, DateSeparator: "Hyphen" }, "de");
    Assert.equal(FormattedDate(format, new Date(_afternoon)), "31-12-2026 17:08");
});

await test("a date has the digits 0 to 9 and the year of our calendar in Thai too", () => {
    Assert.equal(FormattedDate(DateTimeFormat(FirstDateSettings, "th"), new Date(_afternoon)), "31/12/2026 17:08");
});