import type { IRandomizerSetting } from "./IRandomizerSetting.ts";

/** The internal names of those of the settings that are the switch of a group of members, in their order. */
export function GroupsAmong(settings: readonly IRandomizerSetting[]): readonly string[] {
    return settings.filter(setting => setting.MemberKind !== null).map(({ Name: group }) => group);
}