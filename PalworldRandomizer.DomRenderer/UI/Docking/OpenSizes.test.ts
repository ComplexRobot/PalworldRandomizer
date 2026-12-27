import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Arrangement } from "./Arrangement.ts";
import { TakeOut } from "./ArrangementRules.ts";
import { WithOpenSizes } from "./OpenSizes.ts";
import { PartPlace } from "./PartPlaces.ts";
import { Column, Part, Row } from "./TestArrangements.ts";

/** The part of the width and the part of the height that each part of the names takes of the whole, in percent. */
function Percents(arrangement: Arrangement, ...names: readonly string[]): readonly (readonly number[])[] {
    return names.map(name => {
        const { Width: width, Height: height } = PartPlace(arrangement, name).Place;
        return [Math.round(100 * width.Share), Math.round(100 * height.Share)];
    });
}

await test("without a closed part, each part takes over its size", () => {
    const sizes = Row(1, Part("First", 0.4), Part("Second", 0.6));
    Assert.deepEqual(WithOpenSizes(Row(1, Part("First", 0.25), Part("Second", 0.75)), sizes), sizes);
    Assert.deepEqual(WithOpenSizes(Part("First"), Part("First")), Part("First"));
});

await test("a closed part keeps its share, and the open ones divide the rest as they show", () => {
    const row = Row(1, Part("First", 0.2), Part("Closed", 0.2), Part("Last", 0.6));
    const changed = WithOpenSizes(row, Row(1, Part("First", 0.5), Part("Last", 0.5)));
    Assert.deepEqual(Percents(changed, "First", "Closed", "Last"), [[40, 100], [20, 100], [40, 100]]);
    Assert.deepEqual(Percents(TakeOut(changed, "Closed"), "First", "Last"), [[50, 100], [50, 100]]);
});

await test("a row that joins the one around it while a part is closed gets the sizes in both rows", () => {
    const whole = Row(1, Column(0.6, Row(0.5, Part("Left", 0.5), Part("Middle", 0.5)), Part("Closed", 0.5)),
        Part("Right", 0.4));
    const open = TakeOut(whole, "Closed");
    Assert.equal(open.Kind === "Row" && open.Areas.length, 3);
    const changed = WithOpenSizes(whole, Row(1, Part("Left", 0.2), Part("Middle", 0.6), Part("Right", 0.2)));
    Assert.deepEqual(Percents(changed, "Left", "Middle", "Closed", "Right"),
        [[20, 50], [60, 50], [80, 50], [20, 100]]);
    Assert.deepEqual(Percents(TakeOut(changed, "Closed"), "Left", "Middle", "Right"),
        [[20, 100], [60, 100], [20, 100]]);
});

await test("a column whose parts are all closed keeps its share and the sizes in it", () => {
    const closed = Column(0.5, Part("Top", 0.3), Part("Bottom", 0.7));
    const whole = Row(1, Part("First", 0.25), closed, Part("Last", 0.25));
    const changed = WithOpenSizes(whole, Row(1, Part("First", 0.8), Part("Last", 0.2)));
    Assert.deepEqual(Percents(changed, "First", "Top", "Bottom", "Last"), [[40, 100], [50, 30], [50, 70], [10, 100]]);
});