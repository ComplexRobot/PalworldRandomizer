# The tag with which the page of a reporting_server tells the names of the icons in its database, once Setup says that
# the game data is loaded. The page only looks into a database that the app made, because a look into a missing one
# would make it without the part for the icons. The report has the number 0 of the load 0, which puts it before every
# report of the report script, so that it takes no part in the order of those.
import json

from browsers.loaded_game_data import ICON_DATABASE, ICON_PART, ready
from browsers.report_kind import ReportKind
from browsers.reporting_handler import REPORT_ADDRESS

ICONS_TAG = f"""<script type="module">
    const settled = request => new Promise((resolve, reject) => {{
        request.onsuccess = () => {{
            resolve(request.result);
        }};
        request.onerror = () => {{
            reject(request.error);
        }};
    }});

    const readNames = async () => {{
        const databases = await indexedDB.databases();

        if (!databases.some(database => database.name === {json.dumps(ICON_DATABASE)})) {{
            return [];
        }}

        const database = await settled(indexedDB.open({json.dumps(ICON_DATABASE)}));
        const icons = database.transaction({json.dumps(ICON_PART)}).objectStore({json.dumps(ICON_PART)});
        const names = await settled(icons.getAllKeys());
        database.close();
        return names;
    }};

    const tell = async () => {{
        const report = {{ Load: 0, Sequence: 0, Kind: {json.dumps(ReportKind.ICONS.value)}, Names: await readNames() }};
        await fetch({json.dumps(REPORT_ADDRESS)}, {{ method: "report", body: JSON.stringify(report) }});
    }};

    const watch = new MutationObserver(() => {{
        const boxes = [...document.querySelectorAll(".files-status")];

        if (boxes.some(box => box.textContent.includes({json.dumps(ready())}))) {{
            watch.disconnect();
            tell().catch(reportError);
        }}
    }});
    watch.observe(document, {{ subtree: true, childList: true, characterData: true }});
</script>""".encode()
