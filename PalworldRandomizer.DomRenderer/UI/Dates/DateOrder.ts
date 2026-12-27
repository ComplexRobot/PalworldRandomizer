/** The orders of day, month and year that the user can choose for dates, in the order in which Setup offers them. */
export const DateOrders = ["MonthDayYear", "DayMonthYear", "YearMonthDay"] as const;

/** An order of day, month and year. */
export type DateOrder = (typeof DateOrders)[number];