# The script that notes when Main of .NET has ended, which browser_subpath.py runs before every document of each case.

# Whether Main of .NET has ended, before which nothing may call .NET, and what notes that. The runtime tells itself to
# the list that the page holds, or makes that list when it is missing.
MAIN_ENDED = "globalThis.browserCheckMainEnded === true"
RECORD_MAIN = """{
    const runtimes = [];
    const list = {
        getRuntime: number => runtimes[number],
        registerRuntime: runtime => {
            const runMain = runtime.runMain;
            runtime.runtimeId = runtimes.push(runtime) - 1;
            runtime.getConfig().runtimeId = runtime.runtimeId;
            runtime.runMain = async () => {
                const code = await runMain();
                globalThis.browserCheckMainEnded = true;
                return code;
            };
            return runtime.runtimeId;
        },
    };
    globalThis.getDotnetRuntime = Object.assign(list.getRuntime, { __list: list });
}
"""
