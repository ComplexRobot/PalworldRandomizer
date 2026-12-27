import Assert from "node:assert/strict";
import { test } from "node:test";
import { PartAlone, PutAtEdge, PutBeside, SetHidden, TakeOut } from "./ArrangementRules.ts";
import { Column, Part, Row } from "./TestArrangements.ts";

await test("a part at an edge of a part alone makes a row or a column of the two", () => {
    const main = PartAlone("Main");
    Assert.deepEqual(PutAtEdge(main, "List", "Left", 0.25), Row(1, Part("List", 0.25), Part("Main", 0.75)));
    Assert.deepEqual(PutAtEdge(main, "List", "Right", 0.25), Row(1, Part("Main", 0.75), Part("List", 0.25)));
    Assert.deepEqual(PutAtEdge(main, "List", "Top", 0.25), Column(1, Part("List", 0.25), Part("Main", 0.75)));
    Assert.deepEqual(PutAtEdge(main, "List", "Bottom", 0.25), Column(1, Part("Main", 0.75), Part("List", 0.25)));
});

await test("a part at an end of a row or a column becomes a member, and the others keep their proportions", () => {
    const row = Row(1, Part("List", 0.25), Part("Main", 0.75));
    Assert.deepEqual(PutAtEdge(row, "New", "Left", 0.5),
        Row(1, Part("New", 0.5), Part("List", 0.125), Part("Main", 0.375)));
    Assert.deepEqual(PutAtEdge(row, "New", "Right", 0.5),
        Row(1, Part("List", 0.125), Part("Main", 0.375), Part("New", 0.5)));
    const column = Column(1, Part("List", 0.25), Part("Main", 0.75));
    Assert.deepEqual(PutAtEdge(column, "New", "Top", 0.5),
        Column(1, Part("New", 0.5), Part("List", 0.125), Part("Main", 0.375)));
    Assert.deepEqual(PutAtEdge(column, "New", "Bottom", 0.5),
        Column(1, Part("List", 0.125), Part("Main", 0.375), Part("New", 0.5)));
});

await test("a part at the long side of a row stands above or below the whole row", () => {
    const row = Row(1, Part("List", 0.25), Part("Main", 0.75));
    Assert.deepEqual(PutAtEdge(row, "New", "Top", 0.25),
        Column(1, Part("New", 0.25), Row(0.75, Part("List", 0.25), Part("Main", 0.75))));
});

await test("a part takes at most half of the area that it divides", () => {
    Assert.deepEqual(PutAtEdge(Part("Main"), "New", "Left", 0.75), Row(1, Part("New", 0.5), Part("Main", 0.5)));
});

await test("a part beside a member of a row joins the row there", () => {
    const row = Row(1, Part("List", 0.25), Part("Main", 0.75));
    const joined = Row(1, Part("List", 0.125), Part("New", 0.5), Part("Main", 0.375));
    Assert.deepEqual(PutBeside(row, "New", "List", "Right", 0.5), joined);
    Assert.deepEqual(PutBeside(row, "New", "Main", "Left", 0.5), joined);
});

await test("a part above or below a member of a row divides the area of this member alone", () => {
    const row = Row(1, Part("List", 0.25), Part("Main", 0.75));
    Assert.deepEqual(PutBeside(row, "New", "List", "Bottom", 0.25),
        Row(1, Column(0.25, Part("List", 0.75), Part("New", 0.25)), Part("Main", 0.75)));
});

await test("the share of a part in a smaller area is that of the whole width or height", () => {
    const row = Row(1, Column(0.5, Part("Top", 0.5), Part("Bottom", 0.5)), Part("Main", 0.5));
    Assert.deepEqual(PutBeside(row, "New", "Top", "Left", 0.125),
        Row(1, Column(0.5, Row(0.5, Part("New", 0.25), Part("Top", 0.75)), Part("Bottom", 0.5)), Part("Main", 0.5)));
});

await test("the room of a part that is taken out goes to the others in the proportions of their sizes", () => {
    const row = Row(1, Part("List", 0.25), Part("Main", 0.5), Part("Results", 0.25));
    Assert.deepEqual(TakeOut(row, "Main"), Row(1, Part("List", 0.5), Part("Results", 0.5)));
    Assert.deepEqual(TakeOut(row, "Missing"), row);
});

await test("a row or a column with one area left gives way to this area", () => {
    const row = Row(1, Column(0.25, Part("List", 0.5), Part("Status", 0.5)), Part("Main", 0.75));
    Assert.deepEqual(TakeOut(row, "Status"), Row(1, Part("List", 0.25), Part("Main", 0.75)));
    Assert.deepEqual(TakeOut(TakeOut(row, "Status"), "List"), Part("Main"));
});

await test("no row stands directly in a row after a part is taken out", () => {
    const row = Row(1, Column(0.5, Part("Status", 0.5), Row(0.5, Part("List", 0.25), Part("Main", 0.75))),
        Part("Results", 0.5));
    Assert.deepEqual(TakeOut(row, "Status"),
        Row(1, Part("List", 0.125), Part("Main", 0.375), Part("Results", 0.5)));
});

await test("the last part cannot be taken out", () => {
    Assert.throws(() => TakeOut(Part("Main"), "Main"), /Main/);
});

await test("a hidden part stays hidden while another one comes and goes", () => {
    const row = SetHidden(Row(1, Part("List", 0.5), Part("Main", 0.5)), "List", true);
    Assert.deepEqual(TakeOut(PutAtEdge(row, "New", "Top", 0.25), "New"), row);
    Assert.deepEqual(TakeOut(PutAtEdge(row, "New", "Right", 0.5), "New"), row);
});