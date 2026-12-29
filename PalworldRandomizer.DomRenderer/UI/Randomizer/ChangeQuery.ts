import type { StoreApi } from "zustand/vanilla";
import { WithQuery } from "./GroupsView.ts";
import type { IGroupsView } from "./IGroupsView.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import { ChangedQuery } from "./MemberQuery.ts";
import { MembersOn } from "./MemberSwitches.ts";
import type { QueryChange } from "./QueryChange.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";

/**
 * Changes what the user looks for in the list. From then on, the filter for the selected members goes by who is on
 * now.
 */
export function ChangeQuery(view: StoreApi<IGroupsView>, randomizer: IRandomizerCommands, change: QueryChange): void {
    const on = MembersOn(randomizer.Members.getState() ?? new Map(), RandomizerSettings, randomizer.State.getState());
    view.setState(before => WithQuery(before, ChangedQuery(before.Query, change, on)));
}

/** Has the filter for the selected members go by those of the loaded game, once it is another one than before. */
export function TakeGame(view: StoreApi<IGroupsView>, randomizer: IRandomizerCommands): void {
    const game = randomizer.Lists.getState();

    if (game !== null && game !== view.getState().Game) {
        ChangeQuery(view, randomizer, {});
        view.setState({ Game: game });
    }
}