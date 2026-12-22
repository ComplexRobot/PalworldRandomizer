import { DrawnStrip, MakeMovable } from "./DrawnStrip.ts";
import type { IDrawing } from "./IDrawing.ts";
import { AccessibleRoleAttribute, BoxTag, ElementOf, MakeElement, TabStop } from "./NodeElements.ts";
import type { OperationAppliers } from "./OperationAppliers.ts";
import { TabSelector } from "./StripKeyboard.ts";

/** The role to assistive technology of the list that holds the entries of a tab strip, the list of the tabs. */
const _entryListRole = "tablist";

/** The attribute of a tab that says whether it is the selected tab. */
const _selectedAttribute = "aria-selected";

/** The tabIndex of a tab that is not selected, which the arrow keys reach from the selected one. */
const _noTabStop = -1;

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
        const entries = drawing.Mount.ownerDocument.createElement(BoxTag);
        entries.setAttribute(AccessibleRoleAttribute, _entryListRole);
        const leading = ElementOf(drawing, operation.Leading);
        const trailing = ElementOf(drawing, operation.Trailing);
        element.append(leading, entries, trailing);
        drawing.Nodes.Add(operation.Node, element, entries);
        drawing.Nodes.Keep(operation.Node, new DrawnStrip(operation.Node, drawing, leading, trailing));
    },

    /** Makes a box in the list of a tab strip for the entry, which shows the content and the strip moves. */
    MakeStripEntry: (operation, drawing) => {
        const element = MakeElement(drawing, "StripEntry", BoxTag);
        MakeMovable(element);
        element.append(ElementOf(drawing, operation.Content));
        drawing.Nodes.Add(operation.Node, element, element);
    },

    /** Puts the entries into the list of the tab strip in their order. */
    SetEntries: (operation, drawing) => {
        StripOf(drawing, operation.Node).SetEntries(operation.Entries);
    },

    /**
     * Marks the tab in the entry as selected, and lets the Tab key reach it, or as not selected. An entry without a tab
     * takes no mark.
     */
    SetSelected: (operation, drawing) => {
        const tab = ElementOf(drawing, operation.Node).querySelector<HTMLElement>(TabSelector);

        if (tab !== null) {
            tab.setAttribute(_selectedAttribute, String(operation.Selected));
            tab.tabIndex = operation.Selected ? TabStop : _noTabStop;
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