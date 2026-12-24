/** The base of hexadecimal digits. */
const _hexadecimal = 16;

/** The SHA-512 hash of the data, in lowercase hexadecimal digits. */
export async function HashOf(data: Uint8Array): Promise<string> {
    const hash = await crypto.subtle.digest("SHA-512", new Uint8Array(data));
    return Array.from(new Uint8Array(hash), byte => byte.toString(_hexadecimal).padStart(2, "0")).join("");
}