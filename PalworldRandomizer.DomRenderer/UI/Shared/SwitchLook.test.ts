import Assert from "node:assert/strict";
import { test } from "node:test";
import { SheetParts } from "./TestSheets.ts";

await test("a mixed switch differs by its shape, and a contrast theme draws it in colors of the system", async () => {
    const [usual, contrast] = await SheetParts(new URL("Switch.css", import.meta.url));
    Assert.match(usual, /\.switch:indeterminate \{\s+justify-content: center;/);
    Assert.match(usual, /\.switch:indeterminate::before \{\s+width: 0\.875rem;\s+height: 0\.1875rem;/);
    Assert.match(contrast, /\.switch:indeterminate:enabled \{/);
});