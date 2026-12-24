import { readdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import { CrateAddress } from "./CrateAddress.ts";
import type { ILibrary } from "./ILibrary.ts";
import type { ILicenseFile } from "./ILicenseFile.ts";
import { ParseMarkup } from "./Markup.ts";
import { OutputOf } from "./ProgramOutput.ts";

/** The name of a compiled crate of the standard library, with the name of the crate. */
const _compiledCrate = /^lib(.+)-[0-9a-f]+\.rlib$/;

/** The heading of a crate in the copyright file of the standard library, with its name and version. */
const _heading = /([\w-]+?)-(\d+\.\S+)/;

/** The elements between the heading of a crate and the next heading. */
function ElementsBelow(heading: Element): readonly Element[] {
    const next = heading.nextElementSibling;
    return next === null || /^H\d$/.test(next.tagName) ? [] : [next, ...ElementsBelow(next)];
}

/** The license file that the element shows, or none. */
function ShownFile(element: Element): readonly ILicenseFile[] {
    const name = element.querySelector("summary")?.textContent;
    const text = element.querySelector("pre")?.textContent;
    return name === undefined || text === undefined ? [] : [{ Name: name.trim(), Text: text.trim() }];
}

/** The crate below the heading, or none when the standard library of the target holds no crate of the name. */
function CrateBelow(heading: Element, compiled: ReadonlySet<string>): readonly ILibrary[] {
    const [, name = "", version = ""] = _heading.exec(heading.textContent) ?? [];

    if (!compiled.has(name.replaceAll("-", "_"))) {
        return [];
    }

    const elements = ElementsBelow(heading);
    const fields = elements.map(element => element.textContent.trim());
    const [license = ""] = fields.filter(field => field.startsWith("License:"));
    const [authors = ""] = fields.filter(field => field.startsWith("Authors:"));
    return [{
        Title: `${name} ${version}`,
        License: license.replace("License:", "").trim(),
        Copyright: authors.replace("Authors:", "Copyright").trim(),
        Source: CrateAddress(name, version),
        Files: elements.flatMap(ShownFile),
    }];
}

/**
 * The standard library of Rust for the target and the crates in it. Rust comes with a file that holds the notices of
 * the crates that its standard library needs on any system or for its own tests.
 */
export async function ReadRustLibrary(target: string): Promise<readonly ILibrary[]> {
    const root = OutputOf("rustc", ".", ["--print", "sysroot"]).trim();
    const files = await readdir(join(root, "lib", "rustlib", target, "lib"));
    const compiled = new Set(files.map(file => _compiledCrate.exec(file)?.[1] ?? ""));
    const file = await readFile(join(root, "share", "doc", "rust", "COPYRIGHT-library.html"), "utf8");
    const crates = Array.from(ParseMarkup(file, "text/html").querySelectorAll("h3"))
        .flatMap(heading => CrateBelow(heading, compiled));

    if (crates.length === 0) {
        throw new Error("The copyright file of Rust names no crate of its standard library.");
    }

    return [{
        Title: `Rust standard library ${OutputOf("rustc", ".", ["--version"]).trim().split(" ")[1] ?? ""}`,
        License: "MIT AND Unicode-3.0",
        Copyright: "Copyright The Rust Project Developers (see https://thanks.rust-lang.org)",
        Source: "https://github.com/rust-lang/rust",
        Files: [],
    }, ...crates];
}