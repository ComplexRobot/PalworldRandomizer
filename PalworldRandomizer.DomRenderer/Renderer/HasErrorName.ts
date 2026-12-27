/** Whether the error comes from the browser and has the name. */
export function HasErrorName(error: unknown, name: string): boolean {
    return error instanceof DOMException && error.name === name;
}