/** Refuses the memory of .NET with the message of Chromium. */
export function RefuseMemoryLikeChromium(): void {
    WebAssembly.Memory = new Proxy(WebAssembly.Memory, {
        /** Refuses the memory. */
        construct() {
            throw new RangeError("WebAssembly.Memory(): could not allocate memory");
        },
    });
}

/** Refuses the memory of .NET with the message of Safari, which .NET replaces by its own. */
export function RefuseMemoryLikeSafari(): void {
    WebAssembly.Memory = new Proxy(WebAssembly.Memory, {
        /** Refuses the memory. */
        construct() {
            throw new RangeError("Out of memory");
        },
    });
}