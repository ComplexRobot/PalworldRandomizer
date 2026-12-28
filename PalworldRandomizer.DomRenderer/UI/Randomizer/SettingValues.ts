import type { SettingValue } from "./SettingValue.ts";

/** The values of all settings by their internal names. */
export type SettingValues = Readonly<Record<string, SettingValue>>;