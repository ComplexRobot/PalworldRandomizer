import Assert from "node:assert/strict";
import { test } from "node:test";
import { KeptHandles } from "../Browser/KeptHandles.ts";
import { TestDatabase } from "./TestDatabase.ts";

/** Checks that the error of a browser that does not open the database reaches each caller. */
async function CheckFailures(throwsAtOnce: boolean): Promise<void> {
    const browser = new TestDatabase();
    browser.ThrowsAtOnce = throwsAtOnce;
    browser.OpeningError = new DOMException("planted", "SecurityError");
    const kept = new KeptHandles(browser.Page);
    const expected: Partial<DOMException> = { name: "SecurityError", message: "planted" };
    await Assert.rejects(kept.Save("Archive", null), expected);
    await Assert.rejects(kept.Read("Archive"), expected);
}

await test("the error of a browser that refuses the database at once, as in Firefox, reaches the caller", async () => {
    await CheckFailures(true);
});

await test("the error of a database that fails to open later, as in Chrome, reaches the caller", async () => {
    await CheckFailures(false);
});

await test("a database without a handle gives none", async () => {
    const kept = new KeptHandles(new TestDatabase().Page);
    await kept.Save("Archive", null);
    Assert.equal(await kept.Read("Archive"), null);
});