import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, fireEvent, render } from "@testing-library/react";
import type { ReactNode } from "react";
import { CollectErrors } from "../../RendererTests/CollectErrors.ts";
import { Settle } from "../GameFiles/TestSettle.ts";
import { GameIcon } from "./GameIcon.tsx";
import { IconPictures } from "./IconPictures.ts";
import type { IIconPictures } from "./IIconPictures.ts";
import { TestIconFiles, TextAt } from "./TestIconFiles.ts";

/** The names of icons. */
const _pal = "PalIcon/Pal.png";
const _human = "NPC/Human.png";

/** A list with an icon for each name, which shows a star in the place of one without a picture. */
function IconList(icons: IIconPictures, ...names: readonly string[]): ReactNode {
    return names.map((name, place) => <GameIcon key={place} Icons={icons} Name={name}>*</GameIcon>);
}

/** What shows in the element of an icon: the text in its picture, or its own text without one. */
async function ShownIn(icon: Element): Promise<string | null> {
    const picture = icon.querySelector("img");
    return picture === null ? icon.textContent : await TextAt(picture.src);
}

/** What shows for each icon. */
function Shown(): Promise<readonly (string | null)[]> {
    return Promise.all(Array.from(document.querySelectorAll(".game-icon"), ShownIn));
}

afterEach(cleanup);

await test("an icon shows its picture once the app has read it, and another content when it has none", async () => {
    const icons = new IconPictures(new TestIconFiles({ [_pal]: "pal" }), Assert.ifError);
    render(IconList(icons, _pal, _human));
    Assert.deepEqual(Array.from(document.querySelectorAll(".game-icon"), icon => icon.innerHTML), ["", ""]);
    await Settle();
    Assert.deepEqual(await Shown(), ["pal", "*"]);
});

await test("a row that comes back or takes another name shows a picture in memory at once", async () => {
    const files = new TestIconFiles({ [_pal]: "pal", [_human]: "human" });
    const icons = new IconPictures(files, Assert.ifError);
    const { rerender: draw } = render(IconList(icons, _pal, _human));
    await Settle();
    draw(IconList(icons, _human));
    Assert.deepEqual(await Shown(), ["human"]);
    draw(IconList(icons, _human, _pal));
    Assert.deepEqual(await Shown(), ["human", "pal"]);
    Assert.deepEqual(files.Asked, [_pal, _human]);
});

await test("each row shows another content once the browser cannot draw the picture of one", async () => {
    const errors = CollectErrors();
    const icons = new IconPictures(new TestIconFiles({ [_pal]: "damaged" }), errors.Log);
    render(IconList(icons, _pal, _pal));
    await Settle();
    const picture = document.querySelector("img");
    Assert.ok(picture);
    fireEvent.error(picture);
    Assert.deepEqual(await Shown(), ["*", "*"]);
    Assert.equal(errors.Texts.length, 1);
});