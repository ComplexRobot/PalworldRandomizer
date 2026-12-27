import Assert from "node:assert/strict";
import { test } from "node:test";
import { ChooseFile, IsRefusal, PickFile } from "../Browser/FileDialogs.ts";
import type { FilePicker } from "../Browser/FilePicker.js";
import { GameFileNames } from "../UI/GameFiles/GameFileNames.ts";
import { NewWindow } from "./NewWindow.ts";

/** The ending of the files that the ordinary dialog shows. */
const _ending = ".pak";

/** The name of the type in the dialog whose files the browser can remember. */
const _typeName = "Archives";

/** The answer of the dialog whose files the browser can remember when it fails with the error of the name. */
function PickWith(error: string): Promise<FileSystemFileHandle | null> {
    return PickFile(() => Promise.reject(new DOMException(error, error)), "Archive", _typeName);
}

await test("a dialog that the user or the browser closes gives no file", async () => {
    Assert.equal(await PickWith("AbortError"), null);
});

await test("a dialog that the browser refuses before it knows of the click opens at the second request", async () => {
    let requests = 0;
    await PickFile(() => {
        requests += 1;
        return requests === 1 ? Promise.reject(new DOMException("", "NotAllowedError")) : Promise.resolve([]);
    }, "Archive", _typeName);
    Assert.equal(requests, 2);
});

await test("the dialog whose files the browser can remember shows those with the ending of the game file", async () => {
    const asked: Parameters<FilePicker>[0][] = [];

    for (const name of GameFileNames) {
        const file = await PickFile(options => {
            asked.push(options);
            return Promise.resolve([]);
        }, name, _typeName);
        Assert.equal(file, null);
    }

    Assert.deepEqual(asked.map(({ types }) => types.map(type => [type.description, ...Object.values(type.accept)])),
        [[[_typeName, [".pak"]]], [[_typeName, [".usmap"]]]]);
});

await test("a dialog that the browser does not open fails, and tells whether the page may open it", async () => {
    await Assert.rejects(PickWith("NotAllowedError"), IsRefusal);
    await Assert.rejects(PickWith("SecurityError"), error => !IsRefusal(error));
});

await test("the ordinary dialog shows the files of the ending and leaves nothing in the page", async () => {
    const page = NewWindow();
    const chosen = ChooseFile(page.document, _ending);
    const input = page.document.querySelector("input");
    Assert.equal(input?.accept, _ending);
    input.dispatchEvent(new page.Event("cancel"));
    Assert.equal(await chosen, null);
    Assert.equal(page.document.querySelector("input"), null);
});