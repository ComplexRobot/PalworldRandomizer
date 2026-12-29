import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render } from "@testing-library/react";
import { type ReactNode, useLayoutEffect } from "react";
import { flushSync } from "react-dom";
import { useStore } from "zustand";
import { createStore, type StoreApi } from "zustand/vanilla";
import { useDrawnTiles } from "./DrawnTiles.tsx";
import { FirstGroupsView } from "./GroupsView.ts";
import type { ILoadedMembers } from "./ILoadedMembers.ts";
import { Counts, Group, MostNewTiles } from "./TestOpenTiles.ts";

/** The view of a list, whose groups are all open while something filters. */
const _view = FirstGroupsView("characters");

/** The members that match a filter, as many in each of two groups as the numbers say. */
function Matches(first: number, second: number): ILoadedMembers {
    const groups = [Group("First", first), Group("Second", second)];
    return {
        Facts: { Orders: [], Filters: [], MembersBy: () => [] }, IsFiltering: true,
        Names: new Map(groups.map(([group, members]) => [group, members.map(({ Name: name }) => name)] as const)),
        Groups: new Map(groups),
    };
}

/** What a page with the matches follows and tells. */
interface IMatchesProperties {
    /** The members that match. */
    readonly Shown: StoreApi<ILoadedMembers>;

    /** Takes how many tiles of each group the page has, after each time it draws others. */
    readonly OnDrawn: (counts: readonly number[]) => void;
}

/** A page that only counts its tiles. */
function CountedMatches({ Shown: shown, OnDrawn: onDrawn }: IMatchesProperties): ReactNode {
    const tiles = useDrawnTiles(useStore(shown), _view);
    useLayoutEffect(() => {
        onDrawn(Counts(tiles));
    }, [tiles, onDrawn]);
    return null;
}

/** Shows the matches in a page, and returns the function for other ones and how many tiles of each group it drew. */
function DrawMatches(matches: ILoadedMembers) {
    const shown = createStore(() => matches);
    const drawn: (readonly number[])[] = [];
    render(<CountedMatches Shown={shown} OnDrawn={counts => {
        drawn.push(counts);
    }} />);

    /** Shows other matches at once, as after a click. */
    function Show(next: ILoadedMembers): void {
        flushSync(() => {
            shown.setState(next, true);
        });
    }

    return { Drawn: drawn, Show };
}

afterEach(cleanup);

await test("a page draws all tiles at first, and after a change the first new ones before the others", () => {
    const { Drawn: drawn, Show: show } = DrawMatches(Matches(300, 0));
    act(() => {
        show(Matches(300, 600));
    });
    Assert.deepEqual(drawn, [[300, 0], [300, MostNewTiles], [300, 600]]);
});

await test("a change that comes after the others keeps every tile that stays", () => {
    const { Drawn: drawn, Show: show } = DrawMatches(Matches(300, 0));
    act(() => {
        show(Matches(300, 600));
    });
    act(() => {
        show(Matches(300, 900));
    });
    Assert.deepEqual(drawn.slice(-2), [[300, 600 + MostNewTiles], [300, 900]]);
});

await test("a change that comes before the others adds no more tiles at once", () => {
    const { Drawn: drawn, Show: show } = DrawMatches(Matches(300, 0));
    act(() => {
        show(Matches(0, 600));
        show(Matches(300, 600));
    });
    Assert.deepEqual(drawn, [[300, 0], [0, MostNewTiles], [MostNewTiles, MostNewTiles], [300, 600]]);
});