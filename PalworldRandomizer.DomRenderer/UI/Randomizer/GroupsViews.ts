import { createStore, type StoreApi } from "zustand/vanilla";
import { FirstGroupsView } from "./GroupsView.ts";
import type { IGroupsView } from "./IGroupsView.ts";
import type { MemberKind } from "./MemberKind.ts";

/** What the user looks for in the lists of a tab, as components follow and change it. */
export type GroupsViews = ReadonlyMap<MemberKind, StoreApi<IGroupsView>>;

/** The kinds that have a list. */
const _kinds: readonly MemberKind[] = ["areas", "characters"];

/** The views of a new tab, which stay as long as the tab. */
export function NewGroupsViews(): GroupsViews {
    return new Map(_kinds.map(kind => [kind, createStore(() => FirstGroupsView(kind))] as const));
}

/** The view of the list with the members of the kind. Throws when the views lack it. */
export function ViewOf(views: GroupsViews, kind: MemberKind): StoreApi<IGroupsView> {
    const view = views.get(kind);

    if (view === undefined) {
        throw new Error(`The tab has no view of the ${kind}.`);
    }

    return view;
}