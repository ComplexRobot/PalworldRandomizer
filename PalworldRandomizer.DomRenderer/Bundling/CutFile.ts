import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";

/** The length of a piece in bytes. */
const _pieceLength = 4 * 1024 * 1024;

/** Fills the folder of the first argument with the pieces of the file of the second one, from Program0.bin on. */
async function CutFile(): Promise<void> {
    const [folder = "", file = ""] = process.argv.slice(2);
    const content = await readFile(file);
    const indexes = [...Array.from({ length: Math.ceil(content.length / _pieceLength) }).keys()];
    await mkdir(folder, { recursive: true });
    await Promise.all(indexes.map(index => writeFile(join(folder, `Program${String(index)}.bin`),
        content.subarray(index * _pieceLength, (index + 1) * _pieceLength))));
}

await CutFile();