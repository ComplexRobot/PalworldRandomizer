import {
    Choice, Choices, Finite, Flag, ListOf, ObjectOf, OneOf, PositiveInteger, Size, Text, type KindChecks,
    type TaggedObject,
} from "./WireChecks.ts";
import { PointerButtons, ShellKeyModifiers, ShellKeys } from "./WireNames.ts";
import { WireVersion } from "./WireProtocol.ts";

/** The check of a pointer button, as a press or a release names it. */
const _pointerButton = Choice(PointerButtons);

/** The checks of the fields of each report by its tag, the same checks that presentation applies. */
const _reportChecks = {
    Clicked: { Node: PositiveInteger },
    ContextRequested: { Node: PositiveInteger },
    Edited: { Node: PositiveInteger, Text },
    PopUpClosed: { Node: PositiveInteger },
    StripMeasured: {
        Node: PositiveInteger,
        Width: Size,
        Entries: ListOf(ObjectOf({ Node: PositiveInteger, Width: Size, Height: Size })),
        WindowButtonsLeft: Size,
        WindowButtonsRight: Size,
        LeadingWidth: Size,
        TrailingWidth: Size,
    },
    StripPressed: {
        Node: PositiveInteger, PointerButton: _pointerButton, Left: Finite, Top: Finite, ClickCount: PositiveInteger,
    },
    StripMoved: { Node: PositiveInteger, Left: Finite, Top: Finite, LeftButtonDown: Flag },
    StripReleased: { Node: PositiveInteger, PointerButton: _pointerButton, Left: Finite, Top: Finite },
    StripCaptureLost: { Node: PositiveInteger },
    KeyPressed: { Key: Choice(ShellKeys), Modifiers: Choices(ShellKeyModifiers), DefaultCanceled: Flag },
    TextInput: { DefaultCanceled: Flag },
    PointerButtonPressed: { PointerButton: _pointerButton, DefaultCanceled: Flag },
} as const satisfies KindChecks;

/** The check of a report, which gives the report with only the fields of its kind. */
const _reportCheck = OneOf(_reportChecks);

/** The place of a report that the writer checks, as the error of a failed check names it. */
const _reportPlace = "report";

/**
 * A report with its tag in the field Kind: the user's act on a drawn node, with the node in the field Node, or an input
 * of the user, with whether the renderer canceled the default action of its event in the field DefaultCanceled.
 */
export type Report = TaggedObject<typeof _reportChecks>;

/** The tags of the reports, each once. */
export const ReportKinds = Object.keys(_reportChecks) as readonly Report["Kind"][];

/** Writes the report messages that a renderer sends presentation, numbered from 1 up in the order of writing. */
export class ReportWriter {
    /** The sequence of the last report written, 0 before the first. */
    private _sequence = 0;

    /** The text of the message of the report, which must pass the checks that presentation applies to it. */
    public Write(report: Report): string {
        const checked = _reportCheck(report, _reportPlace);
        this._sequence++;
        return JSON.stringify({ Kind: "Report", Version: WireVersion, Sequence: this._sequence, Report: checked });
    }
}