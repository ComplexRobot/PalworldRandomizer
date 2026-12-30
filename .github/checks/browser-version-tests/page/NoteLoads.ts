/** Tells the console whether the document is cross-origin isolated, also when the browser brings it back. */
export function NoteLoads(): void {
    console.debug("test-load", crossOriginIsolated);
}