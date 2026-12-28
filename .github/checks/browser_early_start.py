# The check that .NET starts only once the page has every assembly, for browser_subpath.py: .NET starts no thread while
# the server holds back the last assembly, and it starts after that. Otherwise the page copies assemblies into the
# memory of .NET while a thread of .NET takes memory, and .NET can overwrite an assembly. It runs on a page of its own.
import os

from browser_app import starts_dotnet, wait_for_start
from browsers.start_limits import DOTNET_SECONDS

# Run before every document: counts the threads that the page starts. Emscripten posts a message to a worker for each,
# which names the function that the thread runs. .NET runs on the first of these threads.
STARTED_THREADS = "globalThis.browserCheckStartedThreads"
COUNT_STARTED_THREADS = f"""{{
    const {{ postMessage }} = Worker.prototype;
    {STARTED_THREADS} = 0;
    Worker.prototype.postMessage = function (message, ...options) {{
        if (message?.start_routine !== undefined) {{
            {STARTED_THREADS}++;
        }}

        postMessage.call(this, message, ...options);
    }};
}}"""

# The seconds in which a .NET that does not wait for the last assembly would start. It then needs no further file.
EARLY_SECONDS = 5


# Checks on the page, whose server holds back the last assembly until release_dotnet, that .NET starts no thread before
# that and runs after it. The threads must count then, because the first check proves nothing once an update of .NET
# starts them in another way. The page ran COUNT_STARTED_THREADS.
def check_early_start(server, page, results):
    wait_for_start(page)
    held = server.holds_dotnet(DOTNET_SECONDS)
    early = page.waits_for(f"{STARTED_THREADS} > 0", True, EARLY_SECONDS)
    assemblies = [os.path.basename(path) for path in server.paths if path.endswith(".wasm")]
    results.check("No start of .NET before its last assembly", held and not early,
        f"the server held back the last assembly: {held}, the newest file of WebAssembly that the page asked for is "
        f"{assemblies[-1:]}, and .NET started without it within {EARLY_SECONDS} seconds: {early}")
    server.release_dotnet()
    started = starts_dotnet(page)
    threads = page.value(STARTED_THREADS)
    results.check(".NET after its last assembly", started and threads > 0,
        f".NET started: {started}, and the page started {threads} threads, expected at least one")
