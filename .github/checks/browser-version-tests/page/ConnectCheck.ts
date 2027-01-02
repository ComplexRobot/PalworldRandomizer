/** Connects LoadCheck with the running .NET and the files in the input of AddPicker. Runs in the page. */
export async function ConnectCheck(): Promise<void> {
    const calls = await (window.StartedDotNet ?? Promise.reject(new Error(".NET does not run.")));
    const { promise: released, resolve: release } = Promise.withResolvers<undefined>();
    const picker = document.querySelector<HTMLInputElement>(`#${window.PageNames.Picker}`);

    // The app numbers its own requests from a low number on, and would take the states of one with the same number.
    const firstRequest = 1000;

    /** The picked file of the name. */
    function Picked(name: string): File {
        const file = [...picker?.files ?? []].find(one => one.name === name);

        if (file === undefined) {
            throw new Error(`Nobody picked ${name}.`);
        }

        return file;
    }

    /** The file as one that gives no byte before the release. */
    function Held(file: File): Pick<Blob, "size" | "slice"> {
        return {
            size: file.size,
            slice: (from, to) => Object.assign(new Blob(), {
                /** Gives the bytes after the release. */
                async arrayBuffer() {
                    window.LoadCheck.HeldReads++;
                    await released;
                    return file.slice(from, to).arrayBuffer();
                },
            } satisfies Partial<Blob>),
        };
    }

    window.LoadCheck = {
        Calls: calls,
        States: [],
        Loads: [],
        Handed: [],
        HeldReads: 0,
        LongestPause: 0,
        Release: release.bind(null, undefined),

        /** Hands .NET the files and keeps no hold on them. */
        Load(archive, mappings, isHeld) {
            const request = firstRequest + window.LoadCheck.Loads.length;
            const file = Picked(archive);
            const files = { Archive: isHeld ? Held(file) : file, Mappings: Picked(mappings) };
            window.LoadCheck.Handed.push(new WeakRef(files));
            window.LoadCheck.Loads.push(calls.Load(request, "", files));
            return request;
        },
    };
    await calls.Listen(text => {
        const state: unknown = JSON.parse(text);
        window.LoadCheck.States.push({ ...typeof state === "object" ? state : null });
    }, () => undefined);
}