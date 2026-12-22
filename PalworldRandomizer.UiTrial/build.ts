// Usage: node build.ts <output folder>
// Bundles each version of the trial page into the folder and writes sizes.json with the size of each part, whole,
// with gzip and with Brotli.
import { build, type Metafile } from "esbuild";
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { brotliCompressSync, gzipSync } from "node:zlib";

const output = process.argv[2] ?? "dist";
const preact = {
    "react": "preact/compat", "react-dom": "preact/compat", "react-dom/client": "preact/compat/client",
    "react/jsx-runtime": "preact/jsx-runtime",
};
const flex = "flexlayout-react/style/dark.css";
const dockview = "dockview/dist/styles/dockview.css";
const versions = [
    { name: "react-flex", entry: "React/flex.tsx", style: flex, alias: {} },
    { name: "react-dockview", entry: "React/dockview.tsx", style: dockview, alias: {} },
    { name: "preact-flex", entry: "React/flex.tsx", style: flex, alias: preact },
    { name: "preact-dockview", entry: "React/dockview.tsx", style: dockview, alias: preact },
    { name: "plain", entry: "Plain/plain.ts", style: dockview, alias: {} },
];

/** The part of the page that a file of the bundle belongs to. */
function PartOf(path: string): string {
    const found = /node_modules\/((?:@[^/]+\/)?[^/]+)\/(?!.*node_modules)/u.exec(path)?.[1];

    if (found === undefined) {
        return "own code";
    }

    return /^(?:react|react-dom|scheduler|preact)$/u.test(found) ? "framework"
        : /^(?:flexlayout-react|dockview.*)$/u.test(found) ? "docking"
        : /^(?:@codemirror|@lezer|style-mod|w3c-keyname|crelt|@marijn)/u.test(found) ? "editor"
        : /^@tanstack/u.test(found) ? "long lists" : "controls";
}

/** The bytes of each part in the bundle. */
function Parts(metafile: Metafile): Record<string, number> {
    const parts: Record<string, number> = {};

    for (const file of Object.values(metafile.outputs)) {
        for (const [path, input] of Object.entries(file.inputs)) {
            parts[PartOf(path)] = (parts[PartOf(path)] ?? 0) + input.bytesInOutput;
        }
    }

    return parts;
}

const sizes: Record<string, unknown> = {};
mkdirSync(output, { recursive: true });
copyFileSync("node_modules/@fontsource/inter/files/inter-latin-400-normal.woff2", join(output, "inter.woff2"));

for (const { name, entry, style, alias } of versions) {
    const result = await build({ entryPoints: [entry], outfile: join(output, `${name}.js`), bundle: true, format: "esm",
        target: "es2024", minify: true, jsx: "automatic", define: { "process.env.NODE_ENV": '"production"' }, alias,
        metafile: true, legalComments: "none", logLevel: "warning" });
    const styles = `${readFileSync(join("node_modules", style), "utf8")}\n${readFileSync("page.css", "utf8")}`;
    await build({ stdin: { contents: styles, loader: "css", resolveDir: "." }, outfile: join(output, `${name}.css`),
        minify: true, external: ["inter.woff2"], bundle: true, logLevel: "warning" });
    writeFileSync(join(output, `${name}.html`), readFileSync("index.html", "utf8").replaceAll("ENTRY", name));
    const script = readFileSync(join(output, `${name}.js`));
    const css = readFileSync(join(output, `${name}.css`));
    sizes[name] = { script: script.length, gzip: gzipSync(script).length, brotli: brotliCompressSync(script).length,
        css: css.length, cssBrotli: brotliCompressSync(css).length, parts: Parts(result.metafile) };
}

writeFileSync(join(output, "sizes.json"), JSON.stringify(sizes, null, 4));
console.log(JSON.stringify(sizes, null, 4));
