import Assert from "node:assert/strict";
import { test } from "node:test";
import { BrowserGameFiles } from "../Browser/BrowserGameFiles.ts";
import type { FilePicker } from "../Browser/FilePicker.js";
import { GameFileNames } from "../UI/GameFiles/GameFileNames.ts";

await test("the dialog whose files the browser can remember names each type in the present language", async () => {
    const asked: Parameters<FilePicker>[0][] = [];
    let language = "English";
    const files = new BrowserGameFiles({
        /** Notes what the dialog shall show, and closes it without a file. */
        showOpenFilePicker(options) {
            asked.push(options);
            return Promise.resolve([]);
        },
    }, {
        /** Knows no file. */
        Read: () => Promise.resolve(null),

        /** Keeps nothing. */
        Save: () => Promise.resolve(),
    }, () => ({ ArchiveTypeName: `${language} archives`, MappingsTypeName: `${language} mapping files` }));

    for (const name of GameFileNames) {
        Assert.equal(await files.Choose(name), null);
        language = "German";
    }

    Assert.deepEqual(asked.map(({ types }) => types.map(({ description }) => description)),
        [["English archives"], ["German mapping files"]]);
});