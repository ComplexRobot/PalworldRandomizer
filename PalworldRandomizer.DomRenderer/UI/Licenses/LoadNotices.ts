/** The address of the file with the licenses and notices, which the build makes. */
const _address = "Assets/Notices.txt";

/** Loads the licenses and notices of everything of others that the app ships. Fails when the file does not come. */
export async function LoadNotices(): Promise<string> {
    const response = await fetch(_address);

    if (!response.ok) {
        throw new Error(`The request for ${_address} got the status ${String(response.status)}.`);
    }

    return response.text();
}