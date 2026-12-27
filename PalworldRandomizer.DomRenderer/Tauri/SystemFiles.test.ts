import Assert from "node:assert/strict";
import { test } from "node:test";
import { mockIPC } from "@tauri-apps/api/mocks";
import { SystemFiles } from "./SystemFiles.ts";

/** Has the host tell this of each file, and returns what the page makes of it. */
function FaultFrom(told: unknown): ReturnType<SystemFiles["FindFault"]> {
    // Tauri looks for its functions in the window of the page, which Node.js lacks.
    Object.defineProperty(globalThis, "window", { value: globalThis });
    mockIPC(() => told);
    return new SystemFiles().FindFault("/games/Pal-Windows.pak");
}

await test("the page takes each reason of the host, and none for a file that opens", async () => {
    for (const told of ["Missing", "Folder", null]) {
        Assert.equal(await FaultFrom(told), told);
    }
});

await test("a reason that the host does not have is an error", async () => {
    for (const told of ["Gone", "Unopened", "NeedsPermission", "", 5, {}, undefined]) {
        await Assert.rejects(FaultFrom(told), TypeError);
    }
});

await test("the error of the system for a file that the app may not read reaches the page", async () => {
    const text = "The app cannot read /games/Pal-Windows.pak: Permission denied (os error 13)";
    Object.defineProperty(globalThis, "window", { value: globalThis });
    mockIPC(() => Promise.reject(new Error(text)));
    await Assert.rejects(new SystemFiles().FindFault("/games/Pal-Windows.pak"), { message: text });
});