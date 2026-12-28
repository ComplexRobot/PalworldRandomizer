import { JsonObject, ParsedSettings } from "../Settings/JsonObject.ts";
import { WithoutEmptyGroups } from "./ChangedMembers.ts";
import type { IRandomizerRules } from "./IRandomizerRules.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import { SameJson } from "./SameJson.ts";
import type { StateChange } from "./StateChange.ts";

/** The name of the changed members in the saved text. */
const _membersName = "ChangedMembers";

/** What a saved text holds. */
interface ISavedRandomizer {
    /** The switch, the values and the changed members, each of which is good. */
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

/** The saved changed members, or an empty object when they are missing or no object. */
function MembersHeld(saved: object): object {
    try {
        return JsonObject(Reflect.get(saved, _membersName));
    } catch {
        return {};
    }
}

/**
 * The settings of the randomizer in the saved text. Throws when it holds no values. Changed members that are wrong cost
 * none of the values.
 */
export function SavedRandomizer(rules: IRandomizerRules, text: string): ISavedRandomizer {
    const saved = ParsedSettings(text);
    const held = JsonObject(Reflect.get(saved, "Values"));
    const values = rules.SavedValues(held);
    const heldMembers = MembersHeld(saved);
    const members = rules.SavedMembers(heldMembers);
    const autoRestore = Reflect.get(saved, "AutoRestore") !== false;
    return {
        State: { AutoRestore: autoRestore, Values: values, ChangedMembers: WithoutEmptyGroups(members) },
        Wrong: [
            ...WrongIn(saved, { AutoRestore: autoRestore, [_membersName]: heldMembers }), ...WrongIn(held, values),
            ...WrongIn(heldMembers, members).map(group => `${_membersName} ${group}`),
        ],
    };
}

/**
 * The saved settings after the change, which keeps what another copy of the app saved. The present settings take their
 * place when nothing is saved or the text cannot be read.
 */
export function ChangedState(rules: IRandomizerRules, text: string | null, present: IRandomizerState,
    change: StateChange): IRandomizerState {
    if (text === null) {
        return present;
    }

    let saved: IRandomizerState;

    try {
        saved = SavedRandomizer(rules, text).State;
    } catch {
        return present;
    }

    return change(saved);
}