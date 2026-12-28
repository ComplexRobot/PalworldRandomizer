/**
 * The selector of a main part that takes the focus while it shows. While a panel covers it, it has no data-part. One
 * that does not take the focus has no tabindex.
 */
export const ShownMainPartSelector = ".docked-part[data-part][tabindex]";