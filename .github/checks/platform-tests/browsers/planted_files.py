# The game files that the browser remembers for the app before it starts, so that a case starts as on a later visit of a
# user who chose both files. They are made-up files that pass the test of the app, in the private file system of the
# site, whose handles need no permission, and the database of the app holds them like the handles of files that a user
# chose. Safari stores no handle, so its database holds the files themselves, to which FILE_AS_HANDLE gives what the app
# uses of a handle. The settings of the app hold the version of the game, which the app saves once it loaded the files.
import base64
import json
import re
from pathlib import Path

from browsers.settings_key import SETTINGS_KEY
from desktop.kept_files import FILE_NAMES, MADE_UP_NAMES
from made_up_game_files import FILES, GAME_VERSION

# The path below the subpath of the page that has the browser remember the files and then goes to the app in its place.
# In a browser that cannot remember them, it goes there without them.
PLANT_PATH = "plant-files"

# The name of each file by the name under which the app keeps it.
PLANTED_FILES = FILE_NAMES

# What each file holds, by the name under which the app keeps it.
PLANTED_CONTENTS = {key: FILES[name]() for key, name in MADE_UP_NAMES.items()}
ENCODED_CONTENTS = {key: base64.b64encode(content).decode() for key, content in PLANTED_CONTENTS.items()}

# The settings of the app after a visit that loaded the files.
SETTINGS = json.dumps({"GameVersion": GAME_VERSION})

# The tag that lets the app read a file like one that the browser remembers by its handle.
FILE_AS_HANDLE = b"<script>File.prototype.getFile = function () { return Promise.resolve(this); };</script>"

# The script of the app that keeps the handles, whose constants name the database, its version and its part for them.
HANDLES_SCRIPT = Path("PalworldRandomizer.DomRenderer/Browser/KeptHandles.ts").read_text(encoding="utf-8")


# The value of the constant of the script, as the script writes it.
def constant(name: str, script: str = HANDLES_SCRIPT) -> str:
    return re.search(f"const {name} = (.+);", script)[1]


STORE = constant("_storeName")

# The names under which the database holds a file, in a page in which the app has started and so made the database.
KEPT_NAMES = f"""new Promise((resolve, reject) => {{
    const request = indexedDB.open({constant("_databaseName")});
    request.onerror = () => {{
        reject(request.error);
    }};
    request.onsuccess = () => {{
        const names = request.result.transaction({STORE}).objectStore({STORE}).getAllKeys();
        names.onerror = () => {{
            reject(names.error);
        }};
        names.onsuccess = () => {{
            resolve(names.result);
        }};
        request.result.close();
    }};
}})"""

# The page at PLANT_PATH.
PLANT_PAGE = f"""<!doctype html>
<html lang="en">
    <head>
        <title>Remembered files</title>
        <link rel="icon" href="data:,">
    </head>
    <body>
        <script type="module">
            const settled = (target, end) => new Promise((resolve, reject) => {{
                target.addEventListener(end, resolve);
                ["error", "abort"].forEach(type => target.addEventListener(type, () => {{
                    reject(target.error);
                }}));
            }});

            try {{
                localStorage[{json.dumps(SETTINGS_KEY)}] ??= {json.dumps(SETTINGS)};
                const folder = await navigator.storage.getDirectory();
                const names = {json.dumps(dict(PLANTED_FILES))};
                const contents = {json.dumps(ENCODED_CONTENTS)};
                const files = await Promise.all(Object.entries(names).map(async ([key, name]) => {{
                    const file = new File([Uint8Array.fromBase64(contents[key])], name);
                    const handle = await folder.getFileHandle(name, {{ create: true }});
                    const target = await handle.createWritable?.();
                    await target?.write(file);
                    await target?.close();
                    return [key, handle, file];
                }}));
                const request = indexedDB.open({constant("_databaseName")}, {constant("_databaseVersion")});
                request.addEventListener("upgradeneeded", () => {{
                    request.result.createObjectStore({STORE});
                }});
                await settled(request, "success");
                const transaction = request.result.transaction({STORE}, "readwrite");
                const store = transaction.objectStore({STORE});
                files.forEach(([key, handle, file]) => {{
                    try {{
                        store.put(handle, key);
                    }} catch {{
                        store.put(file, key);
                    }}
                }});
                await settled(transaction, "complete");
                request.result.close();
            }} catch (error) {{
                console.warn(`The browser remembers no file: ${{error}}`);
            }}

            location.replace("./");
        </script>
    </body>
</html>
""".encode()
