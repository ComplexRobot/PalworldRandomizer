import Assert from "node:assert/strict";
import { test } from "node:test";
import { SystemFiles } from "./SystemFiles.ts";
import { AnswerCommands } from "./TestCommands.ts";

/** The path of a file. */
const _path = "/games/Pal-Windows.pak";

/** Has the host answer the look at a file by the function, and returns what the page makes of it. */
function FaultFrom(answer: () => unknown): ReturnType<SystemFiles["FindFault"]> {
    AnswerCommands(answer);
    return new SystemFiles().FindFault(_path);
}

/** Has the host answer the dialog with this, and returns what the page makes of it. */
function ChoiceFrom(told: unknown): ReturnType<SystemFiles["Choose"]> {
    AnswerCommands(() => told);
    return new SystemFiles().Choose("Title", [], null);
}

await test("the page takes each reason of the host, and none for a file that opens", async () => {
    for (const told of ["Missing", "Folder", null]) {
        Assert.equal(await FaultFrom(() => told), told);
    }
});

await test("a reason that the host does not have is an error", async () => {
    for (const told of ["Gone", "Unopened", "NeedsPermission", "", 5, {}, undefined]) {
        await Assert.rejects(FaultFrom(() => told), TypeError);
    }
});

await test("the error of the system for a file that the app may not read reaches the page", async () => {
    const text = `The app cannot read ${_path}: Permission denied (os error 13)`;
    await Assert.rejects(FaultFrom(() => Promise.reject(new Error(text))), { message: text });
});

await test("the page takes a path or null from the dialog, and any other answer is an error", async () => {
    Assert.equal(await ChoiceFrom(_path), _path);
    Assert.equal(await ChoiceFrom(null), null);
    await Assert.rejects(ChoiceFrom(5), TypeError);
    await Assert.rejects(ChoiceFrom(undefined), TypeError);
});