/** The name of one of several controls for a screen reader: the name of their row and the caption of the control. */
export function CaptionedName(row: string, caption: string): string {
    return `${row}: ${caption}`;
}