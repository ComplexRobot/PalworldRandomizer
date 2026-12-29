import { type ReactNode, useId } from "react";
import { GameIcon } from "../Icons/GameIcon.tsx";
import { ChoiceMark } from "./ChoiceMark.tsx";
import { ChoiceName, FilterHeading, FullValueName, ValueName } from "./FilterTexts.ts";
import type { IMemberFilter } from "./IMemberFilter.ts";
import type { IMemberTools } from "./IMemberTools.ts";
import { ChoiceOf, NextChoice, WithChoice } from "./MemberQuery.ts";

/** What the choice of the filters shows. */
interface IFilterPanelProperties extends IMemberTools {
    /** The id by which the button that opens the choice names it. */
    readonly Id: string;
}

/** What the values of a filter show. */
interface IFilterValuesProperties extends IMemberTools {
    /** The filter. */
    readonly Filter: IMemberFilter;
}

/**
 * The values of a filter, each a button for its three states, under the heading of the filter. A lone value says enough
 * itself.
 */
function FilterValues(properties: IFilterValuesProperties): ReactNode {
    const { Filter: filter, Query: { Chosen: chosen }, Texts: texts } = properties;
    const heading = FilterHeading(filter, texts);
    const headingId = useId();
    const isAlone = filter.Values.length === 1;
    return <div className="filter-values" role="group" data-is-alone={isAlone} data-filter={filter.Name}
        aria-label={isAlone ? heading : undefined} aria-labelledby={isAlone ? undefined : headingId}>
        {!isAlone && <span className="filter-heading" id={headingId}>{heading}</span>}
        {filter.Values.map(value => {
            const choice = ChoiceOf(chosen, filter.Name, value.Value);
            const name = ChoiceName(FullValueName(filter.Name, value, texts), choice, texts);
            return <button type="button" className="flat-button framed-button filter-value" key={value.Value}
                aria-label={name} title={name} data-choice={choice ?? undefined} onClick={() => {
                    properties.OnChange({ Chosen: WithChoice(chosen, filter.Name, value.Value, NextChoice(choice)) });
                }}>
                <ChoiceMark Choice={choice} />
                {value.Icon !== null && <GameIcon Icons={properties.Icons} Name={value.Icon}>{null}</GameIcon>}
                {ValueName(value, texts)}
            </button>;
        })}
    </div>;
}

/** The choice of the filters: the values of each filter that the list offers. */
export function FilterPanel(properties: IFilterPanelProperties): ReactNode {
    const { Id: id, ...tools } = properties;
    return <div className="filter-panel" id={id}>
        {tools.Facts.Filters.map(filter => <FilterValues key={filter.Name} {...tools} Filter={filter} />)}
    </div>;
}