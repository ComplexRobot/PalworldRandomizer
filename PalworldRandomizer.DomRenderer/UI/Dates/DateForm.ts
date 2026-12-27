import type { Clock } from "./Clock.ts";
import type { DateOrder } from "./DateOrder.ts";
import type { DateSeparator } from "./DateSeparator.ts";
import type { IDateSettings } from "./IDateSettings.ts";

/** The groups of letters of each order, as a date format names them. */
const _groups: Readonly<Record<DateOrder, readonly string[]>> = {
    MonthDayYear: ["MM", "dd", "yyyy"],
    DayMonthYear: ["dd", "MM", "yyyy"],
    YearMonthDay: ["yyyy", "MM", "dd"],
};

/** The character of each separator. */
const _separators: Readonly<Record<DateSeparator, string>> = { Slash: "/", Hyphen: "-" };

/** The format of a time on each clock. */
const _timeFormats: Readonly<Record<Clock, string>> = { TwelveHours: "h:mm tt", TwentyFourHours: "HH:mm" };

/** The order of day, month and year in the language of the code. */
function LanguageOrder(language: string): DateOrder {
    const format = new Intl.DateTimeFormat(language,
        { calendar: "gregory", year: "numeric", month: "numeric", day: "numeric" });
    const first = format.formatToParts(0).find(part => part.type !== "literal")?.type;

    if (first === "year") {
        return "YearMonthDay";
    }

    return first === "month" ? "MonthDayYear" : "DayMonthYear";
}

/** The clock of the language of the code. */
function LanguageClock(language: string): Clock {
    const { hour12: isTwelve } = new Intl.DateTimeFormat(language, { hour: "numeric" }).resolvedOptions();
    return isTwelve === true ? "TwelveHours" : "TwentyFourHours";
}

/** The order of day, month and year that dates have: the one that the user chose, or else that of the language. */
export function DateOrderOf(settings: IDateSettings, language: string): DateOrder {
    return settings.DateOrder ?? LanguageOrder(language);
}

/** The clock that times have: the one that the user chose, or else that of the language. */
export function ClockOf(settings: IDateSettings, language: string): Clock {
    return settings.Clock ?? LanguageClock(language);
}

/** The format in which the app shows a date with its time. */
export function DateTimeFormat(settings: IDateSettings, language: string): string {
    const date = _groups[DateOrderOf(settings, language)].join(_separators[settings.DateSeparator]);
    return `${date} ${_timeFormats[ClockOf(settings, language)]}`;
}