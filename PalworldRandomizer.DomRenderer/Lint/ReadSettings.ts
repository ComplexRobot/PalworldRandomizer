/** Reads the values that `.editorconfig` gives the file at the path, by key, as the editorconfig package reads them. */
export type ReadSettings = (path: string) => Readonly<Record<string, unknown>>;