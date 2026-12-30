import type { Server } from "node:http";

/** The address of the open server on this machine. */
export function ServerAddress(server: Server): string {
    const place = server.address();

    if (place === null || typeof place === "string") {
        throw new Error("The server has no port.");
    }

    return `http://127.0.0.1:${String(place.port)}/`;
}