import Assert from "node:assert/strict";
import { test } from "node:test";
import { BrowserFile } from "../Browser/BrowserFile.ts";
import type { GameFileObstacle } from "../UI/Host/GameFileObstacle.js";

/** The name of each file. */
const _name = "Pal-Windows.pak";

/** Each error with which a browser refuses the file of a handle, and what it means for the user. */
const _refusals: readonly (readonly [string, GameFileObstacle])[] = [
    ["NotFoundError", "Missing"],
    ["NotAllowedError", "Unopened"],
    ["SecurityError", "Unopened"],
];

/** Fails with an error that no browser gives. */
function Refuse(): Promise<never> {
    return Promise.reject(new Error("The app only reads the files."));
}

/** A handle with the state of the permission, which gives its file and asks the user by the functions. */
function HandleOf(permission: PermissionState, getFile: () => Promise<File>,
    requestPermission: () => Promise<PermissionState> = Refuse): FileSystemFileHandle {
    return {
        kind: "file",
        name: _name,
        getFile,
        queryPermission: () => Promise.resolve(permission),
        requestPermission,
        createWritable: Refuse,
        isSameEntry: Refuse,
    };
}

await test("a handle gives its file as it is now, and has no obstacle", async () => {
    const contents = ["first", "second"];
    const file = new BrowserFile(_name, HandleOf("granted",
        () => Promise.resolve(new File([contents.shift() ?? ""], _name))));
    Assert.equal(await file.Check(), null);
    Assert.equal(await (await file.Open()).text(), "second");
});

await test("a handle with an open question for the user is not read", async () => {
    Assert.equal(await new BrowserFile(_name, HandleOf("prompt", Refuse)).Check(), "NeedsPermission");
});

await test("a question that the browser refuses before it knows of the click comes at the second request", async () => {
    let requests = 0;
    await new BrowserFile(_name, HandleOf("prompt", Refuse, () => {
        requests += 1;
        return requests === 1 ? Promise.reject(new DOMException("", "SecurityError")) : Promise.resolve("granted");
    })).AskPermission();
    Assert.equal(requests, 2);
});

await test("the error of the browser tells why it refuses the file of a handle", async () => {
    const found = await Promise.all(_refusals.map(([error]) => new BrowserFile(_name,
        HandleOf("granted", () => Promise.reject(new DOMException("", error)))).Check()));
    Assert.deepEqual(found, _refusals.map(([, obstacle]) => obstacle));
});

await test("an error that is none of the browser fails the check", async () => {
    await Assert.rejects(new BrowserFile(_name, HandleOf("granted", Refuse)).Check(), /only reads/);
});

await test("a file without a handle has changed when it can no longer be read, whatever the error", async context => {
    const source = new File(["first"], _name);
    const file = new BrowserFile(_name, source);
    Assert.equal(await file.Check(), null);
    context.mock.method(source, "slice", () => {
        throw new DOMException("", "NotFoundError");
    });
    Assert.equal(await file.Check(), "Changed");
    Assert.equal(await new BrowserFile(_name, source).Check(), "Missing");
});

await test("a file without a handle has changed when the browser gives other bytes at its end", async context => {
    const first = "a".repeat(5000);

    for (const changed of ["b".repeat(7000), "b".repeat(2000), `${"a".repeat(4999)}b`]) {
        const source = new File([first], _name);
        const file = new BrowserFile(_name, source);
        Assert.equal(await file.Check(), null);
        Assert.equal(await file.Check(), null);
        // Firefox finds the place by the old size, but reads the new bytes there.
        const slice = context.mock.method(source, "slice",
            (start = 0) => new Blob([changed]).slice(first.length + start, first.length));
        Assert.equal(await file.Check(), "Changed");
        Assert.equal(await file.Check(), "Changed");
        slice.mock.restore();
        Assert.equal(await file.Check(), null);
    }
});

await test("a folder is no file", async () => {
    const folder = new BrowserFile("Paks", null);
    Assert.equal(await folder.Check(), "Folder");
    await Assert.rejects(folder.Open(), /Paks is a folder/);
});