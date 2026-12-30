/** The name at the end of the path, whose folders any system wrote. */
export function NameAtEnd(path: string): string {
    return path.replace(/^.*[\\/]/, "");
}