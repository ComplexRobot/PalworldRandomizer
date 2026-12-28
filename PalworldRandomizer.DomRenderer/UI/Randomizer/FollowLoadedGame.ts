import type { IGameFilesCommands } from "../GameFiles/IGameFilesCommands.ts";
import type { IGameFilesState } from "../GameFiles/IGameFilesState.ts";
import type { IGameLists } from "../Host/IGameLists.js";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";

/** The lists of the game whose loading ended well, or null before that and once the files are tested again. */
function ListsIn({ Test: test }: IGameFilesState): IGameLists | null {
    return test?.State?.Kind === "Ready" ? test.State.Lists : null;
}

/**
 * Hands the settings of the randomizer the lists of the game as soon as it is loaded, and null once it no longer is,
 * because the files changed, are tested again or .NET ended.
 */
export function FollowLoadedGame(files: Pick<IGameFilesCommands, "State">,
    randomizer: Pick<IRandomizerCommands, "UseGameLists">): void {
    files.State.subscribe((state, before) => {
        const lists = ListsIn(state);

        if (lists !== ListsIn(before)) {
            randomizer.UseGameLists(lists);
        }
    });
}