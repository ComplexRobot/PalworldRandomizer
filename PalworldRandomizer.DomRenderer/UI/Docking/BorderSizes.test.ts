import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Arrangement } from "./Arrangement.ts";
import { SetHidden } from "./ArrangementRules.ts";
import { BorderMove, BorderPosition, BorderReturn } from "./BorderSizes.ts";
import { BordersOf } from "./Borders.ts";
import type { IAreaMeasures } from "./IAreaMeasures.ts";
import type { IBorder } from "./IBorder.ts";
import { Column, Part, Row } from "./TestArrangements.ts";

/** An area of 1000 rem with strips of 40 rem, in which a part needs 100. */
const _measures: IAreaMeasures = { Area: 1000, LeastPart: 100, Strip: 40 };

/** Three parts side by side. */
const _row: Arrangement = Row(1, Part("First", 0.25), Part("Second", 0.25), Part("Third", 0.5));

/** The border at the place among those of the arrangement, counted from 0. */
function BorderAt(arrangement: Arrangement, place: number): IBorder {
    const border = BordersOf(arrangement)[place];
    Assert.ok(border);
    return border;
}

/** The arrangement after a move of its border at the place by the distance. */
function Moved(arrangement: Arrangement, place: number, distance: number, measures = _measures): Arrangement {
    return BorderMove(arrangement, arrangement, BorderAt(arrangement, place), measures, distance)(arrangement);
}

/** The shares of the areas of a row or a column, in thousandths. */
function Shares(arrangement: Arrangement): readonly number[] {
    return arrangement.Kind === "Part" ? [] : arrangement.Areas.map(area => Math.round(1000 * area.Share));
}

await test("a border changes the sizes of its two neighbors alone, by the way that it moves", () => {
    Assert.deepEqual(Shares(Moved(_row, 0, 100)), [350, 150, 500]);
    Assert.deepEqual(Shares(Moved(_row, 0, -100)), [150, 350, 500]);
    Assert.deepEqual(Shares(Moved(_row, 1, 100)), [250, 350, 400]);
});

await test("a border stops where a neighbor has its least length", () => {
    Assert.deepEqual(Shares(Moved(_row, 0, -1000)), [100, 400, 500]);
    Assert.deepEqual(Shares(Moved(_row, 0, Infinity)), [400, 100, 500]);
    Assert.deepEqual(Shares(Moved(_row, 0, -Infinity, { ..._measures, LeastPart: 200 })), [200, 300, 500]);
});

await test("a neighbor in an area without room for all parts grows and gets no smaller", () => {
    const small: IAreaMeasures = { ..._measures, Area: 300 };
    Assert.deepEqual(Shares(Moved(_row, 0, -10, small)), [250, 250, 500]);
    Assert.deepEqual(Shares(Moved(_row, 0, 10, small)), [250, 250, 500]);
    Assert.deepEqual(Shares(Moved(_row, 1, -15, small)), [250, 250, 500]);
    Assert.deepEqual(Shares(Moved(_row, 1, 15, small)), [250, 300, 450]);
});

await test("the neighbors of a strip change their sizes, and the strip keeps its share for when it opens", () => {
    const withStrip = SetHidden(_row, "Second", true);
    const moved = Moved(withStrip, 0, 96);
    Assert.deepEqual(Shares(moved), [325, 250, 425]);
    Assert.deepEqual(Shares(SetHidden(moved, "Second", false)), [325, 250, 425]);
});

await test("an area of several parts keeps room for each of them across and along its direction", () => {
    const across = Row(1, Column(0.5, Part("Top", 0.5), Part("Bottom", 0.5)), Part("Main", 0.5));
    Assert.deepEqual(Shares(Moved(across, 0, -Infinity)), [100, 900]);
    const along = Row(1, Column(0.5, Row(0.5, Part("Left", 0.25), Part("Right", 0.75)), Part("Bottom", 0.5)),
        Part("Main", 0.5));
    Assert.deepEqual(Shares(Moved(along, 0, -Infinity)), [200, 800]);
    Assert.deepEqual(Shares(Moved(SetHidden(along, "Left", true), 0, -Infinity)), [140, 860]);
});

await test("a border in a row in a column finds its neighbors, and the rest stays the same", () => {
    const inner = Row(0.5, Part("Left", 0.5), Part("Right", 0.5));
    const moved = Moved(Column(1, Part("Top", 0.5), inner), 1, 100);
    Assert.deepEqual(moved, Column(1, Part("Top", 0.5), Row(0.5, Part("Left", 0.6), Part("Right", 0.4))));
});

await test("the return gives the neighbors the exact sizes that they had", () => {
    Assert.deepEqual(BorderReturn(_row, BorderAt(_row, 0))(Moved(_row, 0, 33)), _row);
});

await test("a move starts from the sizes that show, and the arrangement takes them over", () => {
    const shown = Row(1, Part("First", 0.3), Part("Second", 0.2), Part("Third", 0.5));
    Assert.deepEqual(Shares(BorderMove(_row, shown, BorderAt(shown, 1), _measures, 100)(_row)), [300, 300, 400]);
});

await test("a border that does not move from where it shows brings the sizes of the arrangement back", () => {
    const arrangement = Row(1, Part("First", 0.05), Part("Second", 0.45), Part("Third", 0.5));
    const shown = Row(1, Part("First", 0.1), Part("Second", 0.4), Part("Third", 0.5));
    const border = BorderAt(shown, 0);
    Assert.deepEqual(BorderMove(arrangement, shown, border, _measures, -100)(arrangement), arrangement);
    Assert.deepEqual(BorderMove(arrangement, shown, border, _measures, 0)(Moved(arrangement, 0, 200)), arrangement);
});

await test("the position is the percentage of the neighbor before the border", () => {
    Assert.equal(BorderPosition(_row, BorderAt(_row, 0)), 50);
    Assert.equal(BorderPosition(_row, BorderAt(_row, 1)), 33);
});