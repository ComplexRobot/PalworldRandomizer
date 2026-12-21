import type { NodeShape } from "../Wire/NodeLedger.ts";
import type { IDrawing } from "./IDrawing.ts";
import type { OperationAppliers } from "./OperationAppliers.ts";

/** The attribute that names the shape of the node of an element, such as Button. */
const _shapeAttribute = "data-shape";

/** The attribute that names the role of the node of an element, which gives the node its look. */
const _roleAttribute = "data-role";

/** The attribute that names the direction in which a container puts its children. */
const _directionAttribute = "data-direction";

/** The attribute of a container that scrolls along its direction. */
const _scrollsAttribute = "data-scrolls";

/** The attribute of a child that takes the free space of its container. */
const _fillsAttribute = "data-fills";

/** The attribute that marks the entry of the selected tab in a tab strip. */
const _currentAttribute = "aria-current";

/** The value of the attribute that marks the entry of the selected tab. */
const _currentValue = "true";

/** The attribute of a node that is hidden and stays drawn. */
const _hiddenAttribute = "hidden";

/** The attribute that keeps a native control from taking input. */
const _disabledAttribute = "disabled";

/** The attribute that keeps an element that is no native control, and the elements in it, from taking input. */
const _inertAttribute = "inert";

/** The attribute that gives the type of a button. */
const _typeAttribute = "type";

/** The type of a button that submits no form. */
const _plainButtonType = "button";

/** The tag of the element of a window, a container and a tab strip. */
const _boxTag = "div";

/** The tag of the element of a button. */
const _buttonTag = "button";

/** The tag of the list that holds the entries of a tab strip. */
const _entryListTag = "ul";

/** The tag of the element of an entry of a tab strip. */
const _entryTag = "li";

/** The tag of the element of a text in a role without a tag of its own. */
const _plainTextTag = "span";

/** The tag of the element of a text in each role that has a tag of its own. */
const _textTags: ReadonlyMap<string, string> = new Map([
    ["PageTitle", "h1"], ["Heading", "h2"], ["Paragraph", "p"], ["Description", "p"], ["Strong", "strong"],
]);

/** The tag of the element of a text box, an input element of the default type text. */
export const TextBoxTag = "input";

/** The tags of the native controls, which take the attribute disabled. */
const _nativeControlTags: readonly string[] = [_buttonTag, TextBoxTag];

/** The pointer button whose press clicks a button that is clicked on a press, the primary one. */
const _primaryButton = 0;

/** The count of clicks of a click event that the keyboard started, which follows no press of a pointer. */
const _keyboardClickDetail = 0;

/** Makes an element with the tag for a node of the shape. */
export function MakeElement(drawing: IDrawing, shape: NodeShape, tag: string): HTMLElement {
    const element = drawing.Mount.ownerDocument.createElement(tag);
    element.setAttribute(_shapeAttribute, shape);
    return element;
}

/** Makes the element with the tag of the node in the shape and the role, and adds the node. */
export function AddElement(drawing: IDrawing, node: number, shape: NodeShape, tag: string, role: string): HTMLElement {
    const element = MakeElement(drawing, shape, tag);
    element.setAttribute(_roleAttribute, role);
    drawing.Nodes.Add(node, element, element);
    return element;
}

/** The element of the live node. */
export function ElementOf(drawing: IDrawing, node: number): HTMLElement {
    return drawing.Nodes.Get(node).Element;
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

/**
 * Reports each click of the button node. A button that is clicked on a press reports each press of the primary
 * pointer button and each click that the keyboard starts, and every other button reports each click event.
 */
function ReportClicks(drawing: IDrawing, node: number, activatesOnPress: boolean): void {
    /** Reports a click of the button. */
    const report = (): void => {
        drawing.Report({ Kind: "Clicked", Node: node });
    };
    drawing.Nodes.Listen(node, "click", event => {
        if (!activatesOnPress || event.detail === _keyboardClickDetail) {
            report();
        }
    });

    if (activatesOnPress) {
        drawing.Nodes.Listen(node, "pointerdown", event => {
            if (event.button === _primaryButton) {
                report();
            }
        });
    }
}

/**
 * Makes a native button for the node in the shape, which submits no form and shows the content, adds the node and
 * reports its clicks as ReportClicks does.
 */
export function AddButton(drawing: IDrawing, node: number, shape: NodeShape, content: number,
    activatesOnPress: boolean): HTMLElement {
    const element = MakeElement(drawing, shape, _buttonTag);
    element.setAttribute(_typeAttribute, _plainButtonType);
    element.append(ElementOf(drawing, content));
    drawing.Nodes.Add(node, element, element);
    ReportClicks(drawing, node, activatesOnPress);
    return element;
}

/**
 * Reports each request for the context of the button node, which the secondary pointer button or the context menu key
 * makes, and keeps the browser from opening its own context menu.
 */
function ReportContextRequests(drawing: IDrawing, node: number): void {
    drawing.Nodes.Listen(node, "contextmenu", event => {
        event.preventDefault();
        drawing.Report({ Kind: "ContextRequested", Node: node });
    });
}

/** The attribute that keeps the element from taking input: disabled on a native control and inert on others. */
function DisablingAttribute(element: HTMLElement): string {
    return _nativeControlTags.includes(element.localName) ? _disabledAttribute : _inertAttribute;
}

/**
 * The appliers of the operations that the renderer core draws: the window, containers, texts, buttons and tab strips,
 * and the changes that every node takes.
 */
export const CoreAppliers = {
    /** Makes a box for the window, which shows the content, and puts it into the element that holds the windows. */
    MakeWindow: (operation, drawing) => {
        const element = MakeElement(drawing, "Window", _boxTag);
        element.append(ElementOf(drawing, operation.Content));
        drawing.Nodes.Add(operation.Node, element, element);
        drawing.Mount.append(element);
    },

    /** Makes a box for the container, which names its direction and whether it scrolls. */
    MakeContainer: (operation, drawing) => {
        const element = AddElement(drawing, operation.Node, "Container", _boxTag, operation.Role);
        element.setAttribute(_directionAttribute, operation.Direction);
        element.toggleAttribute(_scrollsAttribute, operation.Scrolls);
    },

    /** Makes the text, a heading, a paragraph or a span by its role. */
    MakeText: (operation, drawing) => {
        AddElement(drawing, operation.Node, "Text", _textTags.get(operation.Role) ?? _plainTextTag, operation.Role);
    },

    /**
     * Makes a native button that shows the content, whose text names it, and reports its clicks and the requests for
     * its context.
     */
    MakeButton: (operation, drawing) => {
        const element = AddButton(drawing, operation.Node, "Button", operation.Content, operation.ActivatesOnPress);
        element.setAttribute(_roleAttribute, operation.Role);
        ReportContextRequests(drawing, operation.Node);
    },

    /** Makes a box for the tab strip that shows the leading node, the list of the entries and the trailing node. */
    MakeStrip: (operation, drawing) => {
        const element = MakeElement(drawing, "Strip", _boxTag);
        const entries = drawing.Mount.ownerDocument.createElement(_entryListTag);
        element.append(ElementOf(drawing, operation.Leading), entries, ElementOf(drawing, operation.Trailing));
        drawing.Nodes.Add(operation.Node, element, entries);
    },

    /** Makes an item of the list of a tab strip for the entry, which shows the content. */
    MakeStripEntry: (operation, drawing) => {
        const element = MakeElement(drawing, "StripEntry", _entryTag);
        element.append(ElementOf(drawing, operation.Content));
        drawing.Nodes.Add(operation.Node, element, element);
    },

    /** Sets the title of the document. */
    SetTitle: (operation, drawing) => {
        drawing.Mount.ownerDocument.title = operation.Title;
    },

    /** Puts the children into the container in their order and marks those that fill. */
    SetChildren: (operation, drawing) => {
        const children = operation.Children.map(child => {
            const element = ElementOf(drawing, child.Node);
            element.toggleAttribute(_fillsAttribute, child.Fills);
            return element;
        });
        PlaceInOrder(drawing.Nodes.Get(operation.Node).Holder, children);
    },

    /** Puts the entries into the list of the tab strip in their order. */
    SetEntries: (operation, drawing) => {
        const entries = operation.Entries.map(entry => ElementOf(drawing, entry));
        PlaceInOrder(drawing.Nodes.Get(operation.Node).Holder, entries);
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

    /** Sets the text as the text content of the element, never as markup. */
    SetText: (operation, drawing) => {
        ElementOf(drawing, operation.Node).textContent = operation.Text;
    },

    /** Hides the element of the node, which stays drawn, or shows it again. */
    SetShown: (operation, drawing) => {
        ElementOf(drawing, operation.Node).toggleAttribute(_hiddenAttribute, !operation.Shown);
    },

    /** Lets the element of the node take input, or keeps it from taking input. */
    SetEnabled: (operation, drawing) => {
        const element = ElementOf(drawing, operation.Node);
        element.toggleAttribute(DisablingAttribute(element), !operation.Enabled);
    },

    /** Moves the keyboard focus to the element of the node. */
    Focus: (operation, drawing) => {
        ElementOf(drawing, operation.Node).focus();
    },

    /** Discards each of the nodes, whose elements leave the document with their listeners. */
    Discard: (operation, drawing) => {
        operation.Nodes.forEach(node => {
            drawing.Nodes.Discard(node);
        });
    },
} as const satisfies Partial<OperationAppliers>;