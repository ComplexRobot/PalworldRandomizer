import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Arrangement } from "./Arrangement.ts";
import { PartAlone, PutAtEdge, SetHidden } from "./ArrangementRules.ts";
import type { ILength } from "./ILength.ts";
import type { IPlace } from "./IPlace.ts";
import { PartPlace } from "./PartPlaces.ts";
import { Column, NewNestedArrangement, Part, Row } from "./TestArrangements.ts";

/** The width and the height of the area of these tests, and the width of a strip in it. */
const _width = 1000;
const _height = 800;
const _strip = 40;

/** The arrangement with each of the parts hidden. */
function Hiding(arrangement: Arrangement, ...parts: readonly string[]): Arrangement {
    return parts.reduce((changed, part) => SetHidden(changed, part, true), arrangement);
}

/** The length in an area of the size, without the error of a sum of fractions. */
function PixelsOf(length: ILength, size: number): number {
    return Math.round(length.Share * size + length.Strips * _strip);
}

/** The left, the top, the width and the height of the place in the area of these tests. */
function AreaOf({ Left: left, Top: top, Width: width, Height: height }: IPlace): readonly number[] {
    return [PixelsOf(left, _width), PixelsOf(top, _height), PixelsOf(width, _width), PixelsOf(height, _height)];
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

await test("each hidden panel of a column beside the main part has an upright strip of the full height", () => {
    const start = Row(1, Column(0.4, Part("First", 0.3), Part("Second", 0.7)), Part("Main", 0.6));
    const hidden = Hiding(start, "First", "Second");
    Assert.deepEqual(Placed(hidden, "First"), ["Upright", [0, 0, 40, 800]]);
    Assert.deepEqual(Placed(hidden, "Second"), ["Upright", [40, 0, 40, 800]]);
    Assert.deepEqual(Placed(hidden, "Main"), ["Open", [80, 0, 920, 800]]);
    Assert.deepEqual(Placed(Hiding(start, "First"), "First"), ["Low", [0, 0, 400, 40]]);
});

await test("each hidden panel of a row below the main part has a low strip of the full width", () => {
    const start = Column(1, Part("Main", 0.6), Row(0.4, Part("First", 0.3), Part("Second", 0.7)));
    const hidden = Hiding(start, "First", "Second");
    Assert.deepEqual(Placed(hidden, "Main"), ["Open", [0, 0, 1000, 720]]);
    Assert.deepEqual(Placed(hidden, "First"), ["Low", [0, 720, 1000, 40]]);
    Assert.deepEqual(Placed(hidden, "Second"), ["Low", [0, 760, 1000, 40]]);
});

await test("the strips of a row in a column in a row stand side by side too", () => {
    const inner = Column(0.5, Part("First", 0.5), Row(0.5, Part("Second", 0.5), Part("Third", 0.5)));
    const hidden = Hiding(Row(1, Part("Main", 0.5), inner), "First", "Second", "Third");
    Assert.deepEqual(["First", "Second", "Third"].map(part => Placed(hidden, part)),
        [880, 920, 960].map(left => ["Upright", [left, 0, 40, 800]]));
});

await test("two open neighbors of a strip keep their shares of the rest", () => {
    const row = PutAtEdge(PutAtEdge(PartAlone("Main"), "Near", "Right", 0.5), "Far", "Left", 0.2);
    const hidden = Hiding(row, "Far");
    Assert.deepEqual(Placed(hidden, "Main"), ["Open", [40, 0, 480, 800]]);
    Assert.deepEqual(Placed(hidden, "Near"), ["Open", [520, 0, 480, 800]]);
});

await test("a part that the arrangement does not hold has no place", () => {
    const nested = NewNestedArrangement();
    Assert.throws(() => PartPlace(nested, "Left"), /no part with the name Left/);
});