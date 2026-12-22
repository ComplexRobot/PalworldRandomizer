/** The path, relative to the page, below which the app answers the queries of the renderer. */
const _askPath = "ask/";

/**
 * Makes the call that returns the app's decision on a query. The app answers a synchronous request for an address that
 * holds the query, so that the decision arrives before the handler of the key returns. The address also holds the
 * number of the query, so that no cache holds an answer for it.
 */
export function MakeAsk(): (message: string) => string {
    let lastNumber = 0;
    return message => {
        lastNumber++;
        const request = new XMLHttpRequest();
        request.open("GET", `${_askPath}${String(lastNumber)}?${encodeURIComponent(message)}`, false);
        request.send();
        return request.responseText;
    };
}