/**
 * The areas and characters that the user turned on or off alone: for each group, under the internal name of its
 * setting, the names of the members whose state is the opposite of its switch. A group without such members is missing.
 */
export type ChangedMembers = Readonly<Record<string, readonly string[]>>;

/** The changed members without the groups whose list is empty. */
export function WithoutEmptyGroups(changed: ChangedMembers): ChangedMembers {
    return Object.fromEntries(Object.entries(changed).filter(([, names]) => names.length > 0));
}

/** The changed members with these ones in the group in place of its present ones. */
export function WithGroup(changed: ChangedMembers, group: string, names: readonly string[]): ChangedMembers {
    return WithoutEmptyGroups({ ...changed, [group]: names });
}