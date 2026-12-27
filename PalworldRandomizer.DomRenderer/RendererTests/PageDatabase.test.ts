import Assert from "node:assert/strict";
import { test } from "node:test";
import { PageDatabase } from "../Browser/PageDatabase.ts";
import { TestDatabase } from "./TestDatabase.ts";

/** The name of the one entry of each test. */
const _name = "entry";

/** The database of the page in the browser under test. */
function DatabaseIn(browser: TestDatabase): PageDatabase {
    return new PageDatabase(browser.Page, "Tests", 1, "Entries");
}

/** Saves the text as the entry. */
async function Save(database: PageDatabase, text: string): Promise<void> {
    await database.Ask("readwrite", store => store.put(text, _name));
}

/** The entry, or undefined when the database holds none. */
function Read(database: PageDatabase): Promise<unknown> {
    return database.Ask<unknown>("readonly", store => store.get(_name));
}

/** Checks that a request fails while the browser does not open the database, and that the next one opens it. */
async function CheckOpenedAgain(throwsAtOnce: boolean): Promise<void> {
    const browser = new TestDatabase();
    const database = DatabaseIn(browser);
    browser.ThrowsAtOnce = throwsAtOnce;
    browser.OpeningError = new DOMException("planted", "UnknownError");
    await Assert.rejects(Save(database, "lost"), { name: "UnknownError", message: "planted" });
    browser.OpeningError = null;
    await Save(database, "saved");
    Assert.equal(await Read(database), "saved");
    Assert.equal(browser.Openings, 2);
}

await test("all requests share one connection, also those before it is open", async () => {
    const browser = new TestDatabase();
    const database = DatabaseIn(browser);
    await Promise.all([Save(database, "first"), Save(database, "second")]);
    Assert.equal(await Read(database), "second");
    Assert.equal(browser.Openings, 1);
});

await test("the requests after a lost connection open the database again, all of them together once", async () => {
    const browser = new TestDatabase();
    const database = DatabaseIn(browser);
    await Save(database, "saved");
    browser.EndConnection();
    Assert.deepEqual(await Promise.all([Read(database), Read(database)]), ["saved", "saved"]);
    Assert.equal(browser.Openings, 2);
});

await test("the request after a failed opening opens the database again", async () => {
    await CheckOpenedAgain(false);
});

await test("the request after an opening that failed at once, as in Firefox, opens the database again", async () => {
    await CheckOpenedAgain(true);
});

await test("the error of a change reaches the caller, and the connection stays", async () => {
    const browser = new TestDatabase();
    const database = DatabaseIn(browser);
    browser.Refusal = { Error: new DOMException("planted", "QuotaExceededError") };
    await Assert.rejects(Save(database, "lost"), { name: "QuotaExceededError", message: "planted" });
    Assert.equal(await Read(database), undefined);
    Assert.equal(browser.Openings, 1);
});

await test("a change that ends with its connection fails with an error of the browser", async () => {
    const browser = new TestDatabase();
    browser.Refusal = { Error: null };
    await Assert.rejects(Save(DatabaseIn(browser), "lost"), DOMException);
});