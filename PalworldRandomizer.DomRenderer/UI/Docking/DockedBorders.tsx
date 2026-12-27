import type { ReactNode } from "react";
import { MeasuresOf } from "./AreaMeasures.ts";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { BordersOf } from "./Borders.ts";
import { DockedBorder } from "./DockedBorder.tsx";
import type { IAreaSize } from "./IAreaSize.ts";

/** What the borders of an arrangement show and do. */
interface IDockedBordersProperties {
    /** The arrangement that takes the changes. */
    readonly Arrangement: Arrangement;

    /** The arrangement with the sizes that the user sees, as FittedArrangement.ts gives it. */
    readonly Shown: Arrangement;

    /** The size of the element around the borders, as useAreaSize gives it. */
    readonly Size: IAreaSize;

    /** The name of the part of the arrangement as the user reads it. */
    readonly NameOf: (part: string) => string;

    /** Makes the change to the arrangement. */
    readonly OnChange: (change: ArrangementChange) => void;
}

/**
 * The borders between the open neighbors of an arrangement, over the element around them, which has a position and
 * which the parts of the arrangement fill. Each border covers the end of the parts before it, so BorderSpace.ts has to
 * let these end before it.
 */
export function DockedBorders(properties: IDockedBordersProperties): ReactNode {
    const { Shown: shown, NameOf: nameOf } = properties;
    return <div className="docked-borders">
        {BordersOf(shown).map(border => <DockedBorder key={[...border.Path, border.Before, border.After].join(" ")}
            Arrangement={properties.Arrangement} Shown={shown} Border={border}
            Name={border.PartsBefore.map(nameOf).join(", ")} Measures={MeasuresOf(properties.Size, border.Direction)}
            OnChange={properties.OnChange} />)}
    </div>;
}