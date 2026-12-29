import type { ReactNode } from "react";
import { GameIcon } from "../Icons/GameIcon.tsx";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, TextWith } from "../Texts/Texts.ts";
import { ActiveFilterName } from "./FilterTexts.ts";
import type { IMemberTools } from "./IMemberTools.ts";
import { WithValue } from "./MemberQuery.ts";
import { ActiveFiltersOf } from "./ShownMembers.ts";

/** What the active filters show and do. */
interface IActiveFiltersProperties extends IMemberTools {
    /** Gives the focus to a control that stays, because the button of a removed filter goes. */
    readonly OnRemoved: () => void;
}

/** The active filters, each a button that removes it, and a button that removes all of them. */
export function ActiveFilters(properties: IActiveFiltersProperties): ReactNode {
    const { Query: { Chosen: chosen }, Texts: texts, OnChange: onChange, OnRemoved: onRemoved } = properties;
    const active = ActiveFiltersOf(properties.Facts, chosen);

    if (active.length === 0) {
        return null;
    }

    return <>
        {active.map(({ Filter: filter, Value: value }) => {
            const name = ActiveFilterName({ Filter: filter, Value: value }, texts);
            return <button type="button" className="flat-button framed-button active-filter"
                key={`${filter} ${value.Value}`} aria-label={TextWith(texts, "RemoveFilterName", name)} onClick={() => {
                    onRemoved();
                    onChange({ Chosen: WithValue(chosen, filter, value.Value, false) });
                }}>
                {value.Icon !== null && <GameIcon Icons={properties.Icons} Name={value.Icon}>{null}</GameIcon>}
                {name}
                <SymbolText Name="Dismiss" IsSmall />
            </button>;
        })}
        <button type="button" className="flat-button remove-filters" onClick={() => {
            onRemoved();
            onChange({ Chosen: new Map() });
        }}>
            {TextOf(texts, "RemoveFiltersName")}
        </button>
    </>;
}