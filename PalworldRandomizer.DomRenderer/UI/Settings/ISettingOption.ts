import type { IRowLook } from "./IRowLook.ts";
import type { IRowPart } from "./IRowPart.ts";

/** One of several options of which the user chooses one. */
export interface ISettingOption<Name extends string> extends Required<IRowLook> {
    /** The name by which the code knows the option. */
    readonly Name: Name;

    /** The controls that belong to the option, such as the number that counts while it is chosen. */
    readonly Parts?: readonly IRowPart[];
}