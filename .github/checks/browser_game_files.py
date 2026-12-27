# The checks of the work of .NET on the game files that Setup cannot show, for browser_subpath.py: files that change or
# go away during the work, files that the browser holds back, the end of a request, many loadings, the memory and a
# database whose connection the browser ends. A script of the check calls .NET in the place of Setup, with the made-up
# files of made_up_game_files.py. A file input that the page does not show gives them to the script as files on the
# disk. browser_game_data.py checks the work through Setup.
import json
import os
import tempfile
from pathlib import Path

from browser_app import wait_for_start
from browser_chromium import TEMP
from browser_game_data import ICONS
from browsers.loaded_game_data import ICON_DATABASE
from browsers.start_limits import DOTNET_SECONDS
from made_up_game_files import GAME_VERSION, write_files

# The seconds to wait for the end of a loading. The limit only ends a hang.
LOAD_SECONDS = 60

# Run before every document: notes when Main of .NET has ended, before which nothing may call .NET. The runtime tells
# itself to the list that the page holds, or makes that list when it is missing.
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

# The milliseconds between two looks at the clock by the script of the check, and the time between two looks at which
# the check fails, because a page that stands still for a second no longer feels usable.
LOOK_MILLISECONDS = 5
TOO_LONG_MILLISECONDS = 1000

# What the script of the check holds: the calls of .NET, the states that .NET told since the last look, the file input,
# for each request its promise and a weak reference to the object with its files, and the longest time in milliseconds
# for which the page stood still. A held file gives no byte before release.
CHECK = "globalThis.browserCheckGameFiles"
CONNECT = f"""(async () => {{
    const runtime = getDotnetRuntime(0);
    const program = await runtime.getAssemblyExports(runtime.getConfig().mainAssemblyName);
    const gate = Promise.withResolvers();
    const picker = document.createElement('input');
    picker.type = 'file';
    picker.multiple = true;
    const check = {{
        calls: program.PalworldRandomizer.Browser.GameDataCalls,
        states: [],
        picker,
        loads: [],
        handed: [],
        longestPause: 0,
        release: gate.resolve,
        picked: name => [...picker.files].find(file => file.name === name),
        held: name => {{
            const file = check.picked(name);
            const slice = (from, to) => ({{
                arrayBuffer: async () => {{
                    await gate.promise;
                    return file.slice(from, to).arrayBuffer();
                }},
            }});
            return {{ size: file.size, slice }};
        }},
        load: (request, version, archive, mappings) => {{
            const files = {{ Archive: archive, Mappings: mappings }};
            const load = check.calls.Load(request, version, files);
            check.handed.push(new WeakRef(files));
            check.loads.push(load);
            return load;
        }},
    }};
    let last = performance.now();
    setInterval(() => {{
        const now = performance.now();
        check.longestPause = Math.max(check.longestPause, now - last);
        last = now;
    }}, {LOOK_MILLISECONDS});
    {CHECK} = check;
    await check.calls.Listen(text => {{
        check.states.push(JSON.parse(text));
    }});
}})()"""

# The states that .NET told since the last look. In place of the text of an error stands whether it has one.
STATES = f"""{CHECK}.states.map(state => 'Error' in state ? {{ ...state, Error: state.Error !== '' }} : state)"""
FORGET_STATES = f"{CHECK}.states.length = 0"

# Waits until .NET has let go of the files of every request.
LOADS_ENDED = f"Promise.all({CHECK}.loads).then(() => null)"

# How many of the objects with the files of a request are still in memory.
FILES_IN_MEMORY = f"{CHECK}.handed.filter(files => files.deref() !== undefined).length"

# The longest time in milliseconds for which the page stood still.
LONGEST_PAUSE = f"{CHECK}.longestPause"

# How many loadings follow each other in the check of the memory.
LOADINGS = 20

# Copies of files that pass. The check changes the first one after the page has read it, and removes the others.
CHANGED_ARCHIVE = "changed.pak"
REMOVED_ARCHIVE = "removed.pak"
REMOVED_MAPPINGS = "removed.usmap"
LATER_SECONDS = 10

# Opens a connection of the check to the database of the icons and notes when the browser has ended it. The browser ends
# every connection to a database whose data it clears, that of the app too.
CONNECTION_ENDED = "globalThis.browserCheckConnectionEnded === true"
WATCH_CONNECTION = f"""new Promise((resolve, reject) => {{
    const request = indexedDB.open('{ICON_DATABASE}');
    request.onerror = () => reject(request.error);
    request.onsuccess = () => {{
        request.result.onclose = () => {{
            globalThis.browserCheckConnectionEnded = true;
        }};
        resolve(null);
    }};
}})"""


# The state of a request with the further fields.
def state(kind, request, **fields):
    return {"Kind": kind, "Request": request, **fields}


# The states of a request whose files pass and load.
def loaded(request):
    return [state("Testing", request), state("Loading", request, GameVersion=GAME_VERSION),
        state("Ready", request, GameVersion=GAME_VERSION)]


# The states of a request at which a file does not pass, the last one with an error.
def refused(request, archive, mappings, version=GAME_VERSION):
    return [state("Testing", request),
        state("Refused", request, Archive=archive, Mappings=mappings, GameVersion=version, Error=True)]


# The expression that gives the picked file of the name, or the one that gives it as a held file.
def picked(name):
    return f"{CHECK}.picked({json.dumps(name)})"


# The expression that gives the picked file of the name as one that gives no byte before the release.
def held(name):
    return f"{CHECK}.held({json.dumps(name)})"


# Asks .NET to load the files that the expressions give.
def load(page, request, archive, mappings, version=""):
    page.value(f"{CHECK}.load({request}, {json.dumps(version)}, {archive}, {mappings}) && null")


# Checks under the name that .NET told exactly these states since the last look, and forgets them.
def check_states(page, results, name, expected):
    told = page.waits_for(STATES, expected, LOAD_SECONDS)
    results.check(name, told, f".NET told {page.described(STATES)}, expected {expected}")
    page.value(FORGET_STATES)


# Waits until .NET takes calls, connects the script of the check with it and picks the files of the folder.
def connect(page, folder):
    wait_for_start(page)
    page.wait_for(MAIN_ENDED, True, DOTNET_SECONDS)
    page.value(CONNECT)
    picker = page.send("Runtime.evaluate", {"expression": f"{CHECK}.picker"})["result"]["objectId"]
    page.send("DOM.setFileInputFiles", {"files": [str(path) for path in folder.iterdir()], "objectId": picker})


# A new folder with the made-up game files and the copies that a check changes or removes.
def game_files():
    folder = Path(tempfile.mkdtemp(dir=TEMP))
    write_files(folder)
    archive = (folder / "archive.pak").read_bytes()
    (folder / CHANGED_ARCHIVE).write_bytes(archive)
    (folder / REMOVED_ARCHIVE).write_bytes(archive)
    (folder / REMOVED_MAPPINGS).write_bytes((folder / "mappings.usmap").read_bytes())
    return folder


# Checks that a file that changed or went away after the page had loaded it is no longer opened.
def check_lost_files(page, results, folder):
    archive, mappings = picked("archive.pak"), picked("mappings.usmap")
    changed = folder / CHANGED_ARCHIVE
    load(page, 11, picked(CHANGED_ARCHIVE), mappings)
    check_states(page, results, "States before the archive changes", loaded(11))
    changed.write_bytes(changed.read_bytes() + b"later")
    later = changed.stat().st_mtime + LATER_SECONDS
    os.utime(changed, (later, later))
    load(page, 12, picked(CHANGED_ARCHIVE), mappings)
    check_states(page, results, "States of an archive that changed", refused(12, "Unopened", "NotTested", None))
    (folder / REMOVED_ARCHIVE).unlink()
    (folder / REMOVED_MAPPINGS).unlink()
    load(page, 13, picked(REMOVED_ARCHIVE), mappings)
    check_states(page, results, "States of an archive that is gone", refused(13, "Unopened", "NotTested", None))
    load(page, 14, archive, picked(REMOVED_MAPPINGS))
    check_states(page, results, "States of a mapping file that is gone", refused(14, "Passed", "Unopened"))


# Checks that a new request and Stop each end the work on the request before, also while the browser does not give the
# bytes that it waits for, and that no state of that request comes later, when the browser gives them.
def check_ended_requests(page, results):
    archive, mappings = picked("archive.pak"), picked("mappings.usmap")
    load(page, 21, held("archive.pak"), mappings)
    check_states(page, results, "State of a request that waits", [state("Testing", 21)])
    load(page, 22, archive, mappings)
    check_states(page, results, "States of a second request during the first", loaded(22))
    load(page, 23, held("archive.pak"), mappings)
    check_states(page, results, "State of a request before Stop", [state("Testing", 23)])
    page.value(f"{CHECK}.calls.Stop(23)")
    page.value(f"{CHECK}.release()")
    page.value(LOADS_ENDED)
    check_states(page, results, "No state after Stop", [])


# Checks that .NET loads the same files many times, that the page stays usable meanwhile, and that .NET holds no file of
# a request that has ended.
def check_repeated_loadings(page, results):
    archive, mappings = picked("archive.pak"), picked("mappings.usmap")

    ended = 0
    page.value(f"{LONGEST_PAUSE} = 0")

    for request in range(101, 101 + LOADINGS):
        load(page, request, archive, mappings, GAME_VERSION)
        ended += page.waits_for(STATES, loaded(request), LOAD_SECONDS)
        page.value(FORGET_STATES)

    results.check("Loadings one after the other", ended == LOADINGS, f"{ended} of {LOADINGS} loadings ended with Ready")
    pause = page.value(LONGEST_PAUSE)
    results.check("Page usable during the loadings", 0 < pause < TOO_LONG_MILLISECONDS,
        f"the page stood still for {pause:.0f} ms at most, expected less than {TOO_LONG_MILLISECONDS}")
    page.value(LOADS_ENDED)
    page.send("HeapProfiler.collectGarbage")
    held_files = page.value(FILES_IN_MEMORY)
    results.check("Files let go after each request", held_files == 0,
        f"{held_files} of {page.value(f'{CHECK}.handed.length')} requests still hold their files")


# Checks that the app opens the database again after the browser has ended the connection, so that the next loading puts
# the icons there. The app has used that connection in the loadings before.
def check_lost_connection(page, results):
    icons = [[name, kind, "PNG"] for name, kind, _ in page.value(f"{ICONS}(false)")]
    page.value(WATCH_CONNECTION)
    page.send("Storage.clearDataForOrigin", {"origin": page.value("location.origin"), "storageTypes": "indexeddb"})
    ended = page.waits_for(CONNECTION_ENDED, True)
    results.check("Connection ended by the browser", ended, f"the browser ended the connection of the check: {ended}")
    load(page, 201, picked("archive.pak"), picked("mappings.usmap"), GAME_VERSION)
    check_states(page, results, "States after a lost connection", loaded(201))
    kept = page.described(f"{ICONS}(false)")
    results.check("Icons in the database after a lost connection", len(icons) > 0 and kept == str(icons),
        f"the database holds {kept}, expected {icons}")


# Checks the work on the game files on a first visit, on which the page itself asks .NET for nothing.
def check_game_files(page, results):
    folder = game_files()
    connect(page, folder)
    check_lost_files(page, results, folder)
    check_ended_requests(page, results)
    check_repeated_loadings(page, results)
    check_lost_connection(page, results)
