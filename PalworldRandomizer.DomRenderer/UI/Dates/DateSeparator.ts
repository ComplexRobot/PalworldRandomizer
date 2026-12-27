/** The separators that the user can choose for dates, in the order in which Setup offers them. */
export const DateSeparators = ["Slash", "Hyphen"] as const;

/** What stands between the day, the month and the year of a date. */
export type DateSeparator = (typeof DateSeparators)[number];