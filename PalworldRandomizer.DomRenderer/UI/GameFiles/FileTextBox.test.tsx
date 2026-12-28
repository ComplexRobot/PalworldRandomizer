import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { Activity, type ReactNode } from "react";
import type { IGameFile } from "../Host/IGameFile.js";
import { TypeAtOnce } from "../Shared/TypeAtOnce.ts";
import { FileTextBox } from "./FileTextBox.tsx";

/** The page with the text box of the file, which adds each text that counts to the list. */
function DrawnBox(texts: string[], file: IGameFile | null, mode: "visible" | "hidden" = "visible"): ReactNode {
    return <Activity mode={mode}>
        <FileTextBox Id="box" DescriptionIds="description" File={file} IsInvalid={false} Hint="planted"
            OnType={text => texts.push(text)} />
    </Activity>;
}

/** The text of the box. */
function BoxText(): string {
    return screen.getByRole<HTMLTextAreaElement>("textbox").value;
}

afterEach(cleanup);

await test("a typed text counts when another tab hides the page, and a text that nobody typed does not", () => {
    const texts: string[] = [];
    const { rerender } = render(DrawnBox(texts, { Text: "/old.pak" }));
    rerender(DrawnBox(texts, { Text: "/old.pak" }, "hidden"));
    Assert.deepEqual(texts, []);
    rerender(DrawnBox(texts, null));
    TypeAtOnce(screen.getByRole("textbox"), "/typed.pak");
    Assert.deepEqual(texts, []);
    rerender(DrawnBox(texts, null, "hidden"));
    Assert.deepEqual(texts, ["/typed.pak"]);
});

await test("another file in the box takes the place of a text that does not count yet", () => {
    const texts: string[] = [];
    const { rerender } = render(DrawnBox(texts, null));
    TypeAtOnce(screen.getByRole("textbox"), "/typed.pak");
    Assert.equal(BoxText(), "/typed.pak");
    rerender(DrawnBox(texts, { Text: "/dropped.pak" }));
    Assert.equal(BoxText(), "/dropped.pak");
    rerender(DrawnBox(texts, { Text: "/dropped.pak" }, "hidden"));
    Assert.deepEqual(texts, []);
});

await test("a typed text that counted does not come back when another tab empties the box", () => {
    const texts: string[] = [];
    const { rerender } = render(DrawnBox(texts, null));
    TypeAtOnce(screen.getByRole("textbox"), "/typed.pak");
    fireEvent.blur(screen.getByRole("textbox"));
    Assert.deepEqual(texts, ["/typed.pak"]);
    rerender(DrawnBox(texts, { Text: "/typed.pak" }));
    Assert.equal(BoxText(), "/typed.pak");
    rerender(DrawnBox(texts, null));
    Assert.equal(BoxText(), "");
    rerender(DrawnBox(texts, null, "hidden"));
    Assert.deepEqual(texts, ["/typed.pak"]);
});

await test("a pasted path loses its line breaks, and the copy that gives the box its height has the text", () => {
    render(DrawnBox([], null));
    const copy = screen.getByRole("textbox").parentElement;
    Assert.ok(copy);
    Assert.equal(copy.dataset.text, "planted");
    TypeAtOnce(screen.getByRole("textbox"), "/games/\nPal-Windows.pak");
    Assert.equal(BoxText(), "/games/Pal-Windows.pak");
    Assert.equal(copy.dataset.text, "/games/Pal-Windows.pak");
});