import type { NodeShape } from "../Wire/NodeLedger.ts";
import type { IDrawing } from "./IDrawing.ts";
import {
    AccessibleRoleAttribute, BoxTag, ElementOf, MakeElement, NoTabStop, PlaceInOrder, TabRole, TabStop,
} from "./NodeElements.ts";
import type { OperationAppliers } from "./OperationAppliers.ts";
import { IsByPointer } from "./PointerClicks.ts";

/** The attribute that names the role of the node of an element, which gives the node its look. */
const _roleAttribute = "data-role";

/** The attribute that names the direction in which a container puts its children. */
const _directionAttribute = "data-direction";

/** The attribute of a container that scrolls along its direction. */
const _scrollsAttribute = "data-scrolls";

/** The attribute of a child that takes the free space of its container. */
const _fillsAttribute = "data-fills";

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

/** The tag of the element of a button. */
const _buttonTag = "button";

/** The tag of the element of a text in a role without a tag of its own. */
const _plainTextTag = "span";

/** The tag of the element of a text in each role that has a tag of its own. */
const _textTags: ReadonlyMap<string, string> = new Map([
    ["PageTitle", "h1"], ["Heading", "h2"], ["Paragraph", "p"], ["Description", "p"], ["Strong", "strong"],
]);

/**
 * The role to assistive technology of the element of a node in each role that has one. The user acts on such a node, so
 * its element is a native button, which takes the keyboard focus and is clicked on Enter and Space.
 */
const _accessibleRoles: ReadonlyMap<string, string> = new Map([["Tab", TabRole], ["StripButton", "button"]]);

/** The attribute that gives the name by which assistive technology calls an element, in place of the texts in it. */
const _accessibleNameAttribute = "aria-label";

/** The tag of the element of a text box, an input element of the default type text. */
export const TextBoxTag = "input";

/** The tags of the native controls, which take the attribute disabled. */
const _nativeControlTags: readonly string[] = [_buttonTag, TextBoxTag];

/** The role of the buttons of the window itself, which take no keyboard focus. */
const _windowButtonRole = "WindowButton";

/** The pointer button whose press clicks a button that is clicked on a press, the primary one. */
const _primaryButton = 0;

/**
 * Makes a native button, which submits no form, for a node of the shape. The Tab key reaches it in WebKit too, which
 * passes over a button without a tabIndex of its own.
 */
function MakeNativeButton(drawing: IDrawing, shape: NodeShape): HTMLElement {
    const element = MakeElement(drawing, shape, _buttonTag);
    element.setAttribute(_typeAttribute, _plainButtonType);
    element.tabIndex = TabStop;
    return element;
}

/**
 * Makes the element of the node in the shape and the role, and adds the node. The element has the tag, or is a native
 * button with the role to assistive technology that the role has.
 */
export function AddElement(drawing: IDrawing, node: number, shape: NodeShape, tag: string, role: string): HTMLElement {
    const accessibleRole = _accessibleRoles.get(role);
    const element = accessibleRole === undefined
        ? MakeElement(drawing, shape, tag)
        : MakeNativeButton(drawing, shape);
    element.setAttribute(_roleAttribute, role);

    if (accessibleRole !== undefined) {
        element.setAttribute(AccessibleRoleAttribute, accessibleRole);
    }

    drawing.Nodes.Add(node, element, element);
    return element;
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
        if (!activatesOnPress || !IsByPointer(event)) {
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
    const element = MakeNativeButton(drawing, shape);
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

/** Takes the button node out of the order of the Tab key and leaves the focus where it is on a press on the button. */
function KeepFocusAway(drawing: IDrawing, node: number): void {
    ElementOf(drawing, node).tabIndex = NoTabStop;
    drawing.Nodes.Listen(node, "mousedown", event => {
        event.preventDefault();
    });
}

/**
 * The appliers of the operations that the renderer core draws: the window, containers, texts and buttons, and the
 * changes that every node takes, and of the operation that sets the input policy.
 */
export const CoreAppliers = {
    /** Makes a box for the window, which shows the content, and puts it into the element that holds the windows. */
    MakeWindow: (operation, drawing) => {
        const element = MakeElement(drawing, "Window", BoxTag);
        element.append(ElementOf(drawing, operation.Content));
        drawing.Nodes.Add(operation.Node, element, element);
        drawing.Mount.append(element);
    },

    /** Makes a box for the container, which names its direction and whether it scrolls. */
    MakeContainer: (operation, drawing) => {
        const element = AddElement(drawing, operation.Node, "Container", BoxTag, operation.Role);
        element.setAttribute(_directionAttribute, operation.Direction);
        element.toggleAttribute(_scrollsAttribute, operation.Scrolls);
    },

    /** Makes the text, a heading, a paragraph or a span by its role. */
    MakeText: (operation, drawing) => {
        AddElement(drawing, operation.Node, "Text", _textTags.get(operation.Role) ?? _plainTextTag, operation.Role);
    },

    /**
     * Makes a native button that shows the content, whose text names it until SetAccessibleName does, and reports its
     * clicks and the requests for its context. A button of the window itself takes no keyboard focus.
     */
    MakeButton: (operation, drawing) => {
        const element = AddButton(drawing, operation.Node, "Button", operation.Content, operation.ActivatesOnPress);
        element.setAttribute(_roleAttribute, operation.Role);
        ReportContextRequests(drawing, operation.Node);

        if (operation.Role === _windowButtonRole) {
            KeepFocusAway(drawing, operation.Node);
        }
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

    /** Sets the text as the text content of the element, never as markup. */
    SetText: (operation, drawing) => {
        ElementOf(drawing, operation.Node).textContent = operation.Text;
    },

    /** Names the node for assistive technology, on the list of the tabs for a tab strip. */
    SetAccessibleName: (operation, drawing) => {
        drawing.Nodes.Get(operation.Node).Holder.setAttribute(_accessibleNameAttribute, operation.Name);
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

    /** Has the capture of the input follow the input policy. */
    SetInputPolicy: (operation, drawing) => {
        drawing.Input.Follow(operation);
    },
} as const satisfies Partial<OperationAppliers>;