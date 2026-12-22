import type { NodeShape } from "../Wire/NodeLedger.ts";
import type { IDrawing } from "./IDrawing.ts";

/** The attribute that names the shape of the node of an element, such as Button. */
const _shapeAttribute = "data-shape";

/** The attribute that gives the role of an element to assistive technology. */
export const AccessibleRoleAttribute = "role";

/** The role of a tab in the list of the tabs. */
export const TabRole = "tab";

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

/**
 * Puts the elements into the holder in their order, in place of its children before. Moves only the elements that are
 * out of place and takes out the children that are not among the elements.
 */
export function PlaceInOrder(holder: HTMLElement, elements: readonly HTMLElement[]): void {
    elements.forEach((element, index) => {
        const current = holder.children.item(index);

        if (current !== element) {
            holder.insertBefore(element, current);
        }
    });
    Array.from(holder.children).slice(elements.length).forEach(child => {
        child.remove();
    });
}