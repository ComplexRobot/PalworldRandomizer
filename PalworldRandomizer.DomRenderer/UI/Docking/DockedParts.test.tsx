import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { type ReactNode, useState } from "react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { HasFocus } from "../Shared/TestFocus.ts";
import { RunOnTouchScreen } from "../Shared/TestSystem.ts";
import { DockedParts } from "./DockedParts.tsx";
import type { IDockedPart } from "./IDockedPart.ts";
import { AddAreaSizes } from "./TestAreaSize.ts";
import { NewNestedArrangement } from "./TestArrangements.ts";

/** The width and the height in rem of an area with room for all parts. */
const _wide: readonly [number, number] = [100, 50];

/** Those of an area that is too narrow for all parts. */
const _small: readonly [number, number] = [30, 50];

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
    const setSize = AddAreaSizes();
    const onChange = mock.fn();
    render(<HeldParts OnChange={onChange} />);
    setSize(width, height);
    return { SetSize: setSize, OnChange: onChange };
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
    DrawParts(..._wide);
    Assert.deepEqual(Shown(), [["Above", "Right"], []]);
    await userEvent.click(HideButton("Right"));
    Assert.deepEqual(Shown(), [["Above"], ["Right"]]);
    Assert.ok(HasFocus(StripOf("Right")));
    Assert.equal(StripOf("Right").dataset.strip, "Upright");
    await userEvent.click(StripOf("Right"));
    Assert.deepEqual(Shown(), [["Above", "Right"], []]);
    Assert.ok(HasFocus(HideButton("Right")));
});

await test("the focus follows also in a browser that gives a clicked button none", () => {
    DrawParts(..._wide);
    fireEvent.click(HideButton("Above"));
    Assert.ok(HasFocus(StripOf("Above")));
    fireEvent.click(StripOf("Above"));
    Assert.ok(HasFocus(HideButton("Above")));
});

await test("the keyboard hides a panel and opens it, and the text box in it gets the focus back", async () => {
    DrawParts(..._wide);
    const box = BoxOf("Right");
    Assert.ok(box);
    await userEvent.type(box, "typed");
    await userEvent.tab({ shift: true });
    Assert.ok(HasFocus(HideButton("Right")));
    await userEvent.keyboard("{Enter}");
    Assert.ok(HasFocus(StripOf("Right")));
    Assert.equal(BoxOf("Right"), null);
    await userEvent.keyboard(" ");
    Assert.ok(HasFocus(box));
    Assert.equal(box.value, "typed");
});

await test("the button of an opened panel gets the focus when the last control in it does not take it", async () => {
    DrawParts(..._wide);
    const box = BoxOf("Right");
    Assert.ok(box);
    box.focus();
    await userEvent.click(HideButton("Right"));
    box.disabled = true;
    await userEvent.click(StripOf("Right"));
    Assert.ok(HasFocus(HideButton("Right")));
});

await test("on a touch screen the button of an opened panel gets the focus and no text box", async context => {
    RunOnTouchScreen(context);
    DrawParts(..._wide);
    BoxOf("Right")?.focus();
    await userEvent.click(HideButton("Right"));
    await userEvent.click(StripOf("Right"));
    Assert.ok(HasFocus(HideButton("Right")));
});

await test("a small area shows its panels as strips and changes no arrangement", async () => {
    const { OnChange: onChange } = DrawParts(..._small);
    Assert.deepEqual(Shown(), [[], ["Above", "Right"]]);
    Assert.ok(BoxOf("Main"));
    await userEvent.click(StripOf("Right"));
    Assert.deepEqual(Shown(), [["Right"], ["Above"]]);
    Assert.equal(BoxOf("Main"), null);
    await userEvent.click(StripOf("Above"));
    Assert.deepEqual(Shown(), [["Above"], ["Right"]]);
    await userEvent.click(HideButton("Above"));
    Assert.deepEqual(Shown(), [[], ["Above", "Right"]]);
    Assert.ok(HasFocus(StripOf("Above")));
    Assert.ok(BoxOf("Main"));
    Assert.equal(onChange.mock.callCount(), 0);
});

await test("the borders of a wide area move by the keys, as far as each part keeps its least size", async () => {
    const { OnChange: onChange } = DrawParts(..._wide);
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
    const { SetSize: setSize } = DrawParts(..._wide);
    setSize(40, 50);
    Assert.deepEqual(Shown(), [["Above", "Right"], []]);
    const [border] = screen.getAllByRole("separator");
    Assert.ok(border);
    Assert.equal(border.getAttribute("aria-valuenow"), "50");
    border.focus();
    await userEvent.keyboard("{ArrowRight}{Home}");
    Assert.equal(border.getAttribute("aria-valuenow"), "50");
    setSize(..._small);
    Assert.equal(screen.queryByRole("separator"), null);
    await userEvent.click(StripOf("Right"));
    Assert.equal(screen.queryByRole("separator"), null);
    setSize(0, 0);
    Assert.deepEqual(Shown(), [["Right"], ["Above"]]);
    setSize(..._wide);
    Assert.equal(screen.getAllByRole("separator")[0]?.getAttribute("aria-valuenow"), "75");
});

await test("a larger area shows the arrangement again, and a small one then starts with the main part", async () => {
    const { SetSize: setSize } = DrawParts(..._wide);
    await userEvent.click(HideButton("Above"));
    setSize(..._small);
    await userEvent.click(StripOf("Above"));
    Assert.deepEqual(Shown(), [["Above"], ["Right"]]);
    setSize(..._wide);
    Assert.deepEqual(Shown(), [["Right"], ["Above"]]);
    Assert.ok(BoxOf("Main"));
    setSize(..._small);
    Assert.deepEqual(Shown(), [[], ["Above", "Right"]]);
});

await test("each part keeps its element, its typed text and its marked text in every change", async () => {
    const { SetSize: setSize } = DrawParts(..._wide);
    const box = BoxOf("Above");
    Assert.ok(box);
    await userEvent.type(box, "typed");
    box.setSelectionRange(1, 3);
    const order = Array.from(document.querySelectorAll("input"));
    fireEvent.click(HideButton("Above"));
    setSize(..._small);
    fireEvent.click(StripOf("Above"));
    setSize(..._wide);
    fireEvent.click(StripOf("Above"));
    Assert.ok(BoxOf("Above") === box);
    Assert.deepEqual([box.value, box.selectionStart, box.selectionEnd], ["typed", 1, 3]);
    Assert.ok(Array.from(document.querySelectorAll("input")).every((element, place) => element === order[place]));
});