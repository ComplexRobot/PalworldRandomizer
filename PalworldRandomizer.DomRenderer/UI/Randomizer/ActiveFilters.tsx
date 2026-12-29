import type { ReactNode } from "react";
import { GameIcon } from "../Icons/GameIcon.tsx";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, TextWith } from "../Texts/Texts.ts";
import { ChoiceMark } from "./ChoiceMark.tsx";
import { ActiveFilterClass, FilterBeside, FilterFocusOptions } from "./FilterFocus.ts";
import { ChoiceName, FullValueName } from "./FilterTexts.ts";
import type { IMemberTools } from "./IMemberTools.ts";
import { WithChoice } from "./MemberQuery.ts";
import { ActiveFiltersOf } from "./ShownMembers.ts";

/** What the active filters show and do. */
interface IActiveFiltersProperties extends IMemberTools {
    /** Gives the focus to a control that stays, because no active filter is left to take it. */
    readonly OnNoneLeft: () => void;
}

/**
 * The active filters, each a button with its choice that removes it, and a button that removes all of them. A removed
 * filter hands the focus to one beside it.
 */
export function ActiveFilters(properties: IActiveFiltersProperties): ReactNode {
    const { Query: { Chosen: chosen }, Texts: texts, OnChange: onChange, OnNoneLeft: onNoneLeft } = properties;
    const active = ActiveFiltersOf(properties.Facts, chosen);

    if (active.length === 0) {
        return null;
    }

    return <>
        {active.map(({ Filter: filter, Value: value, Choice: choice }) => {
            const name = FullValueName(filter, value, texts);
            return <button type="button" className={`flat-button framed-button ${ActiveFilterClass}`}
                data-choice={choice} key={`${filter} ${value.Value}`} onClick={event => {
                    const beside = FilterBeside(event.currentTarget);

                    if (beside === null) {
                        onNoneLeft();
                    } else {
                        beside.focus(FilterFocusOptions);
                    }

                    onChange({ Chosen: WithChoice(chosen, filter, value.Value, null) });
                }} aria-label={TextWith(texts, "RemoveFilterName", ChoiceName(name, choice, texts))}>
                <ChoiceMark Choice={choice} />
                {value.Icon !== null && <GameIcon Icons={properties.Icons} Name={value.Icon}>{null}</GameIcon>}
                {name}
                <SymbolText Name="Dismiss" IsSmall />
            </button>;
        })}
        <button type="button" className="flat-button remove-filters" onClick={() => {
            onNoneLeft();
            onChange({ Chosen: new Map() });
        }}>
            {TextOf(texts, "RemoveFiltersName")}
        </button>
    </>;
}