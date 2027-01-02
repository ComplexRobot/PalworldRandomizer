/**
 * Tells the console whether the document is cross-origin isolated. Chrome hands a test the lines of a document again
 * when it brings the document back, so the test gets this one then too, although this does not run again.
 */
export function NoteLoads(): void {
    console.debug(window.PageNames.LoadMark, crossOriginIsolated);
}