import type { PointerEvent } from "react";
import { ClickReach } from "../Shared/ClickReach.ts";
import type { IPoint } from "../Shared/IPoint.ts";
import { PointerDragHandlers } from "../Shared/PointerDrag.ts";
import type { Arrangement } from "./Arrangement.ts";
import { PlaceAt } from "./DropPlaces.ts";
import type { IDockPlace } from "./IDockPlace.ts";

/** The part of the area of the element that the window shows. */
function ShownArea(element: Element): DOMRect {
    const { left, top, right, bottom } = element.getBoundingClientRect();
    const [shownLeft, shownTop] = [Math.max(left, 0), Math.max(top, 0)];
    return new DOMRect(shownLeft, shownTop, Math.max(Math.min(right, window.innerWidth) - shownLeft, 0),
        Math.max(Math.min(bottom, window.innerHeight) - shownTop, 0));
}

/** The place for the moved part at the point over the area of docked parts, whose children name their parts. */
function FindPlace(point: IPoint, area: Element, arrangement: Arrangement, moved: string): IDockPlace | null {
    const parts = Array.from(area.querySelectorAll<HTMLElement>(":scope > [data-part]"),
        element => ({ Name: element.dataset.part ?? "", Area: ShownArea(element) }));
    return PlaceAt(point, ShownArea(area), parts, arrangement, moved);
}

/**
 * Lets the press on the header of the panel of the name in the arrangement become a drag. Once it does, the window
 * scrolls as far as it must to show the area of docked parts. OnAim gets the place to which a release would move the
 * panel at each move, or null for none, and null at the end. OnDrop gets the place of the release. It finds that place
 * anew, because the area may have gone since the last move.
 */
export function DragPanel(event: PointerEvent<HTMLElement>, name: string, arrangement: Arrangement,
    onAim: (place: IDockPlace | null) => void, onDrop: (place: IDockPlace) => void): void {
    const area = event.currentTarget.closest(".docked-parts");
    let last: IPoint | null = null;

    /** The place at the last point of the pointer. */
    function Aimed(): IDockPlace | null {
        return area === null || last === null ? null : FindPlace(last, area, arrangement, name);
    }

    PointerDragHandlers(() => ({
        Reach: ClickReach,

        /** Aims at the place at the point. */
        Move(point) {
            if (last === null) {
                area?.scrollIntoView({ block: "nearest" });
            }

            last = point;
            onAim(Aimed());
        },

        /** Moves the panel after a release and leaves it after any other end. */
        End(ending) {
            const place = ending === "Released" ? Aimed() : null;
            onAim(null);

            if (place !== null) {
                onDrop(place);
            }
        },
    })).onPointerDown?.(event);
}