/** The clocks that the user can choose, in the order in which Setup offers them. */
export const Clocks = ["TwelveHours", "TwentyFourHours"] as const;

/** A clock, which counts the hours of a day up to 12 twice, or up to 24. */
export type Clock = (typeof Clocks)[number];