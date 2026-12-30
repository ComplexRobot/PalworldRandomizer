import Assert from "node:assert/strict";
import { test } from "node:test";
import { MadeUpHost } from "./MadeUpHost.ts";

await test("a test may use the answers that the questions got from the real host", async () => {
    const host = new MadeUpHost({ System: "Linux" });
    await host.UI.GameFiles?.ReadKept("Archive");
    host.RequireCoveredAnswers();
});

await test("a kind of answer that no question covers fails the test that uses it, and the error names it", async () => {
    const host = new MadeUpHost({ System: "Linux" });
    host.Storage.SetAccess("AutoSavedTemplate.json", "Locked");
    await Assert.rejects(async () => host.UI.ReleasedSettings?.Read());
    Assert.throws(() => {
        host.RequireCoveredAnswers();
    }, /No question asks a real host on Linux .*: ReleasedSettings\.Read fails\. /);
});