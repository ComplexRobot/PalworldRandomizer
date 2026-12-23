/** The headers that make a page cross-origin isolated, each with its value. */
const _isolationHeaders: readonly (readonly [string, string])[] = [
    ["Cross-Origin-Opener-Policy", "same-origin"],
    ["Cross-Origin-Embedder-Policy", "require-corp"],
    ["Cross-Origin-Resource-Policy", "same-origin"],
];

/** The global scope of the service worker. Throws when the script runs anywhere else. */
function ServiceWorkerScope(): ServiceWorkerGlobalScope {
    if (!(self instanceof ServiceWorkerGlobalScope)) {
        throw new Error("IsolationWorker.js runs only as a service worker.");
    }

    return self;
}

/** A copy of the response with the isolation headers, or the response itself when it is opaque. */
function WithIsolationHeaders(response: Response): Response {
    if (response.status === 0) {
        return response;
    }

    const headers = new Headers(response.headers);

    for (const [name, value] of _isolationHeaders) {
        headers.set(name, value);
    }

    return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}

/** Answers each request to the scope's origin from the network with the isolation headers. */
function AnswerFetch(event: FetchEvent, scope: ServiceWorkerGlobalScope): void {
    const request = event.request;

    if (new URL(request.url).origin !== scope.location.origin) {
        return;
    }

    if (request.cache === "only-if-cached" && request.mode !== "same-origin") {
        return;
    }

    event.respondWith(fetch(request).then(WithIsolationHeaders));
}

/** Takes control of open pages at once and adds the isolation headers to the responses of the scope's origin. */
function Listen(scope: ServiceWorkerGlobalScope): void {
    scope.addEventListener("install", event => {
        event.waitUntil(scope.skipWaiting());
    });
    scope.addEventListener("activate", event => {
        event.waitUntil(scope.clients.claim());
    });
    scope.addEventListener("fetch", event => {
        AnswerFetch(event, scope);
    });
}

Listen(ServiceWorkerScope());