import Assert from "node:assert/strict";
import { test } from "node:test";
import type { IDraftedFile } from "./IDraftedFile.js";
import { SettingsFile } from "./SettingsFile.ts";

/** The steps of a change that the tests let fail. */
type FailingStep = "WriteDraft" | "PutDraft";

/** A file in memory with its draft. */
class MemoryFile implements IDraftedFile {
    /** The text of the file. */
    public Text: string | null;

    /** The text of the draft. */
    public Draft: string | null;

    /** The step that fails. */
    private readonly _failing: FailingStep | null;

    /** Holds the texts at first. */
    public constructor(text: string | null = null, draft: string | null = null, failing: FailingStep | null = null) {
        this.Text = text;
        this.Draft = draft;
        this._failing = failing;
    }

    /** The text. */
    public Read(): Promise<string | null> {
        return Promise.resolve(this.Text);
    }

    /** Creates the draft, if it is missing. */
    public TryDraft(): Promise<boolean> {
        const isFree = this.Draft === null;
        this.Draft ??= "";
        return Promise.resolve(isFree);
    }

    /** Writes the text, or a part of it when this step fails, as on a full disk. */
    public WriteDraft(text: string): Promise<void> {
        this.Draft = this._failing === "WriteDraft" ? text.slice(1) : text;
        return this.EndStep("WriteDraft");
    }

    /** Puts the draft in the place of the text. */
    public PutDraft(): Promise<void> {
        if (this._failing !== "PutDraft") {
            [this.Text, this.Draft] = [this.Draft, null];
        }

        return this.EndStep("PutDraft");
    }

    /** Removes the draft. */
    public DropDraft(): Promise<void> {
        this.Draft = null;
        return Promise.resolve();
    }

    /** Ends the step, with an error when it is the one that fails. */
    private EndStep(step: FailingStep): Promise<void> {
        return this._failing === step ? Promise.reject(new Error("planted")) : Promise.resolve();
    }
}

await test("a first change creates the file, another copy of the app reads it, and no draft stays", async () => {
    const file = new MemoryFile();
    Assert.equal(await new SettingsFile(file).Read(), null);
    await new SettingsFile(file).Change(text => `${String(text)} and new`);
    Assert.equal(await new SettingsFile(file).Read(), "null and new");
    Assert.equal(file.Draft, null);
});

await test("two copies of the app that change the file at the same time keep both changes", async () => {
    const file = new MemoryFile("");
    await Promise.all(["a", "b"].map(change => new SettingsFile(file).Change(text => `${String(text)}${change}`)));
    Assert.deepEqual(file.Text?.split("").toSorted(), ["a", "b"]);
});

await test("a change that fails tells its error and leaves the old text and no draft", async () => {
    for (const step of ["WriteDraft", "PutDraft"] as const) {
        const file = new MemoryFile("old", null, step);
        await Assert.rejects(new SettingsFile(file).Change(() => "new"), /planted/);
        Assert.deepEqual([file.Text, file.Draft], ["old", null]);
    }
});

await test("a draft that a killed copy of the app left behind holds up a change for five seconds", async context => {
    const pauses = context.mock.method(globalThis, "setTimeout", (resume: () => void) => {
        queueMicrotask(resume);
    });
    const file = new MemoryFile("old", "ne");
    await new SettingsFile(file).Change(() => "new");
    Assert.deepEqual([file.Text, file.Draft], ["new", null]);
    Assert.equal(pauses.mock.calls.length * 20, 5_000);
});