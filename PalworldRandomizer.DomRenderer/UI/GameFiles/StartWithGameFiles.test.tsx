import Assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { act, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { TestGameData, TestGameFiles, TestHost } from "../Host/TestHost.ts";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { MemoryStorage } from "../Settings/TestSettings.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { AddPageElements } from "../Shared/TestPage.ts";
import { StartUI } from "../StartUI.tsx";
import { TabTitles, ToastText, ToastTitles } from "./TestBoxes.ts";
import { Settle } from "./TestSettle.ts";

AddLayout();
AddPopovers();
beforeEach(AddPageElements);

await test("the app starts with the files of the last session and tests them", async () => {
    const data = TestGameData();
    const files = TestGameFiles({ ReadKept: name => Promise.resolve({ Text: name }) });
    await act(() => StartUI(TestHost({ GameFiles: files, GameData: data, Settings: MemoryStorage() })));
    await Settle();
    Assert.deepEqual([...TabTitles(), ...ToastTitles()], ["New Tab*"]);
    Assert.equal(data.Requests.length, 1);
});

await test("the app starts on Setup without the files, and logs and shows a dialog that cannot open", async () => {
    const errors: string[] = [];
    const files = TestGameFiles({ Choose: () => Promise.reject(new Error("no dialog")) });
    await act(() => StartUI(TestHost({
        GameFiles: files, Settings: MemoryStorage(), ReportError: text => errors.push(text),
    })));
    await Settle();
    Assert.deepEqual(TabTitles(), ["Settings*"]);
    await userEvent.click(screen.getByRole("button", { name: "Choose file Pal-Windows.pak" }));
    await Settle();
    Assert.equal(ToastText("Something went wrong"), "no dialog");
    Assert.equal(errors.length, 1);
    Assert.match(errors[0] ?? "", /^Error: no dialog/);
});