import Assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import { CollectErrors } from "../../RendererTests/CollectErrors.ts";
import { IconPictures, MostUnused } from "./IconPictures.ts";
import { HumanIcon, PalIcon, TestIconFiles, TextAt } from "./TestIconFiles.ts";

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
    const files = new TestIconFiles({ [PalIcon]: "pal" });
    const pictures = new IconPictures(files, Assert.ifError);
    const changes: string[] = [];
    const ends = ["first", "second"].map(row => pictures.Follow(PalIcon, () => changes.push(row)));
    Assert.deepEqual(pictures.StateOf(PalIcon), { Kind: "Reading" });
    await NextTurn();
    Assert.deepEqual(changes, ["first", "second"]);
    Assert.equal(await TextOf(pictures, PalIcon), "pal");
    Assert.ok(pictures.StateOf(PalIcon) === pictures.StateOf(PalIcon));
    const address = AddressOf(pictures, PalIcon);
    ends.forEach(end => {
        end();
    });
    Show(pictures, PalIcon);
    Assert.equal(AddressOf(pictures, PalIcon), address);
    Assert.deepEqual(files.Asked, [PalIcon]);
});

await test("only the icons that showed last stay in memory beside those that show", async () => {
    const names = [...Array.from({ length: MostUnused + 2 }).keys()].map(place => `PalIcon/${String(place)}.png`);
    const files = new TestIconFiles(Object.fromEntries([PalIcon, ...names].map(name => [name, name])));
    const pictures = new IconPictures(files, Assert.ifError);
    Show(pictures, PalIcon);
    const addresses: string[] = [];

    for (const name of names) {
        const end = Show(pictures, name);
        await NextTurn();
        addresses.push(AddressOf(pictures, name));
        end();
    }

    const kept = await Promise.all(addresses.map(TextAt));
    Assert.deepEqual(kept, [null, null, ...names.slice(2)]);
    Assert.equal(await TextOf(pictures, PalIcon), PalIcon);
    Show(pictures, names[0] ?? "");
    await NextTurn();
    Assert.equal(await TextOf(pictures, names[0] ?? ""), names[0]);
    Assert.equal(files.Asked.length, names.length + 2);
});

await test("an icon that left the memory during its read makes no picture", async context => {
    const create = context.mock.method(URL, "createObjectURL");
    const pictures = new IconPictures(new TestIconFiles({ [PalIcon]: "pal" }), Assert.ifError);
    Show(pictures, PalIcon)();
    pictures.Renew();
    await NextTurn();
    Assert.equal(create.mock.callCount(), 0);
});

await test("an icon that is missing or cannot be read has no picture, with a log entry in each loading", async () => {
    const files = new TestIconFiles({ [PalIcon]: new Error("refused"), [HumanIcon]: new Error("refused") });
    const errors = CollectErrors();
    const pictures = new IconPictures(files, errors.Log);
    const names = [PalIcon, HumanIcon, "none.png"];
    names.forEach(name => {
        Show(pictures, name);
    });
    await NextTurn();
    Assert.deepEqual(names.map(name => pictures.StateOf(name).Kind), ["Missing", "Missing", "Missing"]);
    Assert.deepEqual(errors.Texts, ["Error: refused"]);
    files.Save(PalIcon, "pal");
    pictures.Renew();
    await NextTurn();
    Assert.equal(await TextOf(pictures, PalIcon), "pal");
    Assert.deepEqual(errors.Texts, ["Error: refused", "Error: refused"]);
});

await test("after another loading each icon has its new picture, also one that did not show", async () => {
    const files = new TestIconFiles({ [PalIcon]: "old pal", [HumanIcon]: "old human" });
    const pictures = new IconPictures(files, Assert.ifError);
    Show(pictures, PalIcon);
    const endHuman = Show(pictures, HumanIcon);
    await NextTurn();
    const old = [AddressOf(pictures, PalIcon), AddressOf(pictures, HumanIcon)];
    endHuman();
    files.Save(PalIcon, "new pal");
    files.Save(HumanIcon, "new human");
    pictures.Renew();
    Assert.equal(await TextOf(pictures, PalIcon), "old pal");
    Show(pictures, HumanIcon);
    await NextTurn();
    Assert.equal(await TextOf(pictures, PalIcon), "new pal");
    Assert.equal(await TextOf(pictures, HumanIcon), "new human");
    Assert.deepEqual(await Promise.all(old.map(TextAt)), [null, null]);
});

await test("the answer to a read from before another loading does not count", async () => {
    const answers = [Promise.withResolvers<Blob | null>(), Promise.withResolvers<Blob | null>()];
    const reads = answers.map(answer => answer.promise);
    const pictures = new IconPictures({ Read: () => reads.shift() ?? Promise.resolve(null) }, Assert.ifError);
    Show(pictures, PalIcon);
    pictures.Renew();
    answers[1]?.resolve(new Blob(["new"]));
    await NextTurn();
    answers[0]?.resolve(new Blob(["old"]));
    await NextTurn();
    Assert.equal(await TextOf(pictures, PalIcon), "new");
});

await test("an icon that the browser cannot draw is missing, unless it has another picture by now", async () => {
    const errors = CollectErrors();
    const pictures = new IconPictures(new TestIconFiles({ [PalIcon]: "damaged" }), errors.Log);
    Show(pictures, PalIcon);
    await NextTurn();
    const address = AddressOf(pictures, PalIcon);
    pictures.Refuse(PalIcon, "blob:other");
    Assert.equal(AddressOf(pictures, PalIcon), address);
    pictures.Refuse(PalIcon, address);
    Assert.deepEqual(pictures.StateOf(PalIcon), { Kind: "Missing" });
    Assert.equal(await TextAt(address), null);
    Assert.deepEqual(errors.Texts, [`Error: The browser cannot draw the icon ${PalIcon}.`]);
});