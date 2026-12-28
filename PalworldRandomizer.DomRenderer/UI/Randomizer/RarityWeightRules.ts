/** The weight of the rarity, which stands at the place of its number in the list. Throws when the list ends before. */
export function WeightOf(weights: readonly number[], rarity: number): number {
    const weight = weights[rarity];

    if (weight === undefined) {
        throw new Error(`The list of ${String(weights.length)} weights has none for the rarity ${String(rarity)}.`);
    }

    return weight;
}

/** How high the bar of the weight is, in percent of the bar of the greatest weight of the rarities. */
export function BarHeight(weight: number, weights: readonly number[], rarities: readonly number[]): number {
    return 100 * weight / Math.max(1, ...rarities.map(rarity => WeightOf(weights, rarity)));
}

/** The list with another weight for the changed rarity. The places that belong to none of the rarities hold 0. */
export function ChangedWeights(weights: readonly number[], rarities: readonly number[], changed: number,
    weight: number): readonly number[] {
    return weights.map((present, place) => {
        if (place === changed) {
            return weight;
        }

        return rarities.includes(place) ? present : 0;
    });
}