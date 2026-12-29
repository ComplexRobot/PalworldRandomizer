import Assert from "node:assert/strict";
import { test } from "node:test";
import { FirstTiles } from "./OpenTiles.ts";
import { Counts, Group, MostNewTiles } from "./TestOpenTiles.ts";

await test("a change that adds hundreds of tiles draws the first of them, and all that showed before", () => {
    const tiles = new Map([Group("First", 150), Group("Second", 150), Group("Third", 150)]);
    Assert.deepEqual(Counts(FirstTiles(tiles, new Map())), [MostNewTiles, 0, 0]);
    Assert.deepEqual(Counts(FirstTiles(tiles, new Map([Group("Third", 100)]))), [MostNewTiles, 0, 100]);
});

await test("a change that adds few tiles draws all of them at once", () => {
    const tiles = new Map([Group("First", 150), Group("Second", 50)]);
    Assert.equal(FirstTiles(tiles, new Map([Group("First", 100)])), tiles);
    Assert.equal(FirstTiles(tiles, tiles), tiles);
});