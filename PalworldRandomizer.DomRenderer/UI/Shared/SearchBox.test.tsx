import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { type ReactNode, useState } from "react";
import { SearchBox } from "./SearchBox.tsx";
import { FirstArguments } from "./TestCalls.ts";
import { HasFocus } from "./TestFocus.ts";

/** The hint of the box, which is its accessible name too. */
const _hint = "Search areas";

/** The accessible name of the button that empties the box. */
const _clearLabel = "Clear search";

/** What the box of the tests reports. */
interface IHeldBoxProperties {
    /** Takes each text that the box gets. */
    readonly OnSearch: (text: string) => void;
}

/** A search box that keeps its text. */
function HeldBox({ OnSearch: onSearch }: IHeldBoxProperties): ReactNode {
    const [text, setText] = useState("");
    return <SearchBox Hint={_hint} ClearLabel={_clearLabel} Text={text} OnSearch={changed => {
        onSearch(changed);
        setText(changed);
    }} />;
}

/** The search box. */
function ShownBox(): HTMLInputElement {
    return screen.getByRole("searchbox", { name: _hint });
}

/** The button that empties the box, or null while the box has none. */
function ClearButton(): HTMLElement | null {
    return screen.queryByRole("button", { name: _clearLabel });
}

afterEach(cleanup);

await test("the box reports each text, and has the button only while it holds one", async () => {
    const onSearch = mock.fn<(text: string) => void>();
    render(<HeldBox OnSearch={onSearch} />);
    Assert.equal(ClearButton() === null, true);
    await userEvent.type(ShownBox(), "Pal");
    Assert.deepEqual(FirstArguments(onSearch), ["P", "Pa", "Pal"]);
    Assert.equal(ClearButton() === null, false);
    await userEvent.clear(ShownBox());
    Assert.equal(ClearButton() === null, true);
});

await test("the button empties the box, by the mouse as by the keyboard, and leaves it the focus", async () => {
    render(<HeldBox OnSearch={mock.fn()} />);

    /** Types a text, empties the box in the given way and checks what is left. */
    async function CheckClearing(clear: () => Promise<void>): Promise<void> {
        await userEvent.type(ShownBox(), "Pal");
        await clear();
        Assert.equal(ShownBox().value, "");
        Assert.equal(ClearButton() === null, true);
        Assert.ok(HasFocus(ShownBox()));
    }

    await CheckClearing(async () => {
        await userEvent.click(screen.getByRole("button", { name: _clearLabel }));
    });
    await CheckClearing(async () => {
        await userEvent.tab();
        await userEvent.keyboard("{Enter}");
    });
});