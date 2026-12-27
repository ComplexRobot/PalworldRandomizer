/** Whether the value is the handle of a file, and not that of a folder or a file itself. */
export function IsFileHandle(value: unknown): value is FileSystemFileHandle {
    return value instanceof Object && "getFile" in value;
}