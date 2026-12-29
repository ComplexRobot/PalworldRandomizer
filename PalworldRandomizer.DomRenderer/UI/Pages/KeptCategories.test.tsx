import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { type ReactNode, useState } from "react";
import { useStore } from "zustand";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { CategoriesOf } from "../Settings/CategoriesOf.ts";
import { CurrentCategory, OpenCategory } from "../Settings/CategoryRules.ts";
import type { SettingsCategory } from "../Settings/SettingsCategory.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import { KeptCategories } from "./KeptCategories.tsx";
import { PageFrame } from "./PageFrame.tsx";
import { PageParts } from "./PageParts.tsx";
import { ScrollPlaces } from "./ScrollPlaces.ts";
import { ScrollDown } from "./TestCategories.tsx";

/** What the made-up category shows and does. */
interface IMadeUpCategoryProperties {
    /** The name of the category. */
    readonly Name: string;

    /** Tells that the category came into the document. */
    readonly OnFirstDrawing: () => void;
}

/** What the made-up page shows and does. */
interface IMadeUpPageProperties {
    /** The tabs, of which the first one shows the page. */
    readonly Tabs: TabCommands;

    /** Takes the name of each category that comes into the document. */
    readonly OnFirstDrawing: (category: string) => void;
}

/** A category that no page of the app has: a counter, a section that opens, a text box and a box that scrolls. */
function MadeUpCategory(properties: IMadeUpCategoryProperties): ReactNode {
    const { Name: name, OnFirstDrawing: onFirstDrawing } = properties;
    const [count, setCount] = useState(() => {
        onFirstDrawing();
        return 0;
    });
    return <section aria-label={name}>
        <button type="button" onClick={() => {
            setCount(count + 1);
        }}>Clicked {count}</button>
        <details>
            <summary>More</summary>
        </details>
        <input type="text" aria-label="Note" />
        <div role="log" />
    </section>;
}

/** The Settings page of the first tab with made-up categories in the place of its own. */
function MadeUpPage(properties: IMadeUpPageProperties): ReactNode {
    const { Tabs: tabs, OnFirstDrawing: onFirstDrawing } = properties;
    const page = useStore(tabs.State, state => state.Tabs[0]?.Page);
    const [scroll] = useState(() => new ScrollPlaces());
    Assert.ok(page);
    return <PageFrame TabId={1} IsInUse Scroll={scroll} Tabs={tabs}>
        <PageParts Page={page} Panels={{}} Scroll={scroll} Texts={EnglishTexts} OnChange={Assert.fail}>
            <KeptCategories Current={CurrentCategory(CategoriesOf.Settings, page.History)}
                Draw={category => <MadeUpCategory Name={category} OnFirstDrawing={() => {
                    onFirstDrawing(category);
                }} />} />
        </PageParts>
    </PageFrame>;
}

/** Draws the made-up page. Returns the names of the drawn categories, and what opens one of them. */
function DrawMadeUpPage() {
    const drawn: string[] = [];
    const tabs = new TabCommands();
    tabs.OpenPage(1, "Settings");
    render(<MadeUpPage Tabs={tabs} OnFirstDrawing={category => drawn.push(category)} />);

    /**
     * Opens the category as a click in the list does. When the page takes the focus from a text box with typed text,
     * user-event sends an event in an act of its own, which React does not allow while a synchronous act draws.
     */
    async function Open(category: SettingsCategory): Promise<void> {
        await act(() => {
            tabs.ChangeHistory(1, OpenCategory(category));
            return Promise.resolve();
        });
    }

    return { Drawn: drawn, Open };
}

/** The button of the category that shows, which counts its clicks. */
function Counter(): HTMLElement {
    return screen.getByRole("button", { name: /^Clicked/ });
}

/** The text box of the category that shows. */
function Note(): HTMLInputElement {
    return screen.getByRole("textbox", { name: "Note" });
}

/** What the category that shows holds: its counter, whether its section is open, its text and the place of its box. */
function Held(): readonly unknown[] {
    return [
        Counter().textContent,
        Counter().parentElement?.querySelector("details")?.open,
        Note().value,
        screen.getByRole("log").scrollTop,
    ];
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("a category comes back as the user left it, whatever it holds, without code of its own", async () => {
    const { Open: open } = DrawMadeUpPage();
    const untouched = Held();
    await userEvent.click(Counter());
    await userEvent.click(screen.getByText("More"));
    await userEvent.type(Note(), "typed");
    const box = screen.getByRole("log");
    ScrollDown(box, 30);
    const left = Held();
    Assert.deepEqual(left, ["Clicked 1", true, "typed", 30]);
    await open("Licenses");
    Assert.deepEqual(Held(), untouched);

    // A browser can forget the place of a hidden box, and tells nothing of it.
    box.scrollTop = 0;
    await open("Setup");
    Assert.deepEqual(Held(), left);
});

await test("a category is drawn when the user opens it for the first time, and not again", async () => {
    const { Drawn: drawn, Open: open } = DrawMadeUpPage();
    Assert.deepEqual(drawn, ["Setup"]);
    await open("Licenses");
    await open("Setup");
    await open("Licenses");
    Assert.deepEqual(drawn, ["Setup", "Licenses"]);
});

await test("a hidden category is out of reach of the Tab key and of a screen reader", async () => {
    const { Open: open } = DrawMadeUpPage();
    const hidden = Note();
    await open("Licenses");
    Assert.ok(screen.getByRole("region", { name: "Licenses" }));
    Assert.ok(screen.queryByRole("region", { name: "Setup" }) === null);
    const reached = new Set<Element | null>();

    for (let presses = 0; presses < 10; presses++) {
        await userEvent.tab();
        reached.add(document.activeElement);
    }

    Assert.ok(reached.has(Note()));
    Assert.ok(!reached.has(hidden));
});