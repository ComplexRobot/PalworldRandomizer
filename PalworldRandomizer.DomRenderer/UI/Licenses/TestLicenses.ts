import Assert from "node:assert/strict";
import type { ILicensesCommands } from "./ILicensesCommands.ts";
import { LicensesCommands } from "./LicensesCommands.ts";

/** Licenses that load their text with the function, by default an empty one, and that fail the test on an error. */
export function NewLicenses(load = (): Promise<string> => Promise.resolve("")): ILicensesCommands {
    return new LicensesCommands(load, { ReportError: Assert.fail });
}