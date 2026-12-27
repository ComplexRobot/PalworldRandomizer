import type { Clock } from "./Clock.ts";
import type { DateOrder } from "./DateOrder.ts";
import type { DateSeparator } from "./DateSeparator.ts";

/** The settings about dates and times. */
export interface IDateSettings {
    /** The order of day, month and year that the user chose, or null while it follows the language of the app. */
    readonly DateOrder: DateOrder | null;

    /** The clock that the user chose, or null while it follows the language of the app. */
    readonly Clock: Clock | null;

    /** What stands between the day, the month and the year of a date. */
    readonly DateSeparator: DateSeparator;

    /** The date format for the names of the files that the app generates. */
    readonly FileDateFormat: string;
}