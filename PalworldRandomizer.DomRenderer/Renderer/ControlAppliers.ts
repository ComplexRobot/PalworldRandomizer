import { AddButton, AddElement, TextBoxTag } from "./CoreAppliers.ts";
import type { IDrawing } from "./IDrawing.ts";
import { AccessibleRoleAttribute, BoxTag, ElementOf, MakeElement, PlaceInOrder } from "./NodeElements.ts";
import type { OperationAppliers } from "./OperationAppliers.ts";

/** The tag of the element of a symbol, which shows one character of the symbol font. */
const _symbolTag = "span";

/** The tag of the element of a picture. */
const _pictureTag = "img";

/** The folder, relative to the page, in which the name of a picture names a file. */
const _pictureFolder = "renderer/Pictures/";

/** The attribute that gives the address of the file of a picture. */
const _sourceAttribute = "src";

/** The attribute that gives the text in place of a picture. */
const _alternativeTextAttribute = "alt";

/** The text in place of a picture that only decorates, which assistive technology skips. */
const _decorationText = "";

/** The attribute that gives the text that a text box shows while it is empty. */
const _placeholderAttribute = "placeholder";

/** The attribute that hides an element from assistive technology. */
const _decorationAttribute = "aria-hidden";

/** The value of the attribute that hides an element from assistive technology. */
const _decorationValue = "true";

/** The role of a pop-up list, a menu. */
const _listRole = "menu";

/** The role of a row of a pop-up list, an item of a menu. */
const _rowRole = "menuitem";

/** Whether a row of a pop-up list is clicked on the press of the pointer: it is not, it is clicked on the release. */
const _rowActivatesOnPress = false;

/** The attribute that makes an element a popover, which the browser shows above the page. */
const _popoverAttribute = "popover";

/**
 * The kind of popover that the browser closes on its own on a click outside it, on Escape and when another such
 * popover opens.
 */
const _closedByBrowserPopover = "auto";

/** The attribute of a pop-up that names the edge of its button that it lines up with. */
const _alignmentAttribute = "data-alignment";

/** The attribute of a pop-up that presentation opened and has not closed since. */
const _openAttribute = "data-open";

/** The state of a popover after a toggle event that closed it. */
const _closedState = "closed";

/** The element of a text box as the input element that it is. */
function TextBoxOf(element: HTMLElement): HTMLInputElement {
    const view = element.ownerDocument.defaultView;

    if (view === null || !(element instanceof view.HTMLInputElement)) {
        throw new Error(`The element ${element.localName} is no text box`);
    }

    return element;
}

/** Reports each edit of the text box node with the text that the edit left in it. */
function ReportEdits(drawing: IDrawing, node: number, box: HTMLInputElement): void {
    drawing.Nodes.Listen(node, "input", () => {
        drawing.Report({ Kind: "Edited", Node: node, Text: box.value });
    });
}

/**
 * Reports each closing of the pop-up node that the browser did on its own while presentation had the pop-up open. A
 * closing by SetOpen takes the mark of the opening by presentation off first, so presentation hears of it only once.
 */
function ReportClosingsByBrowser(drawing: IDrawing, node: number, popUp: HTMLElement): void {
    drawing.Nodes.Listen(node, "toggle", event => {
        if (event.newState === _closedState && popUp.hasAttribute(_openAttribute)) {
            drawing.Report({ Kind: "PopUpClosed", Node: node });
        }
    });
}

/**
 * The appliers of the operations of the controls: symbols, pictures, text boxes, pop-up lists with their rows and the
 * pop-ups that hold them.
 */
export const ControlAppliers = {
    /**
     * Makes a span for the symbol, which shows one character of the symbol font. The symbol only decorates, unless its
     * role gives it a role to assistive technology.
     */
    MakeSymbol: (operation, drawing) => {
        const element = AddElement(drawing, operation.Node, "Symbol", _symbolTag, operation.Role);

        if (!element.hasAttribute(AccessibleRoleAttribute)) {
            element.setAttribute(_decorationAttribute, _decorationValue);
        }
    },

    /** Makes an image for the picture, which only decorates and which the pointer does not drag. */
    MakePicture: (operation, drawing) => {
        const element = AddElement(drawing, operation.Node, "Picture", _pictureTag, operation.Role);
        element.setAttribute(_alternativeTextAttribute, _decorationText);
        element.draggable = false;
    },

    /** Makes an input element for the text box, which edits one line of text and reports each edit. */
    MakeTextBox: (operation, drawing) => {
        const box = TextBoxOf(AddElement(drawing, operation.Node, "TextBox", TextBoxTag, operation.Role));
        ReportEdits(drawing, operation.Node, box);
    },

    /** Makes a box with the role of a menu for the pop-up list, which shows its rows one under another. */
    MakePopUpList: (operation, drawing) => {
        const element = AddElement(drawing, operation.Node, "PopUpList", BoxTag, operation.Role);
        element.setAttribute(AccessibleRoleAttribute, _listRole);
    },

    /**
     * Makes a native button with the role of a menu item for the row, which shows the content and reports each click
     * as a button that is clicked on the release does.
     */
    MakeListRow: (operation, drawing) => {
        const element = AddButton(drawing, operation.Node, "ListRow", operation.Content, _rowActivatesOnPress);
        element.setAttribute(AccessibleRoleAttribute, _rowRole);
    },

    /**
     * Makes a popover box for the pop-up, which holds the list and names the edge of its button that it lines up with.
     * The browser closes it on its own on a click outside it, and the pop-up reports each such closing.
     */
    MakePopUp: (operation, drawing) => {
        const element = MakeElement(drawing, "PopUp", BoxTag);
        element.setAttribute(_popoverAttribute, _closedByBrowserPopover);
        element.setAttribute(_alignmentAttribute, operation.Alignment);
        element.append(ElementOf(drawing, operation.List));
        drawing.Nodes.Add(operation.Node, element, element);
        ReportClosingsByBrowser(drawing, operation.Node, element);
    },

    /** Puts the rows into the pop-up list in their order. */
    SetRows: (operation, drawing) => {
        const rows = operation.Rows.map(row => ElementOf(drawing, row));
        PlaceInOrder(drawing.Nodes.Get(operation.Node).Holder, rows);
    },

    /** Sets the character as the text content of the symbol. */
    SetCharacter: (operation, drawing) => {
        ElementOf(drawing, operation.Node).textContent = operation.Character;
    },

    /** Shows the file that the name names in the folder of the pictures. */
    SetPicture: (operation, drawing) => {
        ElementOf(drawing, operation.Node).setAttribute(_sourceAttribute, `${_pictureFolder}${operation.Name}`);
    },

    /**
     * Sets the text as the value of the text box when it differs from the value, so that the caret and the selection
     * stay where they are when it does not.
     */
    SetBoxText: (operation, drawing) => {
        const box = TextBoxOf(ElementOf(drawing, operation.Node));

        if (box.value !== operation.Text) {
            box.value = operation.Text;
        }
    },

    /** Sets the text that the text box shows while it is empty. */
    SetPlaceholder: (operation, drawing) => {
        ElementOf(drawing, operation.Node).setAttribute(_placeholderAttribute, operation.Placeholder);
    },

    /**
     * Marks the pop-up as opened by presentation and opens it, or takes the mark off and closes it. A pop-up outside
     * the page is never open, and the browser throws on a toggle of it, so closing one only takes the mark off.
     */
    SetOpen: (operation, drawing) => {
        const element = ElementOf(drawing, operation.Node);
        element.toggleAttribute(_openAttribute, operation.Open);

        if (operation.Open || element.isConnected) {
            element.togglePopover(operation.Open);
        }
    },
} as const satisfies Partial<OperationAppliers>;