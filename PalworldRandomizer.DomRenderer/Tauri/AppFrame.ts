/** The kinds of the frames that the page sends the app's process, which its enum FrameKind names alike. */
export type PageFrameKind = "Report" | "Error" | "Maximized";

/** The kinds of the frames that the app's process sends the page, which its enum FrameKind names alike. */
const _appFrameKinds = ["Update", "Minimize", "Maximize", "Restore", "Close"] as const;

/** One line of the standard output of the app's process, as JSON. */
export interface IAppFrame {
    /** The kind of the frame. */
    readonly Kind: (typeof _appFrameKinds)[number];

    /** The text that the frame carries, empty for a kind that needs none. */
    readonly Text: string;
}

/** Whether the value is a frame of the app's process. */
function IsAppFrame(value: unknown): value is IAppFrame {
    return typeof value === "object" && value !== null && "Kind" in value && "Text" in value
        && typeof value.Text === "string" && _appFrameKinds.some(kind => kind === value.Kind);
}

/** The frame in the line. Throws when the line holds none. */
export function ReadFrame(line: string): IAppFrame {
    const value: unknown = JSON.parse(line);

    if (!IsAppFrame(value)) {
        throw new Error(`The app's process sent a line that holds no frame: ${line}`);
    }

    return value;
}

/** The line that holds the frame of the kind with the text for the app's process. */
export function FrameLine(kind: PageFrameKind, text: string): string {
    return `${JSON.stringify({ Kind: kind, Text: text })}\n`;
}