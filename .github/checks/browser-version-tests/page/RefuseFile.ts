/**
 * Refuses the contents of two files whose handles claim to be readable, as Chromium does with the files in a folder of
 * the system: those of PageNames.RefusedFile in any case, as some versions do, and those of PageNames.LaterRefusedFile
 * once the page has a second handle of it, which comes from the database, as the others do.
 */
export function RefuseFile(): void {
    const first: { Handle: unknown } = { Handle: null };
    const { RefusedFile: refused, LaterRefusedFile: laterRefused } = window.PageNames;
    const { prototype } = FileSystemFileHandle;
    window.Wrap<"getFile", [], Promise<File>>(prototype, "getFile", async (read, given, handle) => {
        const name = handle instanceof FileSystemFileHandle ? handle.name : "";

        if (name === laterRefused) {
            first.Handle ??= handle;
        }

        if (name === refused || (name === laterRefused && first.Handle !== handle)) {
            throw new DOMException("The test refuses this file.", "SecurityError");
        }

        return read(...given);
    });
}