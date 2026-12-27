import Assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { JsonValue } from "../../Notices/JsonValue.ts";
import { FormattedDate } from "./FormattedDate.ts";

/** The address of the table of formats with what .NET makes of each, which the C# tests read too. */
const _table = new URL("../../../.github/checks/FileNameDates.json", import.meta.url).href;

await test("each format of the table gives the same name as in .NET", async () => {
    const examples = JsonValue.Parse(_table, await readFile(new URL(_table), "utf8")).Items();
    Assert.ok(examples.length > 0);

    for (const example of examples) {
        const format = example.Field("Format").Text();
        const time = example.Field("Time").Text();
        Assert.equal(FormattedDate(format, new Date(time)), example.Field("Name").Text(), `${format} at ${time}`);
    }
});