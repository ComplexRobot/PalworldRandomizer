/** Holds back the database of the icons, for which .NET waits during a loading, until IconGate.Open. */
export function HoldIcons(): void {
    const { promise: opened, resolve } = Promise.withResolvers<undefined>();
    window.IconGate = {
        IsHeld: false,

        /** Gives .NET the database. */
        Open() {
            resolve(undefined);
        },
    };
    const { prototype } = IDBFactory;
    window.Wrap<"open", Parameters<IDBFactory["open"]>, IDBOpenDBRequest>(prototype, "open", (open, given) => {
        const request = open(...given);

        if (given[0] === window.PageNames.IconDatabase) {
            request.addEventListener("success", event => {
                if (!window.IconGate.IsHeld) {
                    event.stopImmediatePropagation();
                    window.IconGate.IsHeld = true;
                    opened.then(() => request.dispatchEvent(new Event("success"))).catch(reportError);
                }
            });
        }

        return request;
    });
}