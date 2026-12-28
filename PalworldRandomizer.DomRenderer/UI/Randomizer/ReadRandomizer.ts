import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import type { IRandomizerRules } from "./IRandomizerRules.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import { RandomizerSettingsName, ReleasedSettingsName } from "./RandomizerFiles.ts";
import { ReleasedTemplate } from "./ReleasedTemplate.ts";
import { SavedRandomizer } from "./SavedRandomizer.ts";

/** Takes an error of reading, the name of the text that tells the user about it, and the name of the file. */
type ReadReport = (error: Error, textName: string, fileName: string) => void;

/** The error for a file that cannot be read. */
function Unreadable(fileName: string, cause: unknown): Error {
    return new Error(`${fileName} could not be read. ${String(cause)}`, { cause });
}

/** The saved settings, of which the values count only while the app restores them. Reports those that are not good. */
function RestoredState(rules: IRandomizerRules, text: string, first: IRandomizerState,
    report: ReadReport): IRandomizerState {
    const { State: state, Wrong: wrong } = SavedRandomizer(rules, text);

    if (!state.AutoRestore) {
        return { ...first, AutoRestore: false };
    }

    if (wrong.length > 0) {
        report(new Error(`${RandomizerSettingsName} holds wrong values: ${wrong.join(", ")}.`),
            "WrongRandomizerText", RandomizerSettingsName);
    }

    return state;
}

/** The settings with the values in the file of version 2.x. Reports why it cannot be read, and then gives the first. */
async function ReleasedState(rules: IRandomizerRules, released: Pick<ISettingsStorage, "Read">,
    first: IRandomizerState, report: ReadReport): Promise<IRandomizerState> {
    try {
        const text = await released.Read();
        return text === null ? first
            : { ...first, Values: rules.ReleasedValues(ReleasedTemplate(rules.Settings, text)) };
    } catch (error: unknown) {
        report(Unreadable(ReleasedSettingsName, error), "UnreadableReleasedText", ReleasedSettingsName);
        return first;
    }
}

/**
 * The settings of the randomizer at the start: those that the app saved, or those in the file of version 2.x, if the
 * host has one, until the app has saved some. Reports what cannot be read, which then has its default value.
 */
export async function ReadRandomizer(rules: IRandomizerRules, storage: ISettingsStorage,
    released: Pick<ISettingsStorage, "Read"> | null, report: ReadReport): Promise<IRandomizerState> {
    const first: IRandomizerState = { AutoRestore: true, Values: rules.SavedValues({}) };

    try {
        const text = await storage.Read();

        if (text !== null) {
            return RestoredState(rules, text, first, report);
        }
    } catch (error: unknown) {
        report(Unreadable(RandomizerSettingsName, error), "UnreadableRandomizerText", RandomizerSettingsName);
        return first;
    }

    return released === null ? first : ReleasedState(rules, released, first, report);
}