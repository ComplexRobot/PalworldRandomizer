import { MemoryStorage } from "../Settings/TestSettings.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import { RandomizerCommands } from "./RandomizerCommands.ts";
import { RandomizerRules } from "./RandomizerRules.ts";
import type { SettingValues } from "./SettingValues.ts";
import { ValuesWith } from "./TestRandomizerValues.ts";

/**
 * The settings of the randomizer with the changes of the default values. Each saved text joins the list. Fails the test
 * on an error of the saving.
 */
export function NewRandomizer(changes: SettingValues = {}, texts: string[] = []): IRandomizerCommands {
    return new RandomizerCommands({ AutoRestore: true, Values: ValuesWith(changes) }, MemoryStorage(texts),
        RandomizerRules(), {
            /** Throws the error, which no test expects. */
            Fail(error) {
                throw new Error("The settings of the randomizer reported an error.", { cause: error });
            },
            Succeed: () => undefined,
        });
}