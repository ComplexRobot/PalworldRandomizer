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
    for (const told of ["Missing", "Folder", "Unopened", null]) {
        Assert.equal(await FaultFrom(told), told);
    }
});

await test("a reason that the host does not have is an error", async () => {
    for (const told of ["Gone", "NeedsPermission", "", 5, {}, undefined]) {
        await Assert.rejects(FaultFrom(told), TypeError);
    }
});