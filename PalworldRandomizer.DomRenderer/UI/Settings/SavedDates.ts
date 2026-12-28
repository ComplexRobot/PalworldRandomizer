import { Clocks } from "../Dates/Clock.ts";
import { DateOrders } from "../Dates/DateOrder.ts";
import { DateSeparators } from "../Dates/DateSeparator.ts";
import { FileDateFormatFault } from "../Dates/FileDateFormat.ts";
import { FirstDateSettings } from "../Dates/FirstDateSettings.ts";
import type { IDateSettings } from "../Dates/IDateSettings.ts";
import { SettingsName } from "./SettingsName.ts";

/** Tells whether the app knows the saved value of a setting. */
type KnownValue<Value> = (value: unknown) => value is Value;

/** The check that a saved value is one of the choices. */
function IsOneOf<Choice extends string>(choices: readonly Choice[]): KnownValue<Choice> {
    return (value): value is Choice => choices.some(choice => choice === value);
}

/** Whether the saved value is a date format whose names every system allows. */
function IsFileDateFormat(value: unknown): value is string {
    return typeof value === "string" && FileDateFormatFault(value) === null;
}

/**
 * The saved value of the setting, or the first one when none is saved. Reports a value that the app does not know. It
 * knows the first one, which is null for a setting that follows the language.
 */
function ValueIn<Name extends keyof IDateSettings>(saved: object, name: Name,
    isKnown: KnownValue<NonNullable<IDateSettings[Name]>>, report: (error: unknown) => void): IDateSettings[Name] {
    const value: unknown = Reflect.get(saved, name);

    if (value === undefined || value === FirstDateSettings[name]) {
        return FirstDateSettings[name];
    }

    if (!isKnown(value)) {
        report(new Error(`${SettingsName} holds an unknown ${name}: ${JSON.stringify(value)}.`));
        return FirstDateSettings[name];
    }

    return value;
}

/** The saved settings about dates and times, with the first value of each that is not saved or that is reported. */
export function DateSettingsIn(saved: object, report: (error: unknown) => void): IDateSettings {
    return {
        DateOrder: ValueIn(saved, "DateOrder", IsOneOf(DateOrders), report),
        Clock: ValueIn(saved, "Clock", IsOneOf(Clocks), report),
        DateSeparator: ValueIn(saved, "DateSeparator", IsOneOf(DateSeparators), report),
        FileDateFormat: ValueIn(saved, "FileDateFormat", IsFileDateFormat, report),
    };
}