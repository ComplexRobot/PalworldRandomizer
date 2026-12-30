/**
 * Counts the open requests of the page from now on, in an attribute of its root, until LeaveScript puts a word there.
 * Then no request goes out any more. Runs among the scripts of the app, which send each request with fetch.
 */
function CountRequests(): void {
    const { fetch: send } = globalThis;
    const { dataset } = document.documentElement;
    let count = 0;

    /** Changes the count. */
    function Add(change: number): void {
        count += change;
        dataset.openRequests = String(count);
    }

    /** Sends the request, and counts it until its whole answer is there or it failed. */
    function Send(...request: Parameters<typeof fetch>): Promise<Response> {
        if (dataset.openRequests !== String(count)) {
            return new Promise(() => null);
        }

        /** Counts the request as answered. */
        function End(): void {
            Add(-1);
        }

        Add(1);
        const answer = send(...request);
        answer.then(response => response.clone().arrayBuffer()).then(End, End);
        return answer;
    }

    Add(0);
    globalThis.fetch = Send;
}

/** The script that counts the open requests of the page from now on, for the world of the app. */
export const CountScript = `(${CountRequests.toString()})(); return "";`;

/** The script that lets no request out from now on and gives "true", or "false" while one is open. */
export const LeaveScript = `const { dataset } = document.documentElement;
    const isQuiet = dataset.openRequests === "0";
    dataset.openRequests = isQuiet ? "leaving" : dataset.openRequests;
    return String(isQuiet);`;