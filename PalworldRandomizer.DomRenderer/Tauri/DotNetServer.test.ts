import Assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { EventEmitter, once } from "node:events";
import { test } from "node:test";
import { createTarGzip } from "nanotar";
import { DotNetServer } from "./DotNetServer.ts";
import type { FetchFile } from "./FetchFile.js";
import type { IArchiveTask } from "./IArchiveTask.js";
import type { IDotNetFile } from "./IDotNetFile.js";
import { LoadFile, LongestSilence } from "./LoadFile.ts";
import { FilesIn, UnpackArchive } from "./UnpackArchive.ts";

/** The folder of Microsoft's server that holds what the tests ask for. */
const _server = "https://builds.dotnet.microsoft.com/dotnet";

/** The address of Microsoft's list of releases. */
const _listAddress = `${_server}/release-metadata/11.0/releases.json`;

/** The address of the archive in the list of the tests. */
const _archiveAddress = `${_server}/Runtime/11.0.2/dotnet-runtime-11.0.2-linux-x64.tar.gz`;

/** The runtime identifier in the list of the tests. */
const _runtimeId = "linux-x64";

/** An archive as Microsoft packs them, with folders of their own and names that start with a dot. */
async function Archive(): Promise<Uint8Array<ArrayBuffer>> {
    const archive = await createTarGzip([
        { name: "./host/" },
        { name: "./dotnet", data: "launcher" },
        { name: "./shared/11.0.2/.version", data: "11.0.2" },
    ]);
    return new Uint8Array(archive);
}

/** The entry of an archive for the system in a list of releases. */
function Entry(runtimeId: string, address: string, hash: string): string {
    return `{ "name": "dotnet-runtime-${runtimeId}.tar.gz", "url": "${address}", "hash": "${hash}" }`;
}

/** The text of a list of releases whose newest runtime is the archive, with uppercase digits in its hash. */
function List(archive: Uint8Array): string {
    const hash = createHash("sha512").update(archive).digest("hex").toUpperCase();
    const older = Entry(_runtimeId, `${_server}/older.tar.gz`, hash);
    const newest = [Entry("win-x64", `${_server}/other.tar.gz`, hash), Entry(_runtimeId, _archiveAddress, hash)];
    return `{ "latest-runtime": "11.0.2", "releases": [{ "runtime": null },
        { "runtime": { "version": "11.0.1", "files": [${older}] } },
        { "runtime": { "version": "11.0.2", "files": [${newest.join(", ")}] } }] }`;
}

/** A server that answers with the list and, for the address of the archive, with what archive makes. */
function Server(list: string, archive: () => Response): FetchFile {
    return address => {
        Assert.ok([_listAddress, _archiveAddress].includes(address), address);
        return Promise.resolve(address === _listAddress ? new Response(list) : archive());
    };
}

/** An answer with the first bytes of the archive, after which the connection breaks. */
function CutOff(archive: Uint8Array<ArrayBuffer>): Response {
    return new Response(new ReadableStream<Uint8Array<ArrayBuffer>>({
        /** Sends the first bytes. */
        start(controller) {
            controller.enqueue(archive.slice(0, 10));
        },

        /** Breaks the connection. */
        pull(controller) {
            controller.error(new Error("error decoding response body"));
        },
    }));
}

/** Fails as Tauri's plugin does without a connection. */
function RefuseConnection(): Promise<Response> {
    return Promise.reject(new Error("error sending request"));
}

/** Answers with nothing until the caller gives up. */
async function StaySilent(...request: Parameters<FetchFile>): Promise<Response> {
    const [, { signal }] = request;
    Assert.ok(signal);
    await once(signal, "abort");
    throw new Error("Request cancelled");
}

/** Unpacks the archive as the worker does, whose answer reaches the page as a copy. */
async function Unpack(task: IArchiveTask): Promise<readonly IDotNetFile[]> {
    return FilesIn(structuredClone(await UnpackArchive(task)));
}

/** Loads the newest patch for the system from the server, and tells the part that arrived. */
async function Download(fetchFile: FetchFile, runtimeId = _runtimeId,
    progressed: (percent: number | null) => void = () => undefined): Promise<readonly IDotNetFile[]> {
    const server = new DotNetServer(fetchFile, Unpack, runtimeId);
    return server.Load(await server.Newest(), progressed);
}

await test("the files of the newest patch arrive with their paths, and the progress ends at the whole", async () => {
    const archive = await Archive();
    const progress: (number | null)[] = [];
    const answer = new Response(archive, { headers: { "content-length": String(archive.byteLength) } });
    const files = await Download(Server(List(archive), () => answer), _runtimeId, percent => {
        progress.push(percent);
    });
    Assert.deepEqual(files.map(file => [file.Path, new TextDecoder().decode(file.Data)]),
        [["dotnet", "launcher"], ["shared/11.0.2/.version", "11.0.2"]]);
    Assert.deepEqual(progress.slice(-2), [100, null]);
});

await test("an archive with another hash than the published one is refused", async () => {
    const archive = await Archive();
    const list = List(archive.slice(1));
    await Assert.rejects(Download(Server(list, () => new Response(archive))), { Reason: "WrongHash" });
});

await test("a server that is not reached and a connection that breaks count as no connection", async () => {
    const archive = await Archive();
    await Assert.rejects(Download(RefuseConnection), { Reason: "NoConnection" });
    await Assert.rejects(Download(Server(List(archive), () => CutOff(archive))), { Reason: "NoConnection" });
});

await test("a server that falls silent counts as no connection after a while", async context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const download = Assert.rejects(Download(StaySilent), {
        Reason: "NoConnection",
        message: `.NET could not be installed (NoConnection): ${_listAddress} sent nothing for 30 seconds`,
    });
    context.mock.timers.tick(LongestSilence);
    await download;
});

await test("a slow download goes on while data arrives, and breaks off once none does for a while", async context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const { readable: arriving, writable } = new TransformStream<Uint8Array<ArrayBuffer>, Uint8Array<ArrayBuffer>>();
    const server = writable.getWriter();
    const arrivals = new EventEmitter();
    let arrived = 0;
    const download = Assert.rejects(LoadFile((...request) => {
        const [, { signal }] = request;
        Assert.ok(signal);
        return Promise.resolve(new Response(arriving.pipeThrough(new TransformStream(), { signal })));
    }, _archiveAddress, () => {
        arrived++;
        arrivals.emit("piece");
    }), { Reason: "NoConnection" });
    const pause = LongestSilence * 2 / 3;
    const pieces = ["one", "two", "three", "four"];

    for (const piece of pieces) {
        const arrival = once(arrivals, "piece");
        await Promise.race([download, Promise.all([server.write(new TextEncoder().encode(piece)), arrival])]);
        context.mock.timers.tick(pause);
    }

    Assert.equal(arrived, pieces.length);
    context.mock.timers.tick(LongestSilence - pause);
    await download;
});

await test("an archive with the published hash that cannot be unpacked is a bad answer", async () => {
    const archive = new TextEncoder().encode("planted");
    await Assert.rejects(Download(Server(List(archive), () => new Response(archive))), { Reason: "BadAnswer" });
});

await test("an answer with an error, one that is no list and a list without the system are bad answers", async () => {
    const archive = await Archive();
    const refusing = Server(List(archive), () => new Response("Busy", { status: 503 }));
    await Assert.rejects(Download(refusing), { Reason: "BadAnswer" });
    await Assert.rejects(Download(Server("<html>", () => new Response(archive))), { Reason: "BadAnswer" });
    await Assert.rejects(Download(Server("{}", () => new Response(archive))), { Reason: "BadAnswer" });
    const other = Download(Server(List(archive), () => new Response(archive)), "osx-arm64");
    await Assert.rejects(other, { Reason: "BadAnswer" });
});