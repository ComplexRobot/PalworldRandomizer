import { type ReactNode, useId } from "react";
import { GameIcon } from "../Icons/GameIcon.tsx";
import { FilterHeading, ValueName } from "./FilterTexts.ts";
import type { IMemberFilter } from "./IMemberFilter.ts";
import type { IMemberTools } from "./IMemberTools.ts";
import { WithValue } from "./MemberQuery.ts";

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

/** The values of a filter, each with a checkbox, under the heading of the filter. A lone value says enough itself. */
function FilterValues(properties: IFilterValuesProperties): ReactNode {
    const { Filter: filter, Query: { Chosen: chosen }, Texts: texts } = properties;
    const heading = FilterHeading(filter, texts);
    const headingId = useId();
    const isAlone = filter.Values.length === 1;
    return <div className="filter-values" role="group" data-is-alone={isAlone} data-filter={filter.Name}
        aria-label={isAlone ? heading : undefined} aria-labelledby={isAlone ? undefined : headingId}>
        {!isAlone && <span className="filter-heading" id={headingId}>{heading}</span>}
        {filter.Values.map(value => <label className="filter-value" key={value.Value}>
            <input type="checkbox" checked={chosen.get(filter.Name)?.has(value.Value) === true} onChange={event => {
                properties.OnChange({ Chosen: WithValue(chosen, filter.Name, value.Value, event.target.checked) });
            }} />
            {value.Icon !== null && <GameIcon Icons={properties.Icons} Name={value.Icon}>{null}</GameIcon>}
            {ValueName(value, texts)}
        </label>)}
    </div>;
}

/** The choice of the filters: the values of each filter that the list offers. */
export function FilterPanel(properties: IFilterPanelProperties): ReactNode {
    const { Id: id, ...tools } = properties;
    return <div className="filter-panel" id={id}>
        {tools.Facts.Filters.map(filter => <FilterValues key={filter.Name} {...tools} Filter={filter} />)}
    </div>;
}