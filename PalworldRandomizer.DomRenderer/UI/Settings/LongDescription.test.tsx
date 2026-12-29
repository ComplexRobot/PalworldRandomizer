import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { DoubleClick, DoubleClickPointers } from "../Shared/TestClicks.ts";
import { HasFocus } from "../Shared/TestFocus.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { DescriptionButtonWords } from "./DescriptionButtonWords.ts";
import { SwitchRow } from "./SwitchRow.tsx";
import { LessName, MoreName } from "./TestDescriptionButtons.ts";

/** The name of the setting of most tests. */
const _label = "Mode";

/** The start of the description of every test, and the item of its list. */
const _start = "Determines how the settings of the levels apply";
const _item = "Full: Scales the least and the greatest level of each spawn. ".repeat(4).trim();

/** The whole description, and how a screen reader tells it. */
const _description = `${_start}.\n\n- ${_item}`;
const _told = `${_start}. - ${_item}`;

/** Draws the row of a switch that is off, and returns what takes a change of it. */
function DrawRow(label = _label, isDisabled = false) {
    const onSwitch = mock.fn();
    render(<SwitchRow Label={label} Description={_description} ButtonWords={DescriptionButtonWords(EnglishTexts)}
        IsDisabled={isDisabled} IsOn={false} OnSwitch={onSwitch} />);
    return onSwitch;
}

/** The button in the row of the name, whichever words it has. */
function ButtonOf(label = _label): HTMLElement {
    return screen.getByRole("button", { name: name => [MoreName(label), LessName(label)].includes(name) });
}

/** The description that shows in the row of the name, around its button. */
function TextOf(label = _label): Element {
    const text = ButtonOf(label).closest(".long-description");
    Assert.ok(text, label);
    return text;
}

/**
 * What the row of the name shows: the text of the description, how many items its list has, whether the button has a
 * symbol, its name and whether it tells that it is expanded.
 */
function ShownIn(label = _label): readonly (string | number | boolean | null)[] {
    const [button, text] = [ButtonOf(label), TextOf(label)];
    return [text.textContent, text.querySelectorAll("li").length, button.querySelector("svg") !== null,
        button.getAttribute("aria-label"), button.getAttribute("aria-expanded")];
}

/** What ShownIn gives while the description is cut. */
function CutIn(label = _label): ReturnType<typeof ShownIn> {
    return [`${_start}…`, 0, true, MoreName(label), "false"];
}

/** What ShownIn gives while the whole description shows. */
function WholeIn(label = _label): ReturnType<typeof ShownIn> {
    return [`${_start}.${_item}`, 1, false, LessName(label), "true"];
}

/** Requires that only the first click counts of a double-click on the part of the cut description, and on the text. */
function RequireFirstClick(pointer: (typeof DoubleClickPointers)[number], partOf: () => Element): void {
    const onSwitch = DrawRow();
    DoubleClick(pointer, partOf(), () => screen.getByRole("switch"));
    Assert.deepEqual(ShownIn(), WholeIn());
    DoubleClick(pointer, TextOf(), TextOf);
    Assert.deepEqual(ShownIn(), CutIn());
    Assert.equal(onSwitch.mock.callCount(), 0);
    cleanup();
}

AddLayout();
afterEach(cleanup);

await test("a click on the button shows the whole description, and one on the text cuts it again", async () => {
    const onSwitch = DrawRow();
    Assert.deepEqual(ShownIn(), CutIn());
    await userEvent.click(ButtonOf());
    Assert.deepEqual(ShownIn(), WholeIn());
    await userEvent.click(TextOf());
    Assert.deepEqual(ShownIn(), CutIn());
    await userEvent.click(TextOf());
    Assert.deepEqual(ShownIn(), WholeIn());
    Assert.equal(onSwitch.mock.callCount(), 0);
});

await test("a click that ends a drag over the text changes nothing, and the next plain one counts", () => {
    DrawRow();
    const start: MouseEventInit = { clientX: 100, detail: 1 };
    const end: MouseEventInit = { clientX: 200, detail: 1 };

    [[CutIn(), WholeIn()], [WholeIn(), CutIn()]].forEach(([before, after]) => {
        const text = TextOf();
        fireEvent.mouseDown(text, start);
        document.getSelection()?.selectAllChildren(text);
        fireEvent.click(text, end);
        Assert.deepEqual(ShownIn(), before);
        Assert.equal(document.getSelection()?.isCollapsed, false);
        fireEvent.mouseDown(text, start);
        fireEvent.click(text, start);
        Assert.deepEqual(ShownIn(), after);
    });
});

await test("Enter and the space bar work the button, which keeps the focus", async () => {
    DrawRow();
    await userEvent.tab();
    const button = ButtonOf();
    Assert.ok(HasFocus(button));

    for (const [key, shown] of [["{Enter}", WholeIn()], [" ", CutIn()], [" ", WholeIn()],
        ["{Enter}", CutIn()]] as const) {
        await userEvent.keyboard(key);
        Assert.deepEqual(ShownIn(), shown);
        Assert.ok(HasFocus(button));
    }
});

await test("a screen reader hears the whole description at the control, and one button for it", async () => {
    DrawRow();
    Assert.ok(screen.getByRole("switch", { name: _label, description: _told }));
    Assert.equal(screen.getAllByRole("button").length, 1);
    await userEvent.click(ButtonOf());
    Assert.ok(screen.getByRole("switch", { name: _label, description: _told }));
    Assert.equal(screen.getAllByRole("button").length, 1);
});

await test("each row opens by itself, also a disabled one, which stays as it is", async () => {
    DrawRow("First");
    const onSwitch = DrawRow("Second", true);
    await userEvent.click(TextOf("Second"));
    Assert.deepEqual([ShownIn("First"), ShownIn("Second")], [CutIn("First"), WholeIn("Second")]);
    Assert.equal(onSwitch.mock.callCount(), 0);
    Assert.equal(screen.getByRole<HTMLInputElement>("switch", { name: "Second" }).disabled, true);
});

await test("the second click of a double-click on the button or the text acts on nothing under the pointer", () => {
    DoubleClickPointers.forEach(pointer => {
        RequireFirstClick(pointer, ButtonOf);
        RequireFirstClick(pointer, TextOf);
    });
});

await test("the window scrolls to the description once it is cut again, and stays before that", async context => {
    const scroll = context.mock.method(Element.prototype, "scrollIntoView");
    DrawRow();
    await userEvent.click(ButtonOf());
    Assert.equal(scroll.mock.callCount(), 0);
    await userEvent.click(TextOf());
    Assert.equal(scroll.mock.callCount(), 1);
    Assert.ok(scroll.mock.calls[0]?.this === TextOf());
});