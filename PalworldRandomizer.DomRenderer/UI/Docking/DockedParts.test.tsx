import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { type ReactNode, useState } from "react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { DockedParts } from "./DockedParts.tsx";
import type { IDockedPart } from "./IDockedPart.ts";
import { AddAreaSizes } from "./TestAreaSize.ts";
import { NewNestedArrangement } from "./TestArrangements.ts";

/** The parts, whose panels go by their names, each with a text box. */
function NewParts(): readonly IDockedPart[] {
    return ["Above", "Main", "Right"].map(name => ({
        Name: name,
        Title: name === "Main" ? null : name,
        Content: <input type="text" aria-label={`Text of ${name}`} />,
    }));
}

/** What the drawn area calls at each change. */
interface IHeldPartsProperties {
    /** Notes a change of the arrangement. */
    readonly OnChange: () => void;
}

/** What the main part shows in every test. */
const _mainSubject: Readonly<Record<string, never>> = {};

/** The parts with their arrangement, which it holds as a tab does. */
function HeldParts({ OnChange: onChange }: IHeldPartsProperties): ReactNode {
    const [arrangement, setArrangement] = useState(NewNestedArrangement);
    return <DockedParts Arrangement={arrangement} Parts={NewParts()} MainSubject={_mainSubject} Texts={EnglishTexts}
        OnChange={change => {
            onChange();
            setArrangement(change);
        }} />;
}

/** Draws the area in the size in rem, and returns what gives it another one and what notes its changes. */
function DrawParts(width: number, height: number) {
    const reportSize = AddAreaSizes();
    const onChange = mock.fn();

    /** Gives the drawn area the size in rem. */
    function SetSize(newWidth: number, newHeight: number): void {
        act(() => {
            reportSize(newWidth, newHeight);
        });
    }

    render(<HeldParts OnChange={onChange} />);
    SetSize(width, height);
    return { SetSize, OnChange: onChange };
}

/** The names of the open panels, and those of the strips. */
function Shown(): readonly (readonly string[])[] {
    const strips = screen.queryAllByRole("button", { expanded: false }).map(strip => strip.textContent);
    return [screen.queryAllByRole("region").map(panel => panel.querySelector("h2")?.textContent ?? ""), strips];
}

/** The button that hides the panel. */
function HideButton(panel: string): HTMLElement {
    return screen.getByRole("button", { name: `Hide ${panel}` });
}

/** The strip of the hidden panel. */
function StripOf(panel: string): HTMLElement {
    return screen.getByRole("button", { name: panel });
}

/** The text box of the part, or null while the part does not show. */
function BoxOf(part: string): HTMLInputElement | null {
    return screen.queryByRole<HTMLInputElement>("textbox", { name: `Text of ${part}` });
}

afterEach(cleanup);

await test("a button hides a panel to a strip, which opens it again, and the focus follows", async () => {
    DrawParts(100, 50);
    Assert.deepEqual(Shown(), [["Above", "Right"], []]);
    await userEvent.click(HideButton("Right"));
    Assert.deepEqual(Shown(), [["Above"], ["Right"]]);
    Assert.ok(document.activeElement === StripOf("Right"));
    Assert.equal(StripOf("Right").dataset.strip, "Upright");
    await userEvent.click(StripOf("Right"));
    Assert.deepEqual(Shown(), [["Above", "Right"], []]);
    Assert.ok(document.activeElement === HideButton("Right"));
});

await test("the focus follows also in a browser that gives a clicked button none", () => {
    DrawParts(100, 50);
    fireEvent.click(HideButton("Above"));
    Assert.ok(document.activeElement === StripOf("Above"));
    fireEvent.click(StripOf("Above"));
    Assert.ok(document.activeElement === HideButton("Above"));
});

await test("the keyboard hides a panel and opens it, and the text box in it gets the focus back", async () => {
    DrawParts(100, 50);
    const box = BoxOf("Right");
    Assert.ok(box);
    await userEvent.type(box, "typed");
    await userEvent.tab({ shift: true });
    Assert.ok(document.activeElement === HideButton("Right"));
    await userEvent.keyboard("{Enter}");
    Assert.ok(document.activeElement === StripOf("Right"));
    Assert.equal(BoxOf("Right"), null);
    await userEvent.keyboard(" ");
    Assert.ok(document.activeElement === box);
    Assert.equal(box.value, "typed");
});

await test("the button of an opened panel gets the focus when the last control in it does not take it", async () => {
    DrawParts(100, 50);
    const box = BoxOf("Right");
    Assert.ok(box);
    box.focus();
    await userEvent.click(HideButton("Right"));
    box.disabled = true;
    await userEvent.click(StripOf("Right"));
    Assert.ok(document.activeElement === HideButton("Right"));
});

await test("on a touch screen the button of an opened panel gets the focus and no text box", async context => {
    const touchScreen: Partial<MediaQueryList> = { matches: true };
    context.mock.method(window, "matchMedia", () => touchScreen);
    DrawParts(100, 50);
    BoxOf("Right")?.focus();
    await userEvent.click(HideButton("Right"));
    await userEvent.click(StripOf("Right"));
    Assert.ok(document.activeElement === HideButton("Right"));
});

await test("a small area shows its panels as strips and changes no arrangement", async () => {
    const { OnChange: onChange } = DrawParts(30, 50);
    Assert.deepEqual(Shown(), [[], ["Above", "Right"]]);
    Assert.ok(BoxOf("Main"));
    await userEvent.click(StripOf("Right"));
    Assert.deepEqual(Shown(), [["Right"], ["Above"]]);
    Assert.equal(BoxOf("Main"), null);
    await userEvent.click(StripOf("Above"));
    Assert.deepEqual(Shown(), [["Above"], ["Right"]]);
    await userEvent.click(HideButton("Above"));
    Assert.deepEqual(Shown(), [[], ["Above", "Right"]]);
    Assert.ok(document.activeElement === StripOf("Above"));
    Assert.ok(BoxOf("Main"));
    Assert.equal(onChange.mock.callCount(), 0);
});

await test("the borders of a wide area move by the keys, as far as each part keeps its least size", async () => {
    const { OnChange: onChange } = DrawParts(100, 50);
    const [border, lowBorder] = screen.getAllByRole("separator");
    Assert.ok(border && lowBorder);
    Assert.deepEqual([border, lowBorder].map(each => each.getAttribute("aria-label")),
        [["Above", EnglishTexts.MainPartName].join(", "), "Above"]);
    border.focus();
    await userEvent.keyboard("{End}");
    Assert.equal(border.getAttribute("aria-valuenow"), "80");
    lowBorder.focus();
    await userEvent.keyboard("{Home}");
    Assert.equal(lowBorder.getAttribute("aria-valuenow"), "20");
    Assert.equal(onChange.mock.callCount(), 2);
    Assert.deepEqual(Shown(), [["Above", "Right"], []]);
});

await test("an area that shrinks gives each part its least size, and has no border once it is small", async () => {
    const { SetSize: setSize } = DrawParts(100, 50);
    setSize(40, 50);
    Assert.deepEqual(Shown(), [["Above", "Right"], []]);
    const [border] = screen.getAllByRole("separator");
    Assert.ok(border);
    Assert.equal(border.getAttribute("aria-valuenow"), "50");
    border.focus();
    await userEvent.keyboard("{ArrowRight}{Home}");
    Assert.equal(border.getAttribute("aria-valuenow"), "50");
    setSize(30, 50);
    Assert.equal(screen.queryByRole("separator"), null);
    await userEvent.click(StripOf("Right"));
    Assert.equal(screen.queryByRole("separator"), null);
    setSize(0, 0);
    Assert.deepEqual(Shown(), [["Right"], ["Above"]]);
    setSize(100, 50);
    Assert.equal(screen.getAllByRole("separator")[0]?.getAttribute("aria-valuenow"), "75");
});

await test("a larger area shows the arrangement again, and a small one then starts with the main part", async () => {
    const { SetSize: setSize } = DrawParts(100, 50);
    await userEvent.click(HideButton("Above"));
    setSize(30, 50);
    await userEvent.click(StripOf("Above"));
    Assert.deepEqual(Shown(), [["Above"], ["Right"]]);
    setSize(100, 50);
    Assert.deepEqual(Shown(), [["Right"], ["Above"]]);
    Assert.ok(BoxOf("Main"));
    setSize(30, 50);
    Assert.deepEqual(Shown(), [[], ["Above", "Right"]]);
});

await test("each part keeps its element, its typed text and its marked text in every change", async () => {
    const { SetSize: setSize } = DrawParts(100, 50);
    const box = BoxOf("Above");
    Assert.ok(box);
    await userEvent.type(box, "typed");
    box.setSelectionRange(1, 3);
    const order = Array.from(document.querySelectorAll("input"));
    fireEvent.click(HideButton("Above"));
    setSize(30, 50);
    fireEvent.click(StripOf("Above"));
    setSize(100, 50);
    fireEvent.click(StripOf("Above"));
    Assert.ok(BoxOf("Above") === box);
    Assert.deepEqual([box.value, box.selectionStart, box.selectionEnd], ["typed", 1, 3]);
    Assert.ok(Array.from(document.querySelectorAll("input")).every((element, place) => element === order[place]));
});