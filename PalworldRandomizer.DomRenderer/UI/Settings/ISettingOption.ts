import type { IRowPart } from "./IRowPart.ts";

/** One of several options of which the user chooses one. */
export interface ISettingOption<Name extends string> {
    /** The name by which the code knows the option. */
    readonly Name: Name;

    /** The name of the option, as the user reads it. */
    readonly Label: string;

    /** What the option does. */
    readonly Description: string;

    /** Whether the option has no effect now, so that its row is gray and every control in it is disabled. */
    readonly IsDisabled: boolean;

    /** The controls that belong to the option, such as the number that counts while it is chosen. */
    readonly Parts?: readonly IRowPart[];
}