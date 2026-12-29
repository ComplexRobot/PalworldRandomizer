import { type ReactNode, useId } from "react";
import { AutoRestoreRow } from "../Randomizer/AutoRestoreRow.tsx";
import type { GroupsViews } from "../Randomizer/GroupsViews.ts";
import { MemberGroups } from "../Randomizer/MemberGroups.tsx";
import type { RandomizerCategory } from "../Randomizer/RandomizerCategory.ts";
import { RandomizerRows } from "../Randomizer/RandomizerRows.tsx";
import { MemberKindOf } from "../Randomizer/RandomizerSettings.ts";
import { CategoryTitle } from "../Settings/CategoryRules.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IPageServices } from "./IPageServices.ts";

/** What the page Randomizer Settings shows and acts on. */
interface IRandomizerSettingsPageProperties {
    /** The category that shows. */
    readonly Category: RandomizerCategory;

    /** What the pages of all tabs show and change together. */
    readonly Services: IPageServices;

    /** What the user looks for in the lists of the tab. */
    readonly Views: GroupsViews;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Opens the category Setup, which takes the game files. */
    readonly OnOpenSetup: () => void;
}

/**
 * The main part of the page Randomizer Settings, which shows one category at a time: its title over the rows of its
 * settings. The groups of areas or characters open to their members.
 */
export function RandomizerSettingsPage(properties: IRandomizerSettingsPageProperties): ReactNode {
    const { Category: category, Services: services, Texts: texts } = properties;
    const { Randomizer: randomizer } = services;
    const kind = MemberKindOf(category);
    const titleId = useId();
    return <section className="randomizer-category" aria-labelledby={titleId}>
        <h2 id={titleId}>{CategoryTitle(category, texts)}</h2>
        {kind === null
            ? <div className="setting-rows">
                <RandomizerRows Category={category} Randomizer={randomizer} Texts={texts} />
                {category === "AdditionalSettings" && <AutoRestoreRow Randomizer={randomizer} Texts={texts} />}
            </div>
            : <MemberGroups key={category} Category={category} Kind={kind} Services={services}
                Views={properties.Views} Texts={texts} OnOpenSetup={properties.OnOpenSetup} />}
    </section>;
}