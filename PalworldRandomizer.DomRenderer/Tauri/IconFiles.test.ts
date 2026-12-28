import Assert from "node:assert/strict";
import { test } from "node:test";
import { AppDataPlace } from "./AppDataPlace.ts";
import { IconFiles } from "./IconFiles.ts";
import { AnswerCommands } from "./TestCommands.ts";

/** The name of an icon, as .NET gives it on Windows. */
const _name = "PalIcon\\Pal.png";

/** Has the host fail to read the file with the text. */
function FailWith(text: string): void {
    AnswerCommands(() => Promise.reject(new Error(text)));
}

await test("the page reads the icon from the folder of the icons as a picture", async () => {
    const asked: unknown[] = [];
    AnswerCommands((command, values) => {
        asked.push([command, values]);
        return new Uint8Array([1, 2]).buffer;
    });
    const icon = await new IconFiles().Read(_name);
    Assert.ok(icon);
    Assert.equal(icon.type, "image/png");
    Assert.deepEqual([...new Uint8Array(await icon.arrayBuffer())], [1, 2]);
    Assert.deepEqual(asked, [["plugin:fs|read_file", { path: `Images/${_name}`, options: AppDataPlace }]]);
});

await test("a missing file and a missing folder give no icon, and any other error reaches the caller", async () => {
    for (const text of ["No such file or directory (os error 2)", "The system cannot find the path (os error 3)"]) {
        FailWith(text);
        Assert.equal(await new IconFiles().Read(_name), null);
    }

    for (const text of ["Permission denied (os error 13)", "forbidden path: Images"]) {
        FailWith(text);
        await Assert.rejects(new IconFiles().Read(_name), { message: text });
    }
});