import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Arrangement } from "./Arrangement.ts";
import { PartAlone, PutAtEdge, SetHidden } from "./ArrangementRules.ts";
import type { ILength } from "./ILength.ts";
import type { IPlace } from "./IPlace.ts";
import { OpenPlace, PartPlace } from "./PartPlaces.ts";
import { NewNestedArrangement } from "./TestArrangements.ts";

/** The width and the height of the area of these tests, and the width of a strip in it. */
const _width = 1000;
const _height = 800;
const _strip = 40;

/** The arrangement with each of the parts hidden. */
function Hiding(arrangement: Arrangement, ...parts: readonly string[]): Arrangement {
    return parts.reduce((changed, part) => SetHidden(changed, part, true), arrangement);
}

/** The left, the top, the width and the height of the place in the area of these tests. */
function AreaOf({ Left: left, Top: top, Width: width, Height: height }: IPlace): readonly number[] {
    /** The length in an area of the size, without the error of a sum of fractions. */
    const lengthIn = (length: ILength, size: number): number =>
        Math.round(length.Share * size + length.Strips * _strip);
    return [lengthIn(left, _width), lengthIn(top, _height), lengthIn(width, _width), lengthIn(height, _height)];
}

/** How the strip of the part stands, or that the part is open, and its area. */
function Placed(arrangement: Arrangement, part: string): readonly [string, readonly number[]] {
    const { Place: place, Strip: strip } = PartPlace(arrangement, part);
    return [strip ?? "Open", AreaOf(place)];
}

await test("open parts divide the area by their shares, and a panel at the edge takes the full height", () => {
    const nested = NewNestedArrangement();
    Assert.deepEqual(Placed(nested, "Above"), ["Open", [0, 0, 750, 200]]);
    Assert.deepEqual(Placed(nested, "Main"), ["Open", [0, 200, 750, 600]]);
    Assert.deepEqual(Placed(nested, "Right"), ["Open", [750, 0, 250, 800]]);
});

await test("a panel hidden beside another part leaves an upright strip, and the others take its room", () => {
    const nested = NewNestedArrangement();
    const hidden = Hiding(nested, "Right");
    Assert.deepEqual(Placed(hidden, "Right"), ["Upright", [960, 0, 40, 800]]);
    Assert.deepEqual(Placed(hidden, "Above"), ["Open", [0, 0, 960, 200]]);
    Assert.deepEqual(Placed(hidden, "Main"), ["Open", [0, 200, 960, 600]]);
});

await test("a panel hidden above another part leaves a low strip", () => {
    const nested = NewNestedArrangement();
    const hidden = Hiding(nested, "Above");
    Assert.deepEqual(Placed(hidden, "Above"), ["Low", [0, 0, 750, 40]]);
    Assert.deepEqual(Placed(hidden, "Main"), ["Open", [0, 40, 750, 760]]);
});

await test("a column whose panels are all hidden takes one strip of a row, which their strips share", () => {
    const column = PutAtEdge(PartAlone("First"), "Second", "Bottom", 0.7);
    const start: Arrangement = {
        Kind: "Row", Share: 1, Areas: [{ ...column, Share: 0.4 }, { ...PartAlone("Main"), Share: 0.6 }],
    };
    const hidden = Hiding(start, "First", "Second");
    Assert.deepEqual(Placed(hidden, "First"), ["Upright", [0, 0, 40, 400]]);
    Assert.deepEqual(Placed(hidden, "Second"), ["Upright", [0, 400, 40, 400]]);
    Assert.deepEqual(Placed(hidden, "Main"), ["Open", [40, 0, 960, 800]]);
    Assert.deepEqual(Placed(Hiding(start, "First"), "First"), ["Low", [0, 0, 400, 40]]);
});

await test("two open neighbors of a strip keep their shares of the rest", () => {
    const row = PutAtEdge(PutAtEdge(PartAlone("Main"), "Near", "Right", 0.5), "Far", "Left", 0.2);
    const hidden = Hiding(row, "Far");
    Assert.deepEqual(Placed(hidden, "Main"), ["Open", [40, 0, 480, 800]]);
    Assert.deepEqual(Placed(hidden, "Near"), ["Open", [520, 0, 480, 800]]);
});

await test("a hidden panel has the place at which it opens again", () => {
    const nested = NewNestedArrangement();
    const hidden = Hiding(nested, "Right");
    Assert.deepEqual(AreaOf(OpenPlace(hidden, "Right")), [750, 0, 250, 800]);
    Assert.deepEqual(AreaOf(OpenPlace(hidden, "Above")), [0, 0, 960, 200]);
});

await test("a part that the arrangement does not hold has no place", () => {
    const nested = NewNestedArrangement();
    Assert.throws(() => PartPlace(nested, "Left"), /no part with the name Left/);
});