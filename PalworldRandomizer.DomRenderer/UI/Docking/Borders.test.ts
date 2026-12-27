import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Arrangement } from "./Arrangement.ts";
import { SetHidden } from "./ArrangementRules.ts";
import { BorderSides, BordersOf } from "./Borders.ts";
import { Column, Part, Row } from "./TestArrangements.ts";

/** A list beside a column of a status above the main part, with results at the right of both. */
const _nested: Arrangement = Row(1, Part("List", 0.25), Column(0.5, Part("Status", 0.25), Part("Main", 0.75)),
    Part("Results", 0.25));

/** Each border of the arrangement as the parts before it, the way that leads to it and its neighbors. */
function Outline(arrangement: Arrangement): readonly string[] {
    return BordersOf(arrangement).map(border => `${border.PartsBefore.join("+")} in ${border.Direction} `
        + `[${border.Path.join()}] ${String(border.Before)}|${String(border.After)}`);
}

await test("a border stands between each two neighbors of each row and column", () => {
    Assert.deepEqual(Outline(_nested),
        ["List in Row [] 0|1", "Status+Main in Row [] 1|2", "Status in Column [1] 0|1"]);
    Assert.deepEqual(Outline(Part("Main")), []);
});

await test("two open neighbors with strips between them have one border, and a strip has none", () => {
    const row = Row(1, Part("First", 0.25), Part("Second", 0.25), Part("Third", 0.5));
    Assert.deepEqual(Outline(SetHidden(row, "Second", true)), ["First in Row [] 0|2"]);
    Assert.deepEqual(Outline(SetHidden(row, "Third", true)), ["First in Row [] 0|1"]);
    Assert.deepEqual(Outline(SetHidden(_nested, "Status", true)), ["List in Row [] 0|1", "Main in Row [] 1|2"]);
    Assert.deepEqual(Outline(SetHidden(SetHidden(_nested, "Status", true), "Main", true)), ["List in Row [] 0|2"]);
});

await test("a border stands before the strips of a column whose parts are all hidden", () => {
    const start = Row(1, Part("First", 0.5), Column(0.25, Part("Upper", 0.5), Part("Lower", 0.5)), Part("Last", 0.25));
    const [border, ...others] = BordersOf(SetHidden(SetHidden(start, "Upper", true), "Lower", true));
    Assert.ok(border);
    Assert.equal(others.length, 0);
    Assert.equal(border.Place.Left.Strips.toFixed(2), "-1.33");
    Assert.equal(border.Place.Left.Share.toFixed(2), "0.67");
});

await test("a border stands at the end of the area before it and is as long as the area", () => {
    const [list, middle, status] = BordersOf(_nested).map(border => border.Place);
    Assert.deepEqual(list, {
        Left: { Share: 0.25, Strips: 0 }, Top: { Share: 0, Strips: 0 },
        Width: { Share: 0, Strips: 0 }, Height: { Share: 1, Strips: 0 },
    });
    Assert.deepEqual([middle?.Left, middle?.Height], [{ Share: 0.75, Strips: 0 }, { Share: 1, Strips: 0 }]);
    Assert.deepEqual(status, {
        Left: { Share: 0.25, Strips: 0 }, Top: { Share: 0.25, Strips: 0 },
        Width: { Share: 0.5, Strips: 0 }, Height: { Share: 0, Strips: 0 },
    });
});

await test("each open part that ends at a border leaves space there", () => {
    /** The sides of each part of the arrangement at which it leaves space. */
    function Sides(arrangement: Arrangement): readonly string[] {
        return ["List", "Status", "Main", "Results"].map(part => BorderSides(arrangement, part).join("+"));
    }

    Assert.deepEqual(Sides(_nested), ["Right", "Right+Bottom", "Right", ""]);
    Assert.deepEqual(Sides(SetHidden(_nested, "Status", true)), ["Right", "", "Right", ""]);
    Assert.deepEqual(Sides(SetHidden(_nested, "Results", true)), ["Right", "Bottom", "", ""]);
});