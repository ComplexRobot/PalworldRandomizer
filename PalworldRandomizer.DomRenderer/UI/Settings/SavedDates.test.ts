import Assert from "node:assert/strict";
import { test } from "node:test";
import { FirstDateSettings } from "../Dates/FirstDateSettings.ts";
import type { IDateSettings } from "../Dates/IDateSettings.ts";
import { DateSettingsIn } from "./SavedDates.ts";
import { SettingsName } from "./SettingsName.ts";

/** Settings of which each differs from that of a first start. */
const _chosen: IDateSettings = {
    DateOrder: "YearMonthDay",
    Clock: "TwelveHours",
    DateSeparator: "Hyphen",
    FileDateFormat: "yyyy-MM-dd",
};

/** The settings about dates in the saved ones, and the messages of the errors that reading them reports. */
function Read(saved: object): readonly [IDateSettings, readonly string[]] {
    const messages: string[] = [];
    const settings = DateSettingsIn(saved, error => messages.push(String(error)));
    return [settings, messages];
}

await test("settings that are not saved have their first values, and saved ones their own", () => {
    Assert.deepEqual(Read({ Language: "de" }), [FirstDateSettings, []]);
    Assert.deepEqual(Read(_chosen), [_chosen, []]);
});

await test("a saved null lets the order or the clock follow the language, and is not reported", () => {
    (["DateOrder", "Clock"] as const).forEach(name => {
        const following = { ..._chosen, [name]: null };
        Assert.deepEqual(Read(following), [following, []]);
    });
});

await test("each value that the app does not know gives the first one and is reported alone", () => {
    const unknown = [["DateOrder", "DayYearMonth"], ["Clock", 24], ["DateSeparator", "."], ["FileDateFormat", "MM/dd"],
        ["FileDateFormat", ""], ["FileDateFormat", 1], ["DateSeparator", null], ["FileDateFormat", null]] as const;

    for (const [name, value] of unknown) {
        Assert.deepEqual(Read({ ..._chosen, [name]: value }), [{ ..._chosen, [name]: FirstDateSettings[name] },
            [`Error: ${SettingsName} holds an unknown ${name}: ${JSON.stringify(value)}.`]]);
    }
});