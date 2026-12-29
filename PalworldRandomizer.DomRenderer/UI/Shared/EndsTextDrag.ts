import { ClickReach } from "./ClickReach.ts";
import { Distance, type IPoint, PointOf } from "./IPoint.ts";

/**
 * Whether the click ends a drag that selected text, which began with a press at the point. A button has no text to
 * select, so no click on one does.
 */
export function EndsTextDrag(press: IPoint, click: MouseEvent): boolean {
    return click.target instanceof Element && click.target.closest("button") === null
        && Distance(press, PointOf(click)) > ClickReach && document.getSelection()?.isCollapsed === false;
}