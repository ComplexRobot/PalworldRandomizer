# The check of a start in which the load message of the page would reach the workers of .NET late, for
# browser_subpath.py: .NET starts, neither an entry in the error log nor a toast comes, and Host.ts kept the load
# message from each worker. It runs on a page of its own.
import re
from pathlib import Path

from browser_app import ERROR_LOG, TOASTS, starts_dotnet, wait_for_start

# The number of workers that .NET loads before the app runs, which the script that starts .NET names.
HOST_SOURCE = Path("PalworldRandomizer.DomRenderer/Browser/Host.ts")
WORKER_COUNT = int(re.search(r"_threadPoolSize = (\d+)", HOST_SOURCE.read_text(encoding="utf-8"))[1])

# Run before every document: holds back each load message of Emscripten that the page posts to a worker, which is a
# message with the module of .NET. Host.ts gives a worker a postMessage of its own while .NET loads it. For each time,
# the script lists the messages that this postMessage got, each as whether it is a load message.
HELD_MESSAGES = "globalThis.browserCheckHeldMessages"
KEPT_MESSAGES = "globalThis.browserCheckKeptMessages"
HOLD_LOAD_MESSAGES = f"""{{
    const {{ postMessage }} = Worker.prototype;
    const isLoadMessage = message => message?.wasmModule instanceof WebAssembly.Module;
    {HELD_MESSAGES} = [];
    {KEPT_MESSAGES} = [];

    function post(message, ...options) {{
        const send = () => postMessage.call(this, message, ...options);

        if (isLoadMessage(message)) {{
            {HELD_MESSAGES}.push(send);
        }} else {{
            send();
        }}
    }}

    Object.defineProperty(Worker.prototype, "postMessage", {{
        get: () => post,
        set(ownPost) {{
            const kept = [];
            {KEPT_MESSAGES}.push(kept);
            Object.defineProperty(this, "postMessage", {{
                configurable: true,
                value(message, ...options) {{
                    kept.push(isLoadMessage(message));
                    ownPost.call(this, message, ...options);
                }},
            }});
        }},
    }});
}}"""

# Sends the messages that were held back, and gives how many they are.
SEND_HELD_MESSAGES = f"{HELD_MESSAGES}.map(send => send()).length"

# The seconds in which the toast about an error of a worker would come. The workers have loaded before that.
ERROR_SECONDS = 5


# Checks that .NET starts and that no error comes, even after the workers get the messages that were held back. The page
# ran HOLD_LOAD_MESSAGES.
def check_late_load(page, results):
    wait_for_start(page)
    started = starts_dotnet(page)
    sent = page.value(SEND_HELD_MESSAGES)
    failed = page.waits_for(f"{TOASTS}.length > 0", True, ERROR_SECONDS)
    logged = page.value(ERROR_LOG)
    results.check(".NET with a late load message", started and not failed and logged is None,
        f".NET started: {started}, the page posted {sent} load messages late, the toasts are {page.described(TOASTS)}, "
        f"and the error log holds {logged!r}")
    check_kept(page.value(KEPT_MESSAGES), results)


# Checks that Host.ts kept one load message and nothing else from each worker, by the list of KEPT_MESSAGES. Without
# this, the check would pass when an update of .NET posts the message in another way, which Host.ts does not stop.
def check_kept(kept, results):
    results.check("Load messages kept from the workers",
        len(kept) >= WORKER_COUNT and all(messages == [True] for messages in kept),
        f"Host.ts kept one load message and nothing else from {kept.count([True])} of the {len(kept)} workers that it "
        f"handled, and .NET loads at least {WORKER_COUNT}")
