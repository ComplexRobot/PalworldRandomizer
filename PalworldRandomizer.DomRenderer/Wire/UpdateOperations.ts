import { NodeLedger, NodeShapes, type NodeShape } from "./NodeLedger.ts";
import {
    Choice, Choices, Finite, Flag, ListOf, ObjectOf, OneOf, Size, Text, type FieldCheck, type KindChecks,
    type TaggedObject,
} from "./WireChecks.ts";
import {
    ContainerDirections, ElementRoles, PointerButtons, PopUpAlignments, ShellKeyModifiers, ShellKeys,
} from "./WireNames.ts";

/** The shapes of the nodes that a window, a container, a button, a row or an entry of a tab strip can show. */
const _shownShapes: readonly NodeShape[] = [
    "Container", "Text", "Symbol", "Picture", "Button", "PopUpList", "PopUp", "TextBox", "Strip",
];

/** The check of the role of an element, which gives the look of its node. */
const _role = Choice(ElementRoles);

/** The check of modifier keys, each at most once. */
const _modifiers = Choices(ShellKeyModifiers);

/** The checks of the fields of an input policy, which names the inputs that presentation acts on right now. */
const _inputPolicyChecks = {
    KeyPresses: ListOf(ObjectOf({ Key: Choice(ShellKeys), Modifiers: _modifiers })),
    PointerButtons: Choices(PointerButtons),
    TextDroppingModifiers: _modifiers,
    TextKeepingModifiers: _modifiers,
} as const;

/** The checks of the fields of each operation of an update by its tag, with each node checked against the ledger. */
function OperationChecks(ledger: NodeLedger) {
    const shown = ledger.Live(_shownShapes);
    const strip = ledger.Live(["Strip"]);
    const textBox = ledger.Live(["TextBox"]);
    const anyNode = ledger.Live(NodeShapes);
    return {
        MakeWindow: { Content: shown, Node: ledger.Made("Window") },
        MakeContainer: {
            Role: _role, Direction: Choice(ContainerDirections), Scrolls: Flag, Node: ledger.Made("Container"),
        },
        MakeText: { Role: _role, Node: ledger.Made("Text") },
        MakeSymbol: { Role: _role, Node: ledger.Made("Symbol") },
        MakePicture: { Role: _role, Node: ledger.Made("Picture") },
        MakeButton: { Role: _role, Content: shown, ActivatesOnPress: Flag, Node: ledger.Made("Button") },
        MakePopUpList: { Role: _role, Node: ledger.Made("PopUpList") },
        MakeListRow: { Content: shown, Node: ledger.Made("ListRow") },
        MakePopUp: {
            Button: ledger.Live(["Button"]), List: ledger.Live(["PopUpList"]), Alignment: Choice(PopUpAlignments),
            Node: ledger.Made("PopUp"),
        },
        MakeTextBox: { Role: _role, Node: ledger.Made("TextBox") },
        MakeStrip: { Leading: shown, Trailing: shown, Node: ledger.Made("Strip") },
        MakeStripEntry: { Content: shown, Node: ledger.Made("StripEntry") },
        SetTitle: { Node: ledger.Live(["Window"]), Title: Text },
        SetChildren: { Node: ledger.Live(["Container"]), Children: ListOf(ObjectOf({ Node: shown, Fills: Flag })) },
        SetRows: { Node: ledger.Live(["PopUpList"]), Rows: ListOf(ledger.Live(["ListRow"])) },
        SetEntries: { Node: strip, Entries: ListOf(ledger.Live(["StripEntry"])) },
        SetSelected: { Node: ledger.Live(["StripEntry"]), Selected: Flag },
        SetText: { Node: ledger.Live(["Text"]), Text },
        SetCharacter: { Node: ledger.Live(["Symbol"]), Character: Text },
        SetPicture: { Node: ledger.Live(["Picture"]), Name: Text },
        SetBoxText: { Node: textBox, Text },
        SetPlaceholder: { Node: textBox, Placeholder: Text },
        SetAccessibleName: { Node: anyNode, Name: Text },
        SetOpen: { Node: ledger.Live(["PopUp"]), Open: Flag },
        SetShown: { Node: anyNode, Shown: Flag },
        SetEnabled: { Node: anyNode, Enabled: Flag },
        SetPlaces: {
            Node: strip,
            Places: ListOf(ObjectOf({
                Node: ledger.Live(["StripEntry"]), Left: Finite, Top: Finite, Width: Size, Height: Size,
            })),
            Height: Size,
            TrailingLeft: Finite,
        },
        Focus: { Node: anyNode },
        CapturePointer: { Node: strip },
        Discard: { Nodes: ledger.Discarded() },
        SetInputPolicy: _inputPolicyChecks,
    } satisfies KindChecks;
}

/** One operation of an update, with its tag in the field Kind. */
export type Operation = TaggedObject<ReturnType<typeof OperationChecks>>;

/** The operation that sets the input policy, by which a renderer cancels the default actions of input events. */
export type InputPolicy = Extract<Operation, { readonly Kind: "SetInputPolicy" }>;

/** The tag of an operation. */
export type OperationKind = Operation["Kind"];

/** The tags of the operations, each once. */
export const OperationKinds = Object.keys(OperationChecks(NodeLedger.Empty())) as readonly OperationKind[];

/** The check of one operation of an update, with each node checked against the ledger and the ledger changed. */
export function OperationCheck(ledger: NodeLedger): FieldCheck<Operation> {
    return OneOf(OperationChecks(ledger));
}