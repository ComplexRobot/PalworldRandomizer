import Assert from "node:assert/strict";
import { test } from "node:test";
import { IconStore } from "../Browser/IconStore.ts";
import { CollectErrors } from "./CollectErrors.ts";
import { TestDatabase } from "./TestDatabase.ts";

/** The names of icons. */
const _pal = "Pal.png";
const _weapon = "Weapon.png";
const _human = "Human.png";

/** Makes a store of icons in the database of a new browser, and the list of the errors that it logs. */
function NewStore() {
    const browser = new TestDatabase();
    const errors = CollectErrors();
    return { Browser: browser, Errors: errors, Store: new IconStore(browser.Page, errors.Log) };
}

/** The bytes of the icon, or null for none. */
async function BytesOf(icon: Blob | null): Promise<readonly number[] | null> {
    return icon === null ? null : [...new Uint8Array(await icon.arrayBuffer())];
}

/** The bytes of the icon that the database of the browser holds under the name, or null when it holds none. */
function BytesIn(browser: TestDatabase, name: string): Promise<readonly number[] | null> {
    const icon = browser.Entries.get(name);
    return BytesOf(icon instanceof Blob ? icon : null);
}

await test("the icons stay in memory when the browser blocks the database, with one log entry", async () => {
    const { Browser: browser, Errors: errors, Store: store } = NewStore();
    browser.OpeningError = new DOMException("planted", "SecurityError");
    Assert.equal(await store.Has(_pal), false);
    await store.Write(_pal, new Uint8Array([1, 2]));
    await store.Write(_weapon, new Uint8Array([3]));
    await store.Write(_pal, new Uint8Array([4, 5]));
    Assert.equal(await store.Has(_pal), true);
    Assert.equal(await store.Has(_weapon), true);
    Assert.equal(await store.Has(_human), false);
    Assert.deepEqual(errors.Texts, ["SecurityError: planted"]);
});

await test("each cause for which the database refuses icons has one log entry for each loading", async () => {
    const { Browser: browser, Errors: errors, Store: store } = NewStore();
    browser.Refusal = { Error: new DOMException("full", "QuotaExceededError") };
    await store.Write(_pal, new Uint8Array([1]));
    Assert.equal(await store.Has(_weapon), false);
    await store.Write(_weapon, new Uint8Array([2]));
    browser.Refusal = { Error: new DOMException("damaged", "UnknownError") };
    await store.Write(_human, new Uint8Array([3]));
    Assert.deepEqual(errors.Texts, ["QuotaExceededError: full", "UnknownError: damaged"]);
    Assert.equal(await store.Has(_weapon), true);
    store.NoteLoading();
    await store.Write(_pal, new Uint8Array([4]));
    await store.Write(_human, new Uint8Array([5]));
    Assert.deepEqual(errors.Texts.slice(2), ["UnknownError: damaged"]);
});

await test("the store keeps an icon in memory whose connection ends during the change", async () => {
    const { Browser: browser, Errors: errors, Store: store } = NewStore();
    browser.Refusal = { Error: null };
    await store.Write(_pal, new Uint8Array([1]));
    Assert.equal(await store.Has(_pal), true);
    Assert.equal(browser.Entries.size, 0);
    Assert.equal(errors.Texts.length, 1);
});

await test("the next visit finds the icons from before and after a lost connection", async () => {
    const { Browser: browser, Errors: errors, Store: store } = NewStore();
    await store.Write(_pal, new Uint8Array([1]));
    browser.EndConnection();
    Assert.equal(await store.Has(_pal), true);
    browser.EndConnection();
    await store.Write(_weapon, new Uint8Array([2]));
    const nextVisit = new IconStore(browser.Page, errors.Log);
    Assert.deepEqual([await nextVisit.Has(_pal), await nextVisit.Has(_weapon)], [true, true]);
    Assert.deepEqual([await BytesIn(browser, _pal), await BytesIn(browser, _weapon)], [[1], [2]]);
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
    await Assert.rejects(new IconStore(page, errors.Log).Write(_pal, new Uint8Array([1])), TypeError);
    Assert.deepEqual(errors.Texts, []);
});

await test("an icon that the database does not take leaves no older one for the next visit", async () => {
    const { Browser: browser, Errors: errors, Store: store } = NewStore();
    await store.Write(_pal, new Uint8Array([1]));
    await store.Write(_weapon, new Uint8Array([2]));
    browser.Refusal = { Error: new DOMException("full", "QuotaExceededError"), IsOnce: true };
    await store.Write(_pal, new Uint8Array([3]));
    Assert.equal(await store.Has(_pal), true);
    const nextVisit = new IconStore(browser.Page, errors.Log);
    Assert.equal(await nextVisit.Has(_pal), false);
    Assert.deepEqual(await BytesIn(browser, _weapon), [2]);
    Assert.deepEqual(errors.Texts, ["QuotaExceededError: full"]);
});

await test("the page gets the newest icon from the database or from memory, and none for another name", async () => {
    const { Browser: browser, Errors: errors, Store: store } = NewStore();
    await store.Write(_pal, new Uint8Array([1]));
    await store.Write(_pal, new Uint8Array([2]));
    const icon = await new IconStore(browser.Page, errors.Log).Read(_pal);
    Assert.equal(icon?.type, "image/png");
    Assert.deepEqual(await BytesOf(icon), [2]);
    browser.Refusal = { Error: new DOMException("full", "QuotaExceededError") };
    await store.Write(_pal, new Uint8Array([3]));
    Assert.deepEqual(await BytesOf(await store.Read(_pal)), [3]);
    Assert.equal(await store.Read(_human), null);
});

await test("a read of an icon fails with the error of the database, and the store logs nothing", async () => {
    const { Browser: browser, Errors: errors, Store: store } = NewStore();
    browser.OpeningError = new DOMException("planted", "SecurityError");
    await Assert.rejects(store.Read(_pal), { name: "SecurityError", message: "planted" });
    Assert.deepEqual(errors.Texts, []);
});