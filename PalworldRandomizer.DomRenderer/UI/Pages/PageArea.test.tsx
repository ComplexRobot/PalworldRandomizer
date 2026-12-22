import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { TabCommands } from "../Tabs/TabCommands.ts";
import { PageArea } from "./PageArea.tsx";

/** The one visible search box. */
function SearchBox(): HTMLInputElement {
    return screen.getByRole("textbox", { name: "Search pages" });
}

afterEach(cleanup);

await test("each tab keeps the text of its search box, and only the page of the selected tab shows", async () => {
    const tabs = new TabCommands();
    render(<PageArea Tabs={tabs} Texts={{ SearchPagesHint: "Search pages" }} />);
    await userEvent.type(SearchBox(), "pal");
    act(() => {
        tabs.Add();
    });
    Assert.equal(SearchBox().value, "");
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.equal(SearchBox().value, "pal");
});