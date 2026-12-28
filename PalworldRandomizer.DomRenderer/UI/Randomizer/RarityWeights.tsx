import type { ComponentProps, ReactNode } from "react";
import { CaptionedName } from "../Settings/CaptionedName.ts";
import type { LabeledControl } from "../Settings/LabeledControl.ts";
import { NumberBox } from "../Shared/NumberBox.tsx";
import { type Texts, TextWith } from "../Texts/Texts.ts";
import { BarHeight, ChangedWeights, WeightOf } from "./RarityWeightRules.ts";

/** What the editor of the rarity weights shows and does. */
interface IRarityWeightsProperties extends LabeledControl,
    Pick<ComponentProps<typeof NumberBox>, "Least" | "Greatest"> {
    /** The weight of each rarity, at the place of its number. */
    readonly Weights: readonly number[];

    /** The rarities whose weights the user changes, in their order. Every other place of the list holds 0. */
    readonly Rarities: readonly number[];

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes the whole list after each change of a weight. */
    readonly OnChange: (weights: readonly number[]) => void;
}

/** The weights of the rarities side by side, each as a bar over its number. A weight of 0 has no bar. */
export function RarityWeights(properties: IRarityWeightsProperties): ReactNode {
    const { "aria-label": name, disabled: isDisabled, Weights: weights, Rarities: rarities } = properties;
    return <div role="group" className="rarity-weights" id={properties.id} aria-label={name}
        aria-describedby={properties["aria-describedby"]} data-disabled={isDisabled}>
        {rarities.map(rarity => {
            const caption = TextWith(properties.Texts, "RarityText", String(rarity));
            const weight = WeightOf(weights, rarity);
            return <div key={rarity} className="rarity-weight">
                <span className="rarity-caption" aria-hidden="true">{caption}</span>
                <div className="weight-bar">
                    {weight !== 0 && <div style={{ height: `${String(BarHeight(weight, weights, rarities))}%` }} />}
                </div>
                <NumberBox aria-label={CaptionedName(name, caption)} Least={properties.Least}
                    Greatest={properties.Greatest} Value={weight} disabled={isDisabled} OnChange={changed => {
                        properties.OnChange(ChangedWeights(weights, rarities, rarity, changed));
                    }} />
            </div>;
        })}
    </div>;
}