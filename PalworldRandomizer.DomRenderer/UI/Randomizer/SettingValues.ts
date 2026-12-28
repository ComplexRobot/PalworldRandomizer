import type { SettingValue } from "./SettingValue.ts";

/** The values of all settings by their internal names. */
export type SettingValues = Readonly<Record<string, SettingValue>>;

/** The number that the setting of the name has. Throws when it has none. */
export function NumberIn(values: SettingValues, name: string): number {
    const value = values[name];

    if (typeof value !== "number") {
        throw new Error(`The setting ${name} has no number: ${JSON.stringify(value)}.`);
    }

    return value;
}