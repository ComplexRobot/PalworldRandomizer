import Assert from "node:assert/strict";
import { test } from "node:test";
import { IconStore } from "../Browser/IconStore.ts";
import { CollectErrors } from "./CollectErrors.ts";
import { TestDatabase } from "./TestDatabase.ts";

/** The bytes of the icon that the store holds under the name, or null when it holds none. */
async function BytesOf(store: IconStore, name: string): Promise<readonly number[] | null> {
    const icon = await store.Read(name);
    return icon && [...new Uint8Array(await icon.arrayBuffer())];
}

await test("the icons stay in memory when the browser blocks the database, with one log entry", async () => {
    const browser = new TestDatabase();
    browser.OpeningError = new DOMException("planted", "SecurityError");
    const errors = CollectErrors();
    const store = new IconStore(browser.Page, errors.Log);
    Assert.equal(await store.Has("Pal.png"), false);
    Assert.equal(await BytesOf(store, "Pal.png"), null);
    await store.Write("Pal.png", new Uint8Array([1, 2]));
    await store.Write("Weapon.png", new Uint8Array([3]));
    await store.Write("Pal.png", new Uint8Array([4, 5]));
    Assert.equal(await store.Has("Pal.png"), true);
    Assert.deepEqual(await BytesOf(store, "Pal.png"), [4, 5]);
    Assert.deepEqual(await BytesOf(store, "Weapon.png"), [3]);
    Assert.equal(await store.Has("Human.png"), false);
    Assert.deepEqual(errors.Texts, ["SecurityError: planted"]);
});

await test("each cause for which the database refuses icons has one log entry for each loading", async () => {
    const browser = new TestDatabase();
    const errors = CollectErrors();
    const store = new IconStore(browser.Page, errors.Log);
    browser.Refusal = { Error: new DOMException("full", "QuotaExceededError") };
    await store.Write("Pal.png", new Uint8Array([1]));
    Assert.equal(await store.Has("Weapon.png"), false);
    await store.Write("Weapon.png", new Uint8Array([2]));
    browser.Refusal = { Error: new DOMException("damaged", "UnknownError") };
    await store.Write("Human.png", new Uint8Array([3]));
    Assert.deepEqual(errors.Texts, ["QuotaExceededError: full", "UnknownError: damaged"]);
    Assert.deepEqual(await BytesOf(store, "Weapon.png"), [2]);
    store.NoteLoading();
    await store.Write("Pal.png", new Uint8Array([4]));
    await store.Write("Human.png", new Uint8Array([5]));
    Assert.deepEqual(errors.Texts.slice(2), ["UnknownError: damaged"]);
});

await test("the store keeps an icon in memory whose connection ends during the change", async () => {
    const browser = new TestDatabase();
    browser.Refusal = { Error: null };
    const errors = CollectErrors();
    const store = new IconStore(browser.Page, errors.Log);
    await store.Write("Pal.png", new Uint8Array([1]));
    Assert.deepEqual(await BytesOf(store, "Pal.png"), [1]);
    Assert.equal(errors.Texts.length, 1);
});

await test("the next visit finds the icons from before and after a lost connection", async () => {
    const browser = new TestDatabase();
    const errors = CollectErrors();
    const store = new IconStore(browser.Page, errors.Log);
    await store.Write("Pal.png", new Uint8Array([1]));
    browser.EndConnection();
    Assert.equal(await store.Has("Pal.png"), true);
    browser.EndConnection();
    await store.Write("Weapon.png", new Uint8Array([2]));
    const nextVisit = new IconStore(browser.Page, errors.Log);
    Assert.deepEqual(await BytesOf(nextVisit, "Pal.png"), [1]);
    Assert.deepEqual(await BytesOf(nextVisit, "Weapon.png"), [2]);
    Assert.deepEqual(errors.Texts, []);
});

await test("an error that does not come from the browser reaches the caller", async () => {
    const page: Pick<Window, "indexedDB"> = {
        /** Throws an error of the code. */
        get indexedDB(): never {
            throw new TypeError("planted");
        },
    };
    const errors = CollectErrors();
    await Assert.rejects(new IconStore(page, errors.Log).Write("Pal.png", new Uint8Array([1])), TypeError);
    Assert.deepEqual(errors.Texts, []);
});

await test("an icon that the database does not take leaves no older one for the next visit", async () => {
    const browser = new TestDatabase();
    const errors = CollectErrors();
    const store = new IconStore(browser.Page, errors.Log);
    await store.Write("Pal.png", new Uint8Array([1]));
    await store.Write("Weapon.png", new Uint8Array([2]));
    browser.Refusal = { Error: new DOMException("full", "QuotaExceededError"), IsOnce: true };
    await store.Write("Pal.png", new Uint8Array([3]));
    Assert.deepEqual(await BytesOf(store, "Pal.png"), [3]);
    const nextVisit = new IconStore(browser.Page, errors.Log);
    Assert.equal(await nextVisit.Has("Pal.png"), false);
    Assert.deepEqual(await BytesOf(nextVisit, "Weapon.png"), [2]);
    Assert.deepEqual(errors.Texts, ["QuotaExceededError: full"]);
});