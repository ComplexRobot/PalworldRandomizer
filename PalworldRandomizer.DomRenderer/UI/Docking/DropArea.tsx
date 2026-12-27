import type { ReactNode } from "react";
import type { IPlace } from "./IPlace.ts";
import { PlaceStyle } from "./PlaceStyle.ts";

/** What the highlighted area of a drag shows. */
interface IDropAreaProperties {
    /** The place that the dragged thing gets when the user lets go of it. */
    readonly Place: IPlace;
}

/** The highlighted area that shows, during a drag, where the dragged thing will stand and how large it will be. */
export function DropArea(properties: IDropAreaProperties): ReactNode {
    return <div className="drop-area" style={PlaceStyle(properties.Place, true)} />;
}