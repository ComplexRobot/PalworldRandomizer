import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Arrangement } from "./Arrangement.ts";
import { MovePart, PlacesFor } from "./MoveRules.ts";
import { Column, Part, Row } from "./TestArrangements.ts";

/** A status above the main part, and results at the right of both. */
function Generate(): Arrangement {
    return Row(1, Column(0.75, Part("Status", 0.25), Part("Main", 0.75)), Part("Results", 0.25));
}

await test("a panel that goes to the other side keeps its width", () => {
    const row = Row(1, Part("List", 0.375), Part("Main", 0.625));
    Assert.deepEqual(MovePart(row, "List", { Neighbor: null, Edge: "Right" }),
        Row(1, Part("Main", 0.625), Part("List", 0.375)));
});

await test("a panel that stood in a row gets a quarter of the height above or below something, and the reverse", () => {
    const row = Row(1, Part("List", 0.375), Part("Main", 0.625));
    Assert.deepEqual(MovePart(row, "List", { Neighbor: null, Edge: "Bottom" }),
        Column(1, Part("Main", 0.75), Part("List", 0.25)));
    Assert.deepEqual(MovePart(Generate(), "Status", { Neighbor: "Results", Edge: "Left" }),
        Row(1, Part("Main", 0.5625), Part("Status", 0.25), Part("Results", 0.1875)));
});

await test("a panel takes at most half of the area that it divides with its new neighbor", () => {
    const row = Row(1, Column(0.25, Part("List", 0.5), Part("Status", 0.5)),
        Column(0.75, Part("Main", 0.5), Part("Results", 0.5)));
    Assert.deepEqual(MovePart(row, "Results", { Neighbor: "List", Edge: "Left" }),
        Row(1, Column(0.25, Row(0.5, Part("Results", 0.5), Part("List", 0.5)), Part("Status", 0.5)),
            Part("Main", 0.75)));
});

await test("a panel that is at the place already changes nothing", () => {
    const generate = Generate();
    Assert.equal(MovePart(generate, "Results", { Neighbor: null, Edge: "Right" }), generate);
    Assert.equal(MovePart(generate, "Status", { Neighbor: "Main", Edge: "Top" }), generate);
});

await test("the only panel of a page can move to each edge", () => {
    Assert.deepEqual(PlacesFor(Row(1, Part("List", 0.25), Part("Main", 0.75)), "List"), [
        { Neighbor: null, Edge: "Left" },
        { Neighbor: null, Edge: "Right" },
        { Neighbor: null, Edge: "Top" },
        { Neighbor: null, Edge: "Bottom" },
    ]);
});

await test("a panel can move to each edge and to each side of another panel and of the main part once", () => {
    Assert.deepEqual(PlacesFor(Generate(), "Status"), [
        { Neighbor: null, Edge: "Left" },
        { Neighbor: null, Edge: "Right" },
        { Neighbor: null, Edge: "Top" },
        { Neighbor: null, Edge: "Bottom" },
        { Neighbor: "Main", Edge: "Right" },
        { Neighbor: "Main", Edge: "Top" },
        { Neighbor: "Main", Edge: "Bottom" },
        { Neighbor: "Results", Edge: "Top" },
        { Neighbor: "Results", Edge: "Bottom" },
    ]);
});

await test("each place gives another arrangement, in which every part has its room", () => {
    const moved = PlacesFor(Generate(), "Results").map(place => MovePart(Generate(), "Results", place));
    Assert.equal(new Set(moved.map(arrangement => JSON.stringify(arrangement))).size, moved.length);
    Assert.equal(moved.length, 9);
});