import Assert from "node:assert/strict";
import { test } from "node:test";
import { FocusedPlace } from "./TabKeys.ts";

await test("Left and Right move the focus by one tab and go round the ends", () => {
    Assert.deepEqual([0, 1, 2].map(place => FocusedPlace("ArrowRight", place, 3)), [1, 2, 0]);
    Assert.deepEqual([0, 1, 2].map(place => FocusedPlace("ArrowLeft", place, 3)), [2, 0, 1]);
});

await test("Home and End move the focus to the first and the last tab, and another key moves none", () => {
    Assert.equal(FocusedPlace("Home", 1, 3), 0);
    Assert.equal(FocusedPlace("End", 1, 3), 2);
    Assert.equal(FocusedPlace("ArrowDown", 1, 3), null);
});