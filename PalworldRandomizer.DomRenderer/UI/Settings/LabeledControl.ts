import type { InputHTMLAttributes } from "react";

/** The attributes of an input that the row of a setting decides on. */
type RowAttributes = Pick<InputHTMLAttributes<HTMLInputElement>,
    "id" | "aria-label" | "aria-describedby" | "disabled">;

/**
 * What a row gives each of its controls: the id by which the label of the control names it, its name and the id of its
 * description for a screen reader, and whether the user can change it.
 */
export type LabeledControl = {
    readonly [Name in keyof RowAttributes]-?: NonNullable<RowAttributes[Name]>;
};