import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { DoubleClick, DoubleClickPointers } from "../Shared/TestClicks.ts";
import { HasFocus } from "../Shared/TestFocus.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { DescriptionLinkWords } from "./DescriptionLinkWords.ts";
import { SwitchRow } from "./SwitchRow.tsx";

/** The start of the description of every test, and the item of its list. */
const _start = "Determines how the settings of the levels apply";
const _item = "Full: Scales the least and the greatest level of each spawn. ".repeat(4).trim();

/** The whole description, and how a screen reader tells it. */
const _description = `${_start}.\n\n- ${_item}`;
const _told = `${_start}. - ${_item}`;

/** Draws the row of a switch that is off, and returns what takes a change of it. */
function DrawRow(label = "Mode", isDisabled = false) {
    const onSwitch = mock.fn();
    render(<SwitchRow Label={label} Description={_description} LinkWords={DescriptionLinkWords(EnglishTexts)}
        IsDisabled={isDisabled} IsOn={false} OnSwitch={onSwitch} />);
    return onSwitch;
}

/** The link in the row of the name, whichever word it shows. */
function LinkOf(label = "Mode"): HTMLElement {
    return screen.getByRole("button", { name: new RegExp(`^(?:more\\.\\.\\.|less) ${label}$`) });
}

/** The texts that the description shows with its link, and whether the link tells that it is expanded. */
function ShownBy(link: HTMLElement): readonly (string | null)[] {
    return [...Array.from(link.parentElement?.children ?? [], part => part.textContent),
        link.getAttribute("aria-expanded")];
}

/** What ShownBy gives while the description is cut, and while it shows whole. */
const _cut = [`${_start}…`, "more...", "false"] as const;
const _whole = [`${_start}.`, _item, "less", "true"] as const;

AddLayout();
afterEach(cleanup);

await test("a click on the link shows the whole description, and the next one cuts it again", async () => {
    const onSwitch = DrawRow();
    Assert.deepEqual(ShownBy(LinkOf()), _cut);
    await userEvent.click(LinkOf());
    Assert.deepEqual(ShownBy(LinkOf()), _whole);
    Assert.equal(LinkOf().parentElement?.querySelectorAll("li").length, 1);
    await userEvent.click(LinkOf());
    Assert.deepEqual(ShownBy(LinkOf()), _cut);
    Assert.equal(onSwitch.mock.callCount(), 0);
});

await test("Enter and the space bar work the link, which keeps the focus", async () => {
    DrawRow();
    await userEvent.tab();
    const link = LinkOf();
    Assert.ok(HasFocus(link));

    for (const [key, shown] of [["{Enter}", _whole], [" ", _cut], [" ", _whole], ["{Enter}", _cut]] as const) {
        await userEvent.keyboard(key);
        Assert.deepEqual(ShownBy(link), shown);
        Assert.ok(HasFocus(link));
    }
});

await test("a screen reader hears the whole description at the control, without the word of the link", async () => {
    DrawRow();
    Assert.ok(screen.getByRole("switch", { name: "Mode", description: _told }));
    await userEvent.click(LinkOf());
    Assert.ok(screen.getByRole("switch", { name: "Mode", description: _told }));
});

await test("each row opens by itself, also a disabled one, which stays as it is", async () => {
    DrawRow("First");
    const onSwitch = DrawRow("Second", true);
    await userEvent.click(LinkOf("Second"));
    Assert.deepEqual([LinkOf("First"), LinkOf("Second")].map(ShownBy), [_cut, _whole]);
    Assert.equal(onSwitch.mock.callCount(), 0);
    Assert.equal(screen.getByRole<HTMLInputElement>("switch", { name: "Second" }).disabled, true);
});

await test("the second click of a double-click on the link acts on nothing that comes under the pointer", () => {
    DoubleClickPointers.forEach(pointer => {
        const onSwitch = DrawRow();
        DoubleClick(pointer, LinkOf(), () => screen.getByRole("switch"));
        Assert.deepEqual(ShownBy(LinkOf()), _whole);
        Assert.equal(onSwitch.mock.callCount(), 0);
        cleanup();
    });
});

await test("the window scrolls to the link once the description is cut again, and stays before that", async context => {
    const scroll = context.mock.method(Element.prototype, "scrollIntoView");
    DrawRow();
    await userEvent.click(LinkOf());
    Assert.equal(scroll.mock.callCount(), 0);
    await userEvent.click(LinkOf());
    Assert.equal(scroll.mock.callCount(), 1);
    Assert.ok(scroll.mock.calls[0]?.this === LinkOf());
});