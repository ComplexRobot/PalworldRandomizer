import { FirstSettings } from "./FirstSettings.ts";
import type { ISettings } from "./ISettings.ts";
import type { KnownValue } from "./KnownValue.ts";
import { SettingsName } from "./SettingsName.ts";

/** The saved value of the setting, or the first one when none is saved. Reports a value that the app does not know. */
export function SavedValue<Name extends keyof ISettings>(saved: object, name: Name,
    isKnown: KnownValue<NonNullable<ISettings[Name]>>, report: (error: unknown) => void): ISettings[Name] {
    const value: unknown = Reflect.get(saved, name);

    if (value === undefined) {
        return FirstSettings[name];
    }

    if (!isKnown(value)) {
        report(new Error(`${SettingsName} holds an unknown ${name}: ${JSON.stringify(value)}.`));
        return FirstSettings[name];
    }

    return value;
}