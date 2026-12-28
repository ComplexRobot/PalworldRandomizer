import { JsonObject, ParsedSettings } from "../Settings/SavedSettings.ts";
import type { IRandomizerRules } from "./IRandomizerRules.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import { SameJson } from "./SameJson.ts";

/** What a saved text holds. */
interface ISavedRandomizer {
    /** The switch and the values, each of which is good. */
    readonly State: IRandomizerState;

    /** The name and the JSON text of each part of the state that the text holds with a wrong value. */
    readonly Wrong: readonly string[];
}

/** Each held value that the app changed to a good one, as its name and its JSON text. */
function WrongIn(held: object, good: Readonly<Record<string, unknown>>): readonly string[] {
    return Object.entries(good)
        .filter(([name, value]) => Object.hasOwn(held, name) && !SameJson(Reflect.get(held, name), value))
        .map(([name]) => `${name} ${JSON.stringify(Reflect.get(held, name))}`);
}

/** The settings of the randomizer in the saved text. Throws when it holds none. */
export function SavedRandomizer(rules: IRandomizerRules, text: string): ISavedRandomizer {
    const saved = ParsedSettings(text);
    const held = JsonObject(Reflect.get(saved, "Values"));
    const values = rules.SavedValues(held);
    const autoRestore = Reflect.get(saved, "AutoRestore") !== false;
    return {
        State: { AutoRestore: autoRestore, Values: values },
        Wrong: [...WrongIn(saved, { AutoRestore: autoRestore }), ...WrongIn(held, values)],
    };
}

/** The saved settings that a change keeps, or null when nothing is saved or the text cannot be read. */
export function KeptState(rules: IRandomizerRules, text: string | null): IRandomizerState | null {
    try {
        return text === null ? null : SavedRandomizer(rules, text).State;
    } catch {
        return null;
    }
}