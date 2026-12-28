import { type ReactNode, useId } from "react";
import type { RandomizerCategory } from "../Randomizer/RandomizerCategory.ts";
import { CategoryTitle } from "../Settings/CategoryRules.ts";
import type { Texts } from "../Texts/Texts.ts";

/** What the page Randomizer Settings shows. */
interface IRandomizerSettingsPageProperties {
    /** The category that shows. */
    readonly Category: RandomizerCategory;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/**
 * The main part of the page Randomizer Settings, which shows one category at a time: its title, below which the rows of
 * its settings have their place.
 */
export function RandomizerSettingsPage(properties: IRandomizerSettingsPageProperties): ReactNode {
    const titleId = useId();
    return <section className="randomizer-category" aria-labelledby={titleId}>
        <h2 id={titleId}>{CategoryTitle(properties.Category, properties.Texts)}</h2>
    </section>;
}