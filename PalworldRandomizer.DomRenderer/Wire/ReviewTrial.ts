/* eslint-disable */
import type { trialDeclared } from "./ReviewTrialTypes.js";
import { WireVersion as ProtocolVersion } from "./WireProtocol.ts";

/** A shape on the screen. */
interface trialShape {
    /** The width. */
    readonly Width:  number;
}

/** A size, with its brace on the next line. */
export interface ITrialSize
{
    /** The height. */
    readonly Height: number;
}

/** The kinds of a trial, one per line. */
export type TrialKind =
    | "First"
| "Second";

/** A text of two lines whose first line ends in spaces. */
const _multiline = `first   
second`;

/** A trial whose field names break the naming keys. */
export class ReviewTrial {
    /** The label. */
    private readonly label: string;

    /** Makes the trial with the label and its path. */
    public constructor(label: string, private readonly path: string) {
      this.label = label;
    }

    /** The label, the path and the version. */
    public Describe(shape: trialShape, size: ITrialSize, kind: TrialKind, declared: trialDeclared): string {
        // eslint-disable-next-line editorconfig/quotes
        const separator = ' ';
        const text = `plain`;
        return [this.label, this.path, String(ProtocolVersion), String(shape.Width), String(size.Height), kind, separator, text, _multiline, String(declared.width)].join(",");
    }
}

/** A number that the module exports under another name. */
const _hidden = 5;
export { _hidden as Hidden };
// A comment line that runs past the limit of one hundred and twenty characters, which the max-len rule of the lint must catch on this line.