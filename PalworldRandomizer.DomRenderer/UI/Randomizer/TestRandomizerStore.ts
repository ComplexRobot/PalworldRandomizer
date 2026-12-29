import { Fail, MemoryStorage } from "../Settings/TestSettings.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import { RandomizerCommands } from "./RandomizerCommands.ts";
import { RandomizerRules } from "./RandomizerRules.ts";
import type { SettingValues } from "./SettingValues.ts";
import { StateWith } from "./TestRandomizerValues.ts";

/**
 * The settings of the randomizer with the changes of the default values. Each saved text joins the list. Fails the test
 * on an error of the saving.
 */
export function NewRandomizer(changes: SettingValues = {}, texts: string[] = []): IRandomizerCommands {
    return new RandomizerCommands(StateWith(changes, {}), MemoryStorage(texts), RandomizerRules(),
        { Fail, Succeed: () => undefined });
}

/** Turns the members of the group on or off, one after the other. */
export function Turn(randomizer: IRandomizerCommands, group: string, names: readonly string[], isOn: boolean): void {
    names.forEach(name => {
        randomizer.ChangeMember({ Group: group, Name: name, IsOn: isOn });
    });
}