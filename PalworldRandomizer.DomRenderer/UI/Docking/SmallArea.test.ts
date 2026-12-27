import Assert from "node:assert/strict";
import { test } from "node:test";
import { PartAlone, PartNames, SetHidden } from "./ArrangementRules.ts";
import { PartPlace } from "./PartPlaces.ts";
import { FittedTo, InPlaceOfMain, IsTooSmall, WithHiddenPanels } from "./SmallArea.ts";
import { NewNestedArrangement } from "./TestArrangements.ts";

/** The panels of the arrangement of these tests. */
const _panels: readonly string[] = ["Above", "Right"];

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

await test("a small area hides each panel and leaves the main part open", () => {
    const nested = NewNestedArrangement();
    const small = WithHiddenPanels(nested, _panels);
    Assert.deepEqual(["Above", "Main", "Right"].map(part => PartPlace(small, part).Strip), ["Low", null, "Upright"]);
});

await test("an area with room for all parts, or of an unknown size, shows the arrangement as it is", () => {
    const nested = NewNestedArrangement();
    Assert.deepEqual(FittedTo({ Width: 80, Height: 40 }, nested, _panels), nested);
    Assert.equal(FittedTo(null, nested, _panels), nested);
    Assert.deepEqual(FittedTo({ Width: 39, Height: 20 }, nested, _panels), WithHiddenPanels(nested, _panels));
});

await test("a panel that its share would make too small has its least size", () => {
    const { Place: place } = PartPlace(FittedTo({ Width: 60, Height: 40 }, NewNestedArrangement(), _panels), "Right");
    Assert.equal(Math.round(60 * place.Width.Share), 20);
});

await test("a panel takes the place of the main part, and the strips of the other panels stay", () => {
    const nested = NewNestedArrangement();
    const small = WithHiddenPanels(nested, _panels);
    const covered = InPlaceOfMain(small, _panels, "Above");
    Assert.deepEqual(PartNames(covered), ["Above", "Right"]);
    Assert.equal(PartPlace(covered, "Above").Strip, null);
    Assert.equal(PartPlace(covered, "Right").Strip, "Upright");
});

await test("the one panel of a small area takes the whole area", () => {
    const small = WithHiddenPanels({
        Kind: "Row", Share: 1, Areas: [{ ...PartAlone("Right"), Share: 0.2 }, { ...PartAlone("Main"), Share: 0.8 }],
    }, _panels);
    Assert.deepEqual(InPlaceOfMain(small, _panels, "Right"), PartAlone("Right"));
});