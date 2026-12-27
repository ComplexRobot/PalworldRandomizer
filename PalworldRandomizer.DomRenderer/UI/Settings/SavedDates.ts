import { Clocks } from "../Dates/Clock.ts";
import { DateOrders } from "../Dates/DateOrder.ts";
import { DateSeparators } from "../Dates/DateSeparator.ts";
import { FileDateFormatFault } from "../Dates/FileDateFormat.ts";
import type { IDateSettings } from "../Dates/IDateSettings.ts";
import type { KnownValue } from "./KnownValue.ts";
import { SavedValue } from "./SavedValue.ts";

/** The check that a saved value is one of the choices. */
function IsOneOf<Choice extends string>(choices: readonly Choice[]): KnownValue<Choice> {
    return (value): value is Choice => choices.some(choice => choice === value);
}

/** Whether the saved value is a date format whose names every system allows. */
function IsFileDateFormat(value: unknown): value is string {
    return typeof value === "string" && FileDateFormatFault(value) === null;
}

/** The saved settings about dates and times, with the first value of each that is not saved or that is reported. */
export function DateSettingsIn(saved: object, report: (error: unknown) => void): IDateSettings {
    return {
        DateOrder: SavedValue(saved, "DateOrder", IsOneOf(DateOrders), report),
        Clock: SavedValue(saved, "Clock", IsOneOf(Clocks), report),
        DateSeparator: SavedValue(saved, "DateSeparator", IsOneOf(DateSeparators), report),
        FileDateFormat: SavedValue(saved, "FileDateFormat", IsFileDateFormat, report),
    };
}