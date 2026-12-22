import type { NodeShape } from "../Wire/NodeLedger.ts";
import type { IDrawing } from "./IDrawing.ts";

/** The attribute that names the shape of the node of an element, such as Button. */
const _shapeAttribute = "data-shape";

/** The selector of the element whose keyboard focus the browser shows. */
const _focusVisibleSelector = ":focus-visible";

/** The attribute that gives the role of an element to assistive technology. */
export const AccessibleRoleAttribute = "role";

/** The role of a tab in the list of the tabs. */
export const TabRole = "tab";

/** The tabIndex of an element that the Tab key reaches. */
export const TabStop = 0;

/** The tabIndex of an element that the Tab key passes over and that a script can give the focus. */
export const NoTabStop = -1;

/** The tag of the elements of a window, a container, a tab strip, its list and entries, a pop-up list and a pop-up. */
export const BoxTag = "div";

/** Makes an element with the tag for a node of the shape. */
export function MakeElement(drawing: IDrawing, shape: NodeShape, tag: string): HTMLElement {
    const element = drawing.Mount.ownerDocument.createElement(tag);
    element.setAttribute(_shapeAttribute, shape);
    return element;
}

/** The element of the live node. */
export function ElementOf(drawing: IDrawing, node: number): HTMLElement {
    return drawing.Nodes.Get(node).Element;
}

/** The selector that finds the elements of the nodes of each of the shapes. */
export function ShapeSelector(shapes: readonly NodeShape[]): string {
    return shapes.map(shape => `[${_shapeAttribute}=${shape}]`).join(",");
}

/** The element with the keyboard focus in the holder, or undefined while the focus is elsewhere. */
function FocusedIn(holder: HTMLElement): HTMLElement | undefined {
    const { activeElement: focused, defaultView: view } = holder.ownerDocument;
    return view !== null && focused instanceof view.HTMLElement && holder.contains(focused) ? focused : undefined;
}

/**
 * Puts the elements into the holder in their order, in place of its children before. Takes out the children that are
 * not among the elements first, and then moves only the elements that are out of place. An element that had the
 * keyboard focus and lost it to such a move gets it back, and shows it only if it did before.
 */
export function PlaceInOrder(holder: HTMLElement, elements: readonly HTMLElement[]): void {
    const focused = FocusedIn(holder);
    const focusVisible = focused?.matches(_focusVisibleSelector) ?? false;
    const staying = new Set<Element>(elements);
    Array.from(holder.children).filter(child => !staying.has(child)).forEach(child => {
        child.remove();
    });
    elements.forEach((element, index) => {
        const current = holder.children.item(index);

        if (current !== element) {
            holder.insertBefore(element, current);
        }
    });

    if (focused?.isConnected === true && FocusedIn(holder) !== focused) {
        focused.focus({ focusVisible, preventScroll: true });
    }
}