import Assert from "node:assert/strict";
import { test } from "node:test";
import type { IListedMember } from "./IListedMember.ts";
import { FirstTiles, type OpenTiles } from "./OpenTiles.ts";

/** A group with as many tiles as the number says, whose names start with that of the group. */
function Group(name: string, count: number): readonly [string, readonly IListedMember[]] {
    return [name, Array.from(Array(count).keys(), place => ({
        Name: `${name}${String(place)}`, Title: name, TitleLanguage: null, Symbol: null, IsBoss: false, Kind: null,
        Icon: null, Elements: [],
    }))];
}

/** How many tiles each group has. */
function Counts(tiles: OpenTiles): readonly number[] {
    return Array.from(tiles.values(), held => held.length);
}

await test("a change that adds hundreds of tiles draws the first of them, and all that showed before", () => {
    const tiles = new Map([Group("First", 150), Group("Second", 150), Group("Third", 150)]);
    Assert.deepEqual(Counts(FirstTiles(tiles, new Map())), [120, 0, 0]);
    Assert.deepEqual(Counts(FirstTiles(tiles, new Map([Group("Third", 100)]))), [120, 0, 100]);
});

await test("a change that adds few tiles draws all of them at once", () => {
    const tiles = new Map([Group("First", 150), Group("Second", 50)]);
    Assert.equal(FirstTiles(tiles, new Map([Group("First", 100)])), tiles);
    Assert.equal(FirstTiles(tiles, tiles), tiles);
});