import Assert from "node:assert/strict";
import { test } from "node:test";
import { PartAlone, PartNames, SetHidden } from "./ArrangementRules.ts";
import type { IAreaSize } from "./IAreaSize.ts";
import { PartPlace } from "./PartPlaces.ts";
import { FittedTo, IsTooSmall, WithOpenPanel } from "./SmallArea.ts";
import { Column, NewNestedArrangement, Part, Row } from "./TestArrangements.ts";

/** The panels of the arrangement of these tests. */
const _panels: readonly string[] = ["Above", "Right"];

/** A size in rem that has no room for all parts of the arrangement. */
const _small: IAreaSize = { Width: 39, Height: 20 };

await test("an area is too small once its parts have no room side by side or one below the other", () => {
    const nested = NewNestedArrangement();
    Assert.equal(IsTooSmall({ Width: 40, Height: 20 }, nested), false);
    Assert.equal(IsTooSmall({ Width: 39, Height: 20 }, nested), true);
    Assert.equal(IsTooSmall({ Width: 40, Height: 19 }, nested), true);
});

await test("a hidden panel counts too, so that the size alone decides", () => {
    const nested = NewNestedArrangement();
    Assert.equal(IsTooSmall({ Width: 39, Height: 20 }, SetHidden(nested, "Right", true)), true);
});

await test("the least size adds up through rows and columns within each other", () => {
    const nested = Column(1, Row(0.5, Part("Left"), Column(0.5, Part("Top"), Part("Main"))), Part("Bottom", 0.5));
    Assert.equal(IsTooSmall({ Width: 40, Height: 30 }, nested), false);
    Assert.equal(IsTooSmall({ Width: 39, Height: 30 }, nested), true);
    Assert.equal(IsTooSmall({ Width: 40, Height: 29 }, nested), true);
});

await test("a small area hides each panel and leaves the main part open", () => {
    const small = FittedTo(_small, NewNestedArrangement(), _panels);
    Assert.deepEqual(["Above", "Main", "Right"].map(part => PartPlace(small, part).Strip), ["Low", null, "Upright"]);
});

await test("an area with room for all parts, or of an unknown size, shows the arrangement as it is", () => {
    const nested = NewNestedArrangement();
    Assert.deepEqual(FittedTo({ Width: 80, Height: 40 }, nested, _panels), nested);
    Assert.equal(FittedTo(null, nested, _panels), nested);
});

await test("a panel that its share would make too small has its least size", () => {
    const { Place: place } = PartPlace(FittedTo({ Width: 60, Height: 40 }, NewNestedArrangement(), _panels), "Right");
    Assert.equal(Math.round(60 * place.Width.Share), 20);
});

await test("a panel takes the place of the main part, and the strips of the other panels stay", () => {
    const covered = WithOpenPanel(_small, NewNestedArrangement(), _panels, "Above");
    Assert.deepEqual(PartNames(covered), ["Above", "Right"]);
    Assert.equal(PartPlace(covered, "Above").Strip, null);
    Assert.equal(PartPlace(covered, "Right").Strip, "Upright");
});

await test("the one panel of a small area takes the whole area", () => {
    const row = Row(1, Part("Right", 0.2), Part("Main", 0.8));
    Assert.deepEqual(WithOpenPanel(_small, row, ["Right"], "Right"), PartAlone("Right"));
});

await test("a hidden panel of an area with room for all parts opens at its own place", () => {
    const hidden = SetHidden(NewNestedArrangement(), "Right", true);
    const { Left: left, Width: width } = PartPlace(WithOpenPanel({ Width: 80, Height: 40 }, hidden, _panels, "Right"),
        "Right").Place;
    Assert.deepEqual([left.Share, width.Share], [0.75, 0.25]);
});