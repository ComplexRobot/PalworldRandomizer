import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render } from "@testing-library/react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { TabCommands } from "../Tabs/TabCommands.ts";
import { TitleRow } from "./TitleRow.tsx";

/** The version that the tests show, with build metadata. */
const _version = "1.2.3-test+0123abcd";

/** The text of each part of the drawn title row, in their order. */
function PartTexts(): readonly string[] {
    return Array.from(document.querySelector(".title-row")?.children ?? [], part => part.textContent);
}

/** The title in the drawn title row. */
function Title(): string | undefined {
    return PartTexts()[1];
}

afterEach(cleanup);

await test("the row shows the grid symbol, the title, the version and the word for each kind of build", () => {
    const tabs = new TabCommands();
    const { rerender: drawAgain } = render(<TitleRow Tabs={tabs} Version={_version} BuildKind="Desktop"
        Texts={EnglishTexts} />);
    Assert.deepEqual(PartTexts(), ["\uF462", "New Tab", "1.2.3-test", "Desktop"]);
    drawAgain(<TitleRow Tabs={tabs} Version={_version} BuildKind="Browser" Texts={EnglishTexts} />);
    Assert.deepEqual(PartTexts(), ["\uF462", "New Tab", "1.2.3-test", "Browser"]);
});

await test("the title follows the selected tab and a change of its page", () => {
    const tabs = new TabCommands();
    render(<TitleRow Tabs={tabs} Version={_version} BuildKind="Desktop" Texts={EnglishTexts} />);
    act(() => {
        tabs.OpenPage(1, "Settings");
    });
    Assert.equal(Title(), "Settings");
    act(() => {
        tabs.Add();
    });
    Assert.equal(Title(), "New Tab");
    act(() => {
        tabs.Select(1);
    });
    Assert.equal(Title(), "Settings");
});

await test("a change of the language changes the title and the word for the build", () => {
    const tabs = new TabCommands();
    const { rerender: drawAgain } = render(<TitleRow Tabs={tabs} Version={_version} BuildKind="Desktop"
        Texts={EnglishTexts} />);
    const spanish = { ...EnglishTexts, NewTabPageName: "Nueva pesta\u00F1a", DesktopBuild: "Escritorio" };
    drawAgain(<TitleRow Tabs={tabs} Version={_version} BuildKind="Desktop" Texts={spanish} />);
    Assert.deepEqual(PartTexts(), ["\uF462", "Nueva pesta\u00F1a", "1.2.3-test", "Escritorio"]);
});