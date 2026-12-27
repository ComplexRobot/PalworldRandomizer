/** The hours of half a day, after which a clock of 12 hours starts anew. */
const _halfDay = 12;

/** The number with zeros in front of it up to the number of digits. */
function Padded(value: number, digits: number): string {
    return value.toString().padStart(digits, "0");
}

/**
 * The text of each group of letters that a date format can hold, for the date. A group comes before each shorter one
 * with which it begins.
 */
function GroupTexts(date: Date): ReadonlyMap<string, string> {
    const year = date.getFullYear();
    const hour = date.getHours();
    const halfDayHour = hour % _halfDay === 0 ? _halfDay : hour % _halfDay;
    const numbers = [["M", date.getMonth() + 1], ["d", date.getDate()], ["H", hour], ["h", halfDayHour],
        ["m", date.getMinutes()], ["s", date.getSeconds()]] as const;
    return new Map<string, string>([
        ["yyyy", Padded(year, 4)],
        ["yy", Padded(year % 100, 2)],
        ["tt", hour < _halfDay ? "AM" : "PM"],
        ...numbers.map(([letter, value]) => [letter.repeat(2), Padded(value, 2)] as const),
        ...numbers.map(([letter, value]) => [letter, value.toString()] as const),
    ]);
}

/**
 * The date in the format, whose groups of letters mean what they mean in the custom date formats of .NET. Reads the
 * format from the left, takes the longest group that fits and copies every other character as it is.
 */
export function FormattedDate(format: string, date: Date): string {
    const texts = GroupTexts(date);
    return format.replace(new RegExp([...texts.keys()].join("|"), "g"), group => texts.get(group) ?? group);
}