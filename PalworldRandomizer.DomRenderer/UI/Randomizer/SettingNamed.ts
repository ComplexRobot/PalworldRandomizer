import type { IRandomizerSetting } from "./IRandomizerSetting.ts";

/** The setting of the name. Throws when the list has none. */
export function SettingNamed(settings: readonly IRandomizerSetting[], name: string): IRandomizerSetting {
    const setting = settings.find(listed => listed.Name === name);

    if (setting === undefined) {
        throw new Error(`The randomizer has no setting with the name ${name}.`);
    }

    return setting;
}