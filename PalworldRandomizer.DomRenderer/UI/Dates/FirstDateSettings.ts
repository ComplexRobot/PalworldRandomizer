import { FirstFileDateFormat } from "./FileDateFormat.ts";
import type { IDateSettings } from "./IDateSettings.ts";

/** The settings about dates and times of a first start. */
export const FirstDateSettings: IDateSettings = {
    DateOrder: null,
    Clock: null,
    DateSeparator: "Slash",
    FileDateFormat: FirstFileDateFormat,
};