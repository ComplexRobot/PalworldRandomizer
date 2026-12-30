import type { ICheck } from "../driver/ICheck.ts";
import { DotNetChecks } from "./DotNetChecks.ts";
import { FileChecks } from "./FileChecks.ts";
import { RecoveryChecks } from "./RecoveryChecks.ts";
import { SettingsChecks } from "./SettingsChecks.ts";
import { StartChecks } from "./StartChecks.ts";
import { WindowChecks } from "./WindowChecks.ts";

/** The checks of the real app that Windows and Linux share. The installations of .NET take longest and start first. */
export const AllChecks: readonly ICheck[] = [...DotNetChecks, ...RecoveryChecks, ...StartChecks, ...WindowChecks,
    ...FileChecks, ...SettingsChecks];