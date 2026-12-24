/** The address of the page of the crate at crates.io, which links to its source code. */
export function CrateAddress(name: string, version: string): string {
    return `https://crates.io/crates/${name}/${version}`;
}