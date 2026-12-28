import { type ReactNode, useId } from "react";
import { AutoRestoreRow } from "../Randomizer/AutoRestoreRow.tsx";
import type { IRandomizerCommands } from "../Randomizer/IRandomizerCommands.ts";
import type { RandomizerCategory } from "../Randomizer/RandomizerCategory.ts";
import { RandomizerRows } from "../Randomizer/RandomizerRows.tsx";
import { CategoryTitle } from "../Settings/CategoryRules.ts";
import type { Texts } from "../Texts/Texts.ts";

/** What the page Randomizer Settings shows and acts on. */
interface IRandomizerSettingsPageProperties {
    /** The category that shows. */
    readonly Category: RandomizerCategory;

    /** The settings of the randomizer. */
    readonly Randomizer: IRandomizerCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/**
 * The main part of the page Randomizer Settings, which shows one category at a time: its title over the rows of its
 * settings.
 */
export function RandomizerSettingsPage(properties: IRandomizerSettingsPageProperties): ReactNode {
    const { Category: category, Randomizer: randomizer, Texts: texts } = properties;
    const titleId = useId();
    return <section className="randomizer-category" aria-labelledby={titleId}>
        <h2 id={titleId}>{CategoryTitle(category, texts)}</h2>
        <div className="setting-rows">
            <RandomizerRows Category={category} Randomizer={randomizer} Texts={texts} />
            {category === "AdditionalSettings" && <AutoRestoreRow Randomizer={randomizer} Texts={texts} />}
        </div>
    </section>;
}