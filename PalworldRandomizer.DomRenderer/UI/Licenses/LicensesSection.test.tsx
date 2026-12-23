import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { LicensesSection } from "./LicensesSection.tsx";

/** The licenses that the tests load. */
const _notices = "planted 1.0.0 (MIT)\n\nMIT License";

/** Draws the section, whose loads get the answers in their order, and returns the list of the addresses it asks for. */
function DrawSection(...answers: readonly (() => Response)[]): readonly string[] {
    const asked: string[] = [];
    mock.method(globalThis, "fetch", (address: string) => {
        asked.push(address);
        const answer = answers[asked.length - 1];
        return answer === undefined ? Promise.reject(new Error("No answer")) : Promise.resolve().then(answer);
    });
    render(<LicensesSection Texts={EnglishTexts} />);
    return asked;
}

/** Clicks the name of the section, which opens or closes it. */
async function ClickName(): Promise<void> {
    await userEvent.click(screen.getByText("Licenses"));
}

/** Whether the section is open. */
function IsOpen(): boolean | undefined {
    return document.querySelector("details")?.open;
}

afterEach(() => {
    cleanup();
    mock.restoreAll();
});

await test("the section starts closed and loads nothing", () => {
    const asked = DrawSection(() => new Response(_notices));
    Assert.equal(IsOpen(), false);
    Assert.deepEqual(asked, []);
    Assert.equal(screen.queryByRole("textbox"), null);
});

await test("the open section shows the licenses as text that nobody can change, and loads them once", async () => {
    const asked = DrawSection(() => new Response(_notices));
    await ClickName();
    const box = await screen.findByRole<HTMLTextAreaElement>("textbox", { name: "Licenses" });
    Assert.deepEqual([IsOpen(), box.value, box.readOnly], [true, _notices, true]);
    await ClickName();
    await ClickName();
    Assert.deepEqual(asked, ["renderer/Notices.txt"]);
});

await test("a failed load says so, and the section loads the licenses when the user opens it again", async () => {
    const refusals: readonly (() => Response)[] = [() => new Response("", { status: 404 }), () => {
        throw new TypeError("Failed to fetch");
    }];

    for (const refusal of refusals) {
        const asked = DrawSection(refusal, () => new Response(_notices));
        await ClickName();
        Assert.ok(await screen.findByText(/^The licenses could not be loaded\./));
        await ClickName();
        Assert.equal(asked.length, 1);
        await ClickName();
        Assert.ok(await screen.findByRole("textbox", { name: "Licenses" }));
        Assert.equal(asked.length, 2);
        cleanup();
    }
});