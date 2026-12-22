/** A message that a check gave a file, as its rule or issue type and line, with the text that explains it. */
export type CheckMessage = readonly [described: string, detail: string];