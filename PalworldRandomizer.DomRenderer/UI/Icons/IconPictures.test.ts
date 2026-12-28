import Assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import { CollectErrors } from "../../RendererTests/CollectErrors.ts";
import { IconPictures } from "./IconPictures.ts";
import { TestIconFiles, TextAt } from "./TestIconFiles.ts";

/** The names of icons. */
const _pal = "PalIcon/Pal.png";
const _human = "NPC/Human.png";

/** The most icons that stay in memory while nothing shows them. */
const _mostUnused = 1200;

/** Follows the icon of the name without a look at its changes. */
function Show(pictures: IconPictures, name: string): () => void {
    return pictures.Follow(name, () => undefined);
}

/** The address of the picture of the icon, which the app has read. */
function AddressOf(pictures: IconPictures, name: string): string {
    const state = pictures.StateOf(name);
    Assert.ok(state.Kind === "Read", `${name} is ${state.Kind}`);
    return state.Address;
}

/** The text in the picture of the icon, which the app has read. */
function TextOf(pictures: IconPictures, name: string): Promise<string | null> {
    return TextAt(AddressOf(pictures, name));
}

await test("everything that shows an icon shares one read and one picture, and hears of each change", async () => {
    const files = new TestIconFiles({ [_pal]: "pal" });
    const pictures = new IconPictures(files, Assert.ifError);
    const changes: string[] = [];
    const ends = ["first", "second"].map(row => pictures.Follow(_pal, () => changes.push(row)));
    Assert.deepEqual(pictures.StateOf(_pal), { Kind: "Reading" });
    await NextTurn();
    Assert.deepEqual(changes, ["first", "second"]);
    Assert.equal(await TextOf(pictures, _pal), "pal");
    Assert.ok(pictures.StateOf(_pal) === pictures.StateOf(_pal));
    const address = AddressOf(pictures, _pal);
    ends.forEach(end => {
        end();
    });
    Show(pictures, _pal);
    Assert.equal(AddressOf(pictures, _pal), address);
    Assert.deepEqual(files.Asked, [_pal]);
});

await test("only the icons that showed last stay in memory beside those that show", async () => {
    const names = [...Array.from({ length: _mostUnused + 2 }).keys()].map(place => `PalIcon/${String(place)}.png`);
    const files = new TestIconFiles(Object.fromEntries([_pal, ...names].map(name => [name, name])));
    const pictures = new IconPictures(files, Assert.ifError);
    Show(pictures, _pal);
    const addresses: string[] = [];

    for (const name of names) {
        const end = Show(pictures, name);
        await NextTurn();
        addresses.push(AddressOf(pictures, name));
        end();
    }

    const kept = await Promise.all(addresses.map(TextAt));
    Assert.deepEqual(kept, [null, null, ...names.slice(2)]);
    Assert.equal(await TextOf(pictures, _pal), _pal);
    Show(pictures, names[0] ?? "");
    await NextTurn();
    Assert.equal(await TextOf(pictures, names[0] ?? ""), names[0]);
    Assert.equal(files.Asked.length, names.length + 2);
});

await test("an icon that left the memory during its read makes no picture", async context => {
    const create = context.mock.method(URL, "createObjectURL");
    const pictures = new IconPictures(new TestIconFiles({ [_pal]: "pal" }), Assert.ifError);
    Show(pictures, _pal)();
    pictures.Renew();
    await NextTurn();
    Assert.equal(create.mock.callCount(), 0);
});

await test("an icon that is missing or cannot be read has no picture, with a log entry in each loading", async () => {
    const files = new TestIconFiles({ [_pal]: new Error("refused"), [_human]: new Error("refused") });
    const errors = CollectErrors();
    const pictures = new IconPictures(files, errors.Log);
    const names = [_pal, _human, "none.png"];
    names.forEach(name => {
        Show(pictures, name);
    });
    await NextTurn();
    Assert.deepEqual(names.map(name => pictures.StateOf(name).Kind), ["Missing", "Missing", "Missing"]);
    Assert.deepEqual(errors.Texts, ["Error: refused"]);
    files.Icons.set(_pal, "pal");
    pictures.Renew();
    await NextTurn();
    Assert.equal(await TextOf(pictures, _pal), "pal");
    Assert.deepEqual(errors.Texts, ["Error: refused", "Error: refused"]);
});

await test("after another loading each icon has its new picture, also one that did not show", async () => {
    const files = new TestIconFiles({ [_pal]: "old pal", [_human]: "old human" });
    const pictures = new IconPictures(files, Assert.ifError);
    Show(pictures, _pal);
    const endHuman = Show(pictures, _human);
    await NextTurn();
    const old = [AddressOf(pictures, _pal), AddressOf(pictures, _human)];
    endHuman();
    files.Icons.set(_pal, "new pal").set(_human, "new human");
    pictures.Renew();
    Assert.equal(await TextOf(pictures, _pal), "old pal");
    Show(pictures, _human);
    await NextTurn();
    Assert.equal(await TextOf(pictures, _pal), "new pal");
    Assert.equal(await TextOf(pictures, _human), "new human");
    Assert.deepEqual(await Promise.all(old.map(TextAt)), [null, null]);
});

await test("the answer to a read from before another loading does not count", async () => {
    const answers = [Promise.withResolvers<Blob | null>(), Promise.withResolvers<Blob | null>()];
    const reads = answers.map(answer => answer.promise);
    const pictures = new IconPictures({ Read: () => reads.shift() ?? Promise.resolve(null) }, Assert.ifError);
    Show(pictures, _pal);
    pictures.Renew();
    answers[1]?.resolve(new Blob(["new"]));
    await NextTurn();
    answers[0]?.resolve(new Blob(["old"]));
    await NextTurn();
    Assert.equal(await TextOf(pictures, _pal), "new");
});

await test("an icon that the browser cannot draw is missing, unless it has another picture by now", async () => {
    const errors = CollectErrors();
    const pictures = new IconPictures(new TestIconFiles({ [_pal]: "damaged" }), errors.Log);
    Show(pictures, _pal);
    await NextTurn();
    const address = AddressOf(pictures, _pal);
    pictures.Refuse(_pal, "blob:other");
    Assert.equal(AddressOf(pictures, _pal), address);
    pictures.Refuse(_pal, address);
    Assert.deepEqual(pictures.StateOf(_pal), { Kind: "Missing" });
    Assert.equal(await TextAt(address), null);
    Assert.deepEqual(errors.Texts, [`Error: The browser cannot draw the icon ${_pal}.`]);
});