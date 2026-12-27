import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Arrangement } from "./Arrangement.ts";
import { IsHidden, PartAlone, PartNames, PutAtEdge, SetHidden, WithoutPart } from "./ArrangementRules.ts";
import { NewNestedArrangement } from "./TestArrangements.ts";

/** The arrangement in words, such as Row(List 0.2, Main 0.8), with a star at each hidden part. */
function Described(arrangement: Arrangement | null): string {
    if (arrangement === null) {
        return "none";
    }

    const share = String(arrangement.Share);
    return arrangement.Kind === "Part" ? `${arrangement.Part}${arrangement.IsHidden ? "*" : ""} ${share}`
        : `${arrangement.Kind}(${arrangement.Areas.map(Described).join(", ")}) ${share}`;
}

await test("a panel goes to each edge of an arrangement and leaves the rest of the room to the others", () => {
    const main = PartAlone("Main");
    Assert.equal(Described(PutAtEdge(main, "List", "Left", 0.25)), "Row(List 0.25, Main 0.75) 1");
    Assert.equal(Described(PutAtEdge(main, "List", "Right", 0.25)), "Row(Main 0.75, List 0.25) 1");
    Assert.equal(Described(PutAtEdge(main, "List", "Top", 0.25)), "Column(List 0.25, Main 0.75) 1");
    Assert.equal(Described(PutAtEdge(main, "List", "Bottom", 0.25)), "Column(Main 0.75, List 0.25) 1");
});

await test("a panel at the edge of an arrangement with panels lies beside all of them", () => {
    const nested = NewNestedArrangement();
    Assert.equal(Described(nested), "Row(Column(Above 0.25, Main 0.75) 0.75, Right 0.25) 1");
    Assert.deepEqual(PartNames(nested), ["Above", "Main", "Right"]);
});

await test("a part hides alone, keeps its share and opens again, and the first arrangement stays as it was", () => {
    const nested = NewNestedArrangement();
    const hidden = SetHidden(nested, "Above", true);
    Assert.equal(Described(hidden), "Row(Column(Above* 0.25, Main 0.75) 0.75, Right 0.25) 1");
    Assert.deepEqual(SetHidden(hidden, "Above", false), nested);
    Assert.equal(Described(nested), "Row(Column(Above 0.25, Main 0.75) 0.75, Right 0.25) 1");
});

await test("a row or column is hidden once all its parts are", () => {
    const nested = NewNestedArrangement();
    const one = SetHidden(nested, "Above", true);
    const two = SetHidden(one, "Right", true);
    Assert.deepEqual([one, two, SetHidden(two, "Main", true)].map(IsHidden), [false, false, true]);
});

await test("the neighbors of a part that goes take its room by their shares", () => {
    const nested = NewNestedArrangement();
    const three = PutAtEdge(nested, "Left", "Left", 0.5);
    Assert.equal(Described(WithoutPart(three, "Above")), "Row(Left 0.5, Row(Main 0.75, Right 0.25) 0.5) 1");
    const row: Arrangement = {
        Kind: "Row",
        Share: 1,
        Areas: [{ ...PartAlone("A"), Share: 0.5 }, { ...PartAlone("B"), Share: 0.25 },
            { ...PartAlone("C"), Share: 0.25 }],
    };
    Assert.equal(Described(WithoutPart(row, "A")), "Row(B 0.5, C 0.5) 1");
    Assert.equal(Described(WithoutPart(PartAlone("A"), "A")), "none");
});

await test("an arrangement survives JSON", () => {
    const nested = NewNestedArrangement();
    const hidden = SetHidden(nested, "Right", true);
    Assert.deepEqual(JSON.parse(JSON.stringify(hidden)), hidden);
});