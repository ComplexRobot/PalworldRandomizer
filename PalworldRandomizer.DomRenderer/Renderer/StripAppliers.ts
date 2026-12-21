import { DrawnStrip, MakeMovable } from "./DrawnStrip.ts";
import type { IDrawing } from "./IDrawing.ts";
import { BoxTag, ElementOf, MakeElement } from "./NodeElements.ts";
import type { OperationAppliers } from "./OperationAppliers.ts";

/** The tag of the list that holds the entries of a tab strip. */
const _entryListTag = "ul";

/** The tag of the element of an entry of a tab strip. */
const _entryTag = "li";

/** The attribute that marks the entry of the selected tab in a tab strip. */
const _currentAttribute = "aria-current";

/** The value of the attribute that marks the entry of the selected tab. */
const _currentValue = "true";

/** The drawn tab strip of the strip node. */
function StripOf(drawing: IDrawing, node: number): DrawnStrip {
    const parts = drawing.Nodes.Kept(node);

    if (!(parts instanceof DrawnStrip)) {
        throw new Error(`Node ${String(node)} keeps no drawn tab strip`);
    }

    return parts;
}

/**
 * The appliers of the operations of tab strips: the strip and its entries, their order, the selected entry, the places
 * that presentation gives them and the capture of the pointer.
 */
export const StripAppliers = {
    /**
     * Makes a box for the tab strip that shows the leading node, the list of the entries and the trailing node, and
     * keeps the drawn strip that measures them and reports the pointer in the strip.
     */
    MakeStrip: (operation, drawing) => {
        const element = MakeElement(drawing, "Strip", BoxTag);
        const entries = drawing.Mount.ownerDocument.createElement(_entryListTag);
        const leading = ElementOf(drawing, operation.Leading);
        const trailing = ElementOf(drawing, operation.Trailing);
        element.append(leading, entries, trailing);
        drawing.Nodes.Add(operation.Node, element, entries);
        drawing.Nodes.Keep(operation.Node, new DrawnStrip(operation.Node, drawing, leading, trailing));
    },

    /** Makes an item of the list of a tab strip for the entry, which shows the content and the strip moves. */
    MakeStripEntry: (operation, drawing) => {
        const element = MakeElement(drawing, "StripEntry", _entryTag);
        MakeMovable(element);
        element.append(ElementOf(drawing, operation.Content));
        drawing.Nodes.Add(operation.Node, element, element);
    },

    /** Puts the entries into the list of the tab strip in their order. */
    SetEntries: (operation, drawing) => {
        StripOf(drawing, operation.Node).SetEntries(operation.Entries);
    },

    /** Marks the entry as the current item of its list, or takes the mark off. */
    SetSelected: (operation, drawing) => {
        const element = ElementOf(drawing, operation.Node);

        if (operation.Selected) {
            element.setAttribute(_currentAttribute, _currentValue);
        } else {
            element.removeAttribute(_currentAttribute);
        }
    },

    /** Puts the entries and the trailing node of the tab strip at their places and gives the strip its height. */
    SetPlaces: (operation, drawing) => {
        StripOf(drawing, operation.Node).Place(operation);
    },

    /** Captures the pointer that went down in the tab strip last, for the drag of a tab. */
    CapturePointer: (operation, drawing) => {
        StripOf(drawing, operation.Node).CapturePointer();
    },
} as const satisfies Partial<OperationAppliers>;