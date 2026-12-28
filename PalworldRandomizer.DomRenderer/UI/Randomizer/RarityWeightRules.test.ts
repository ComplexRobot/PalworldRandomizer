import Assert from "node:assert/strict";
import { test } from "node:test";
import { BarHeight, ChangedWeights, WeightOf } from "./RarityWeightRules.ts";
import { DefaultWeights, TestRarities } from "./TestWeights.ts";

await test("each rarity has the weight at the place of its number", () => {
    Assert.deepEqual(TestRarities.map(rarity => WeightOf(DefaultWeights, rarity)),
        [60, 60, 60, 25, 25, 10, 10, 5, 1, 1, 1]);
});

await test("a changed weight leaves the others as they are, and the places without a rarity hold 0", () => {
    const changed = ChangedWeights(DefaultWeights, TestRarities, 20, 7);
    Assert.deepEqual(changed, [0, 60, 60, 60, 25, 25, 10, 10, 5, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7]);
    const strayWeights = DefaultWeights.map(weight => weight + 3);
    Assert.deepEqual(ChangedWeights(strayWeights, TestRarities, 4, 0),
        [0, 63, 63, 63, 0, 28, 13, 13, 8, 4, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4]);
});

await test("a bar shows its weight against the greatest weight of the rarities", () => {
    Assert.deepEqual([60, 30, 0].map(weight => BarHeight(weight, DefaultWeights, TestRarities)), [100, 50, 0]);
    const strayWeight = DefaultWeights.with(15, 600);
    Assert.equal(BarHeight(60, strayWeight, TestRarities), 100);
    Assert.equal(BarHeight(0, DefaultWeights.map(() => 0), TestRarities), 0);
});