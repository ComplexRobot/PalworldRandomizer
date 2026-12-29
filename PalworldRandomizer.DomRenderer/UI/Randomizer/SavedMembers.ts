import type { ChangedMembers } from "./ChangedMembers.ts";
import { GroupsAmong } from "./GroupsAmong.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";

/** The names in the saved list of a group, each once, or none when it is no list. */
function NamesIn(saved: unknown): readonly string[] {
    const names: readonly unknown[] = Array.isArray(saved) ? saved : [];
    return [...new Set(names.filter(name => typeof name === "string"))];
}

/**
 * The changed members of every group in those that the app saved, an object with the internal names of the settings as
 * its keys. A group has an empty list when it is missing or no list of names is there.
 */
export function SavedMembers(settings: readonly IRandomizerSetting[], saved: object): ChangedMembers {
    return Object.fromEntries(GroupsAmong(settings).map(group =>
        [group, NamesIn(Reflect.get(saved, group))] as const));
}