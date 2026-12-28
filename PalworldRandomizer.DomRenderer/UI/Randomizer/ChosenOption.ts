import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { SettingValues } from "./SettingValues.ts";

/** The name of the option that is on, among those of its group. Throws when none is. */
export function ChosenOption(names: readonly string[], values: SettingValues): string {
    const chosen = names.find(name => values[name] === true);

    if (chosen === undefined) {
        throw new Error(`None of the options ${names.join(", ")} is on.`);
    }

    return chosen;
}

/** The values with the option on and the others of its group off. */
export function WithOption(settings: readonly IRandomizerSetting[], option: IRandomizerSetting,
    values: SettingValues): SettingValues {
    const group = settings.filter(setting => setting.Group === option.Group);
    return { ...values, ...Object.fromEntries(group.map(({ Name: name }) => [name, name === option.Name] as const)) };
}