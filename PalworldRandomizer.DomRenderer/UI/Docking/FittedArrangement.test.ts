import Assert from "node:assert/strict";
import { test } from "node:test";
import { LeastPart, StripSize } from "./AreaMeasures.ts";
import type { Arrangement } from "./Arrangement.ts";
import { SetHidden } from "./ArrangementRules.ts";
import { FittedArrangement } from "./FittedArrangement.ts";
import { PartPlace } from "./PartPlaces.ts";
import { Column, Part, Row } from "./TestArrangements.ts";

/** The arrangement in an area of the width and the height in rem. */
function Fitted(arrangement: Arrangement, width: number, height = 200): Arrangement {
    return FittedArrangement(arrangement, { Width: width, Height: height });
}

/** The widths of the parts of the names in the arrangement, in an area of the width, in rem. */
function Widths(arrangement: Arrangement, width: number, names: readonly string[]): readonly number[] {
    return names.map(name => {
        const { Share: share, Strips: strips } = PartPlace(arrangement, name).Place.Width;
        return Math.round(share * width + strips * StripSize);
    });
}

/** A small part beside two others. */
const _row: Arrangement = Row(1, Part("First", 0.1), Part("Second", 0.2), Part("Third", 0.7));

/** The names of the parts of the row. */
const _names: readonly string[] = ["First", "Second", "Third"];

await test("an area with room for every part shows the sizes of the arrangement", () => {
    Assert.deepEqual(Widths(Fitted(_row, 400), 400, _names), [40, 80, 280]);
});

await test("a part that would be too small has its least size, and the others divide the rest by their shares", () => {
    Assert.deepEqual(Widths(Fitted(_row, 200), 200, _names), [20, 40, 140]);
    Assert.deepEqual(Widths(Fitted(_row, 164), 164, _names), [20, 32, 112]);
    Assert.deepEqual(Widths(Fitted(_row, 92), 92, _names), [20, 20, 52]);
});

await test("an area with just enough room gives each part its least size", () => {
    Assert.deepEqual(Widths(Fitted(_row, 60), 60, _names), [20, 20, 20]);
});

await test("an area without room for all parts keeps their shares", () => {
    Assert.deepEqual(Fitted(_row, 59), _row);
    Assert.deepEqual(Fitted(_row, 0), _row);
});

await test("a strip keeps its size and its share", () => {
    const hidden = SetHidden(_row, "Second", true);
    const fitted = Fitted(hidden, 120);
    Assert.deepEqual(Widths(fitted, 120, _names), [20, 2, 98]);
    Assert.deepEqual(fitted.Kind === "Row" ? fitted.Areas[1] : undefined, { ...Part("Second", 0.2), IsHidden: true });
    const allHidden = _names.reduce((arrangement, name) => SetHidden(arrangement, name, true), _row);
    Assert.deepEqual(Fitted(allHidden, 120), allHidden);
});

await test("a row in a column in a row has room for its parts, and each direction has its own least size", () => {
    const inner = Row(0.02, Part("Left", 0.5), Part("Right", 0.5));
    const nested = Row(1, Part("First", 0.9), Column(0.1, Part("Top", 0.98), inner));
    const fitted = Fitted(nested, 200);
    Assert.deepEqual(Widths(fitted, 200, ["First", "Top", "Left", "Right"]), [160, 40, 20, 20]);
    Assert.equal(Math.round(PartPlace(fitted, "Left").Place.Height.Share * 200), LeastPart.Height);
});

await test("the strips of a column whose parts are all hidden each take their width from the open parts", () => {
    const column = Column(0.4, Part("First", 0.5), Part("Second", 0.5));
    const hidden = SetHidden(SetHidden(column, "First", true), "Second", true);
    const fitted = Fitted(Row(1, hidden, Part("Third", 0.1), Part("Fourth", 0.5)), 64);
    Assert.deepEqual(Widths(fitted, 64, ["First", "Second", "Third", "Fourth"]), [2, 2, 20, 40]);
    const nested = Row(1, Part("Beside", 0.9), Column(0.1, Part("Top", 0.5), Row(0.5, hidden, Part("Right", 0.6))));
    Assert.deepEqual(Widths(Fitted(nested, 200), 200, ["Beside", "Top", "First", "Second", "Right"]),
        [176, 24, 2, 2, 20]);
});