import { type ReactNode, useId, useRef } from "react";
import { useStore } from "zustand";
import type { StoreApi } from "zustand/vanilla";
import { SearchBox } from "../Shared/SearchBox.tsx";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, TextWith } from "../Texts/Texts.ts";
import { ActiveFilters } from "./ActiveFilters.tsx";
import { ChangeQuery } from "./ChangeQuery.ts";
import { FilterFocusOptions } from "./FilterFocus.ts";
import { FilterPanel } from "./FilterPanel.tsx";
import type { IGroupsView } from "./IGroupsView.ts";
import type { ILoadedMembers } from "./ILoadedMembers.ts";
import type { IMemberTools } from "./IMemberTools.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import type { MemberKind } from "./MemberKind.ts";
import { MemberTextNames } from "./MemberTexts.ts";
import { OrderControl } from "./OrderControl.tsx";
import { ActiveFiltersOf } from "./ShownMembers.ts";
import { ShownSwitch } from "./ShownSwitch.tsx";

/** What the tools of a list show and act on. */
interface IMemberToolsProperties extends Omit<IMemberTools, "Facts" | "Query" | "OnChange"> {
    /** What the members of the list are. */
    readonly Kind: MemberKind;

    /** What the user looks for in the list. */
    readonly View: StoreApi<IGroupsView>;

    /** What the list shows of the loaded game. */
    readonly Loaded: ILoadedMembers;

    /** The internal names of the settings that have no effect now. */
    readonly Disabled: ReadonlySet<string>;

    /** The settings of the randomizer. */
    readonly Randomizer: IRandomizerCommands;
}

/**
 * The tools of a list: its search box, the control for its order and the button that opens the choice of the filters.
 * While the search or a filter leaves members out, the switch for all that show and the active filters follow.
 */
export function MemberTools(properties: IMemberToolsProperties): ReactNode {
    const { View: view, Loaded: loaded, Randomizer: randomizer, Texts: texts } = properties;
    const { Query: query, ShowsFilters: showsFilters } = useStore(view);
    const tools: IMemberTools = {
        Facts: loaded.Facts, Query: query, Words: properties.Words, Icons: properties.Icons, Texts: texts,

        /** Changes the query of the list. */
        OnChange(change) {
            ChangeQuery(view, randomizer, change);
        },
    };
    const { length: count } = ActiveFiltersOf(loaded.Facts, query.Chosen);
    const filterButton = useRef<HTMLButtonElement>(null);
    const panelId = useId();
    return <div className="member-tools">
        <div className="tool-row">
            <SearchBox Hint={TextOf(texts, MemberTextNames(properties.Kind).SearchHint)} Text={query.SearchText}
                ClearLabel={TextOf(texts, "ClearSearchName")} OnSearch={text => {
                    tools.OnChange({ SearchText: text });
                }} />
            <OrderControl {...tools} />
            <button type="button" className="flat-button framed-button filter-button" aria-expanded={showsFilters}
                aria-controls={showsFilters ? panelId : undefined} ref={filterButton} onClick={() => {
                    view.setState({ ShowsFilters: !showsFilters });
                }}>
                <SymbolText Name="Options" />
                {count === 0 ? TextOf(texts, "FiltersName") : TextWith(texts, "FiltersCountName", String(count))}
            </button>
        </div>
        {showsFilters && <FilterPanel {...tools} Id={panelId} />}
        {loaded.IsFiltering && <div className="tool-row">
            <ShownSwitch Shown={loaded.Names} Disabled={properties.Disabled} Randomizer={randomizer} Texts={texts} />
            <ActiveFilters {...tools} OnNoneLeft={() => {
                filterButton.current?.focus(FilterFocusOptions);
            }} />
        </div>}
    </div>;
}