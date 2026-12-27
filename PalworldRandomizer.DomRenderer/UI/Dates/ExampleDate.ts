import { FormattedDate } from "./FormattedDate.ts";

/**
 * An example of a date and a time in the format. The day and the hour of the example are greater than 12, so that they
 * tell the day from the month and one clock from the other.
 */
export function ExampleDate(format: string): string {
    return FormattedDate(format, new Date(2026, 11, 31, 17, 8, 9));
}