/** The base of hexadecimal digits. */
const _hexadecimal = 16;

/** The data in memory that no other thread shares, which a hash requires. Copies only data in shared memory. */
function InOwnMemory(data: Uint8Array): Uint8Array<ArrayBuffer> {
    const { buffer, byteOffset, byteLength } = data;
    return buffer instanceof ArrayBuffer ? new Uint8Array(buffer, byteOffset, byteLength) : new Uint8Array(data);
}

/** The SHA-512 hash of the data, in lowercase hexadecimal digits. */
export async function HashOf(data: Uint8Array): Promise<string> {
    const hash = await crypto.subtle.digest("SHA-512", InOwnMemory(data));
    return Array.from(new Uint8Array(hash), byte => byte.toString(_hexadecimal).padStart(2, "0")).join("");
}