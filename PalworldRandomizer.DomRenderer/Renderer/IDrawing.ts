import type { Report } from "../Wire/ReportWriter.ts";
import type { DrawnNodes } from "./DrawnNodes.ts";
import type { InputCapture } from "./InputCapture.ts";

/**
 * What the appliers of the operations draw with: the element that holds the windows, the drawn nodes, the capture of
 * the input and reports.
 */
export interface IDrawing {
    /** The element that holds the windows, in the document whose elements the nodes are. */
    readonly Mount: HTMLElement;

    /** The live drawn nodes. */
    readonly Nodes: DrawnNodes;

    /** The capture of the input of the document, which follows the input policy. */
    readonly Input: InputCapture;

    /** Sends presentation the report of the user's act on a drawn node. */
    Report(report: Report): void;
}