import { once } from "node:events";
import { createServer, type RequestListener } from "node:http";

/** A web server that only this machine reaches, on a port that the system chooses. */
export class LocalServer {
    /** The server. */
    private readonly _server;

    /** Creates the server, whose requests the listener answers. It serves nothing before Open. */
    public constructor(listener: RequestListener) {
        this._server = createServer(listener);
    }

    /** Starts to serve, and gives the address, which ends with a slash. Fails when the server cannot listen. */
    public async Open(): Promise<string> {
        this._server.listen(0, "127.0.0.1");
        await once(this._server, "listening");
        const place = this._server.address();

        if (place === null || typeof place === "string") {
            throw new Error(`The server has no port: ${String(place)}`);
        }

        return `http://127.0.0.1:${String(place.port)}/`;
    }

    /** Ends the server and each connection. */
    public Close(): void {
        this._server.close();
        this._server.closeAllConnections();
    }
}