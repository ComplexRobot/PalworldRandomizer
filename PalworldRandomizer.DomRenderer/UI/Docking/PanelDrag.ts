import type { PointerEvent } from "react";
import type { Area } from "../Shared/Area.ts";
import { ClickReach } from "../Shared/ClickReach.ts";
import { Distance, type IPoint } from "../Shared/IPoint.ts";
import { DragPressHandler } from "../Shared/PointerDrag.ts";
import type { Arrangement } from "./Arrangement.ts";
import { DockPlaceAt } from "./DockPlaces.ts";
import type { IDockPlace } from "./IDockPlace.ts";

/** The least width and height of what a finger hits, in pixels, as the style sheet tells it. */
function LeastTargetSize(): number {
    return Number.parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--least-target-size"));
}

/** The part of the area of the element that the window shows. */
function ShownArea(element: Element): Area {
    const { left, top, right, bottom } = element.getBoundingClientRect();
    const [shownLeft, shownTop] = [Math.max(left, 0), Math.max(top, 0)];
    return {
        left: shownLeft,
        top: shownTop,
        right: Math.max(Math.min(right, window.innerWidth), shownLeft),
        bottom: Math.max(Math.min(bottom, window.innerHeight), shownTop),
    };
}

/** The place for the moved part at the point over the area of docked parts, whose children name their parts. */
function FindPlace(point: IPoint, area: Element, arrangement: Arrangement, moved: string,
    leastTarget: number): IDockPlace | null {
    const parts = Array.from(area.querySelectorAll<HTMLElement>(":scope > [data-part]"),
        element => ({ Name: element.dataset.part ?? "", Area: ShownArea(element) }));
    return DockPlaceAt(point, ShownArea(area), parts, arrangement, moved, leastTarget);
}

/**
 * Lets the press on the header of the panel of the name in the arrangement become a drag. Once it does, the window
 * scrolls as far as it must to show the area of docked parts. OnAim gets the place to which a release would move the
 * panel at each move, or null for none, and null at the end. OnDrop gets the place of the release. It finds that place
 * anew, because the area may have gone since the last move. A release within the least size of a target from the press
 * moves nothing, so that a click that slips, or a user who brings the panel back, leaves it where it is.
 */
export function DragPanel(event: PointerEvent<HTMLElement>, name: string, arrangement: Arrangement,
    onAim: (place: IDockPlace | null) => void, onDrop: (place: IDockPlace) => void): void {
    const area = event.currentTarget.closest(".docked-parts");
    DragPressHandler(start => {
        const leastTarget = LeastTargetSize();
        let last: IPoint | null = null;

        /** The place at the last point of the pointer. */
        function Aimed(): IDockPlace | null {
            return area === null || last === null || Distance(last, start) <= leastTarget
                ? null : FindPlace(last, area, arrangement, name, leastTarget);
        }

        return {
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
        };
    })(event);
}