import Assert from "node:assert/strict";
import { test } from "node:test";
import { IconStore } from "../Browser/IconStore.ts";

/** A window whose browser answers each use of the database with the error. */
function RefusingPage(error: Error): Pick<Window, "indexedDB"> {
    return {
        /** Throws the error. */
        get indexedDB(): never {
            throw error;
        },
    };
}

/** The bytes of the icon that the store holds under the name, or null when it holds none. */
async function BytesOf(store: IconStore, name: string): Promise<readonly number[] | null> {
    const icon = await store.Read(name);
    return icon && [...new Uint8Array(await icon.arrayBuffer())];
}

await test("the icons stay until the page closes when the browser blocks the database", async () => {
    const store = new IconStore(RefusingPage(new DOMException("planted", "SecurityError")));
    Assert.equal(await store.Has("Pal.png"), false);
    Assert.equal(await BytesOf(store, "Pal.png"), null);
    await store.Write("Pal.png", new Uint8Array([1, 2]));
    await store.Write("Weapon.png", new Uint8Array([3]));
    await store.Write("Pal.png", new Uint8Array([4, 5]));
    Assert.equal(await store.Has("Pal.png"), true);
    Assert.deepEqual(await BytesOf(store, "Pal.png"), [4, 5]);
    Assert.deepEqual(await BytesOf(store, "Weapon.png"), [3]);
    Assert.equal(await store.Has("Human.png"), false);
});

await test("an error that does not come from the browser reaches the caller", async () => {
    const store = new IconStore(RefusingPage(new TypeError("planted")));
    await Assert.rejects(store.Write("Pal.png", new Uint8Array([1])), TypeError);
});