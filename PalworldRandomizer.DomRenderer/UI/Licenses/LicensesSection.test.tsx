import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { LicensesCommands } from "./LicensesCommands.ts";
import { LicensesSection } from "./LicensesSection.tsx";
import { LoadNotices } from "./LoadNotices.ts";

/** The licenses that the tests load. */
const _notices = "planted 1.0.0 (MIT)\n\nMIT License";

/** An answer of the server, or an error in its place. */
type Answer = () => Response | Promise<Response>;

/** What the drawn section did. */
interface ISectionCalls {
    /** The addresses for which it asked. */
    readonly Asked: readonly string[];

    /** The texts of the errors that it logged. */
    readonly Logged: readonly string[];
}

/** Draws the section, whose loads get the answers in their order. */
function DrawSection(...answers: readonly Answer[]): ISectionCalls {
    const asked: string[] = [];
    const logged: string[] = [];
    mock.method(globalThis, "fetch", (address: string) => {
        asked.push(address);
        const answer = answers[asked.length - 1];
        return answer === undefined ? Promise.reject(new Error("No answer")) : Promise.resolve().then(answer);
    });
    const licenses = new LicensesCommands(LoadNotices, { ReportError: text => logged.push(text) });
    render(<LicensesSection Texts={EnglishTexts} Licenses={licenses} />);
    return { Asked: asked, Logged: logged };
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
    const { Asked: asked } = DrawSection(() => new Response(_notices));
    Assert.equal(IsOpen(), false);
    Assert.deepEqual(asked, []);
    Assert.equal(screen.queryByRole("textbox"), null);
});

await test("the open section shows the licenses as text that nobody can change, and loads them once", async () => {
    const { Asked: asked } = DrawSection(() => new Response(_notices));
    await ClickName();
    const box = await screen.findByRole<HTMLTextAreaElement>("textbox", { name: "Licenses" });
    Assert.deepEqual([IsOpen(), box.value, box.readOnly], [true, _notices, true]);
    await ClickName();
    await ClickName();
    Assert.deepEqual(asked, ["Assets/Notices.txt"]);
});

await test("a section that closes and opens again during a load waits for that load", async () => {
    const answer = Promise.withResolvers<Response>();
    const { Asked: asked, Logged: logged } = DrawSection(() => answer.promise);
    await ClickName();
    await ClickName();
    await ClickName();
    Assert.equal(IsOpen(), true);
    answer.resolve(new Response(_notices));
    Assert.ok(await screen.findByRole("textbox", { name: "Licenses" }));
    Assert.equal(asked.length, 1);
    Assert.deepEqual(logged, []);
});

await test("a failed load says so and logs why, and the section loads again when the user opens it again", async () => {
    const refusals: readonly (readonly [Answer, RegExp])[] = [[() => new Response("", { status: 404 }), /404/], [() => {
        throw new TypeError("Failed to fetch");
    }, /^TypeError: Failed to fetch/]];

    for (const [refusal, reason] of refusals) {
        const { Asked: asked, Logged: logged } = DrawSection(refusal, () => new Response(_notices));
        await ClickName();
        Assert.ok(await screen.findByText(/^The licenses could not be loaded\./));
        await ClickName();
        Assert.equal(asked.length, 1);
        await ClickName();
        Assert.ok(await screen.findByRole("textbox", { name: "Licenses" }));
        Assert.equal(asked.length, 2);
        Assert.equal(logged.length, 1);
        Assert.match(logged[0] ?? "", reason);
        cleanup();
    }
});

await test("a failed load says so when the error log fails too, and the section can load again", async () => {
    const answers = [new Response("", { status: 404 }), new Response(_notices)];
    mock.method(globalThis, "fetch", () => Promise.resolve(answers.shift()));
    mock.method(console, "error", () => undefined);
    const errorLog = {
        /** Fails, as a log on a full disk does. */
        ReportError() {
            throw new Error("The disk is full");
        },
    };
    render(<LicensesSection Texts={EnglishTexts} Licenses={new LicensesCommands(LoadNotices, errorLog)} />);
    await ClickName();
    Assert.ok(await screen.findByText(/^The licenses could not be loaded\./));
    await ClickName();
    await ClickName();
    Assert.ok(await screen.findByRole("textbox", { name: "Licenses" }));
});