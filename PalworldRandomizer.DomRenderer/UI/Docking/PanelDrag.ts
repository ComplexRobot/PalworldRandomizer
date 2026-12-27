import type { PointerEvent } from "react";
import type { Area } from "../Shared/Area.ts";
import { ClickReach } from "../Shared/ClickReach.ts";
import type { IPoint } from "../Shared/IPoint.ts";
import { DragPressHandler } from "../Shared/PointerDrag.ts";
import { ScrollWindowTo } from "../Shared/ScrollWindowTo.ts";
import { WindowArea } from "../Shared/WindowArea.ts";
import type { Arrangement } from "./Arrangement.ts";
import { DockPlaceAt, IsNearPress } from "./DockPlaces.ts";
import type { IDockPlace } from "./IDockPlace.ts";

/** The least width and height of what a finger hits, in pixels, as the style sheet tells it. */
function LeastTargetSize(): number {
    return Number.parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--least-target-size"));
}

/** The part of the area of the element that the window shows. */
function ShownArea(element: Element): Area {
    const area = element.getBoundingClientRect();
    const frame = WindowArea();
    const [left, top] = [Math.max(area.left, frame.left), Math.max(area.top, frame.top)];
    return {
        left,
        top,
        right: Math.max(Math.min(area.right, frame.right), left),
        bottom: Math.max(Math.min(area.bottom, frame.bottom), top),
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
 * Takes each press and each move of a pointer on the header of the panel of the name in the arrangement, and lets a
 * press become a drag. Once it does, the window scrolls as far as it must to show the area of docked parts. OnAim gets
 * the place to which a release would move the panel at each move, or null for none, and null at the end. OnDrop gets
 * the place of the release. A release within the least size of a target from the press moves nothing, so that a click
 * that slips, or a user who brings the panel back, leaves it where it is.
 */
export function DragPanel(event: PointerEvent<HTMLElement>, name: string, arrangement: Arrangement,
    onAim: (place: IDockPlace | null) => void, onDrop: (place: IDockPlace) => void): void {
    const area = event.currentTarget.closest(".docked-parts");
    DragPressHandler(start => {
        const leastTarget = LeastTargetSize();
        let isMoved = false;
        let aimed: IDockPlace | null = null;
        return {
            Reach: ClickReach,

            /** Aims at the place at the point. */
            Move(point) {
                if (!isMoved) {
                    isMoved = true;
                    ScrollWindowTo(area);
                }

                aimed = area === null || IsNearPress(point, start, leastTarget)
                    ? null : FindPlace(point, area, arrangement, name, leastTarget);
                onAim(aimed);
            },

            /** Moves the panel after a release and leaves it after any other end. */
            End(ending) {
                onAim(null);

                if (ending === "Released" && aimed !== null) {
                    onDrop(aimed);
                }
            },
        };
    })(event);
}