/** The scripts of the app, among which the count of the open requests lies. */
interface IRequestScope {
    /** Sends a request to the app. */
    fetch: typeof fetch;

    /** The number of requests without a whole answer. */
    openRequests: number;
}

/** Counts the open requests of the page from now on. Runs among the scripts of the app. */
function CountRequests(scope: IRequestScope): void {
    const { fetch: send } = scope;
    scope.openRequests = 0;
    scope.fetch = (...request) => {
        scope.openRequests++;
        const answer = send(...request);

        /** Counts the request as answered, also when it failed. */
        const end = (): void => {
            scope.openRequests--;
        };
        answer.then(response => response.clone().arrayBuffer()).then(end, end);
        return answer;
    };
}

/** The script that counts the open requests of the page from now on, for the world of the app. */
export const CountScript = `(${CountRequests.toString()})(globalThis); return "";`;

/** The script that gives the number of the open requests. */
export const OpenScript = "return String(globalThis.openRequests);";