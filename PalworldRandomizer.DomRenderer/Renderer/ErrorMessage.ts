/** What a toast tells of an error: its message, without its kind and its stack. */
export function ErrorMessage(error: unknown): string {
    return error instanceof Error ? error.message : String(error);
}