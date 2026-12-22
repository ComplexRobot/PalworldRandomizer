package main

import (
	"bytes"
	"embed"
	"io/fs"
	"net/http"
	"os"

	"github.com/wailsapp/wails/v3/pkg/application"
)

// The page and its files, which the publish puts there.
//
//go:embed all:Page
var files embed.FS

// bridge gives the page the calls of window.external, which its host script expects. It numbers the messages, because
// Wails hands each to a goroutine of its own, and hands Wails itself the drags and the place of the maximize button.
const bridge = `<script>{
    const port = window.chrome?.webview ?? window.webkit.messageHandlers.external;
    const sides = { Top: "n", Bottom: "s", Left: "w", Right: "e" };
    let count = 0;
    // The system keeps the end of a drag from the page, which would go on to select its text.
    const refuse = event => event.preventDefault();
    addEventListener("pointerdown", () => removeEventListener("selectstart", refuse, true), true);
    const markMaximizeButton = () => requestAnimationFrame(() => {
        const button = document.querySelector("[data-role=WindowButtons] > :nth-child(2)");
        const [left, top, right, bottom] = ["left", "top", "right", "bottom"]
            .map(side => Math.round(button.getBoundingClientRect()[side] * devicePixelRatio));
        const regions = [{ kind: "maximize", left, top, right, bottom }];
        port.postMessage("wails:non-client-region:" + JSON.stringify({ version: 1, regions }));
    });
    const external = {
        sendMessage(message) {
            if (message.startsWith("DragStart:")) {
                addEventListener("selectstart", refuse, true);
                const edge = message.split(",").slice(2).reverse().map(side => sides[side]).join("");
                port.postMessage(edge === "" ? "wails:drag" : "wails:resize:" + edge + "-resize");
            } else if (!message.startsWith("DragTo:")) {
                port.postMessage(performance.timeOrigin + ":" + count++ + ":" + message);
            }
            if (message.startsWith("Phase:UIShown") && document.querySelector("[data-role=WindowButtons]")) {
                markMaximizeButton();
                addEventListener("resize", markMaximizeButton);
            }
        },
        receiveMessage(callback) { external.apply = callback; },
    };
    Object.defineProperty(window, "external", { value: external });
}</script>`

// eventLog writes the pointer events of the page, for the search for a drag that does not start.
const eventLog = `<script>
    for (const kind of ["pointerdown", "pointerup", "pointercancel", "lostpointercapture"]) {
        addEventListener(kind, event => external.sendMessage(
            "Phase:Event_" + [kind, event.button, event.buttons].join("_") + " " + Date.now()), true);
    }
</script>`

// Faults for the checks of the trial: a key that the page acts on as a browser would, and edges that do not move.
const (
	keyFault = `<script>addEventListener("keydown", event => {
    if (event.ctrlKey && event.key === "f") document.documentElement.style.filter = "invert(1)";
});</script>`
	edgeFault = `<style>.resize-handle { display: none; }</style>`
)

// servePage answers the requests of the web view from the files in the executable, inside the process.
func servePage() http.Handler {
	page, err := fs.Sub(files, "Page")
	if err != nil {
		panic(err)
	}
	index, err := fs.ReadFile(page, "index.html")
	if other := os.Getenv("TRIAL_PAGE"); other != "" {
		index, err = os.ReadFile(other)
	}
	if err != nil {
		panic(err)
	}
	head := "<head>" + bridge
	if os.Getenv("TRIAL_EVENTS") != "" {
		head += eventLog
	}
	if fault("browser-keys") {
		head += keyFault
	}
	if fault("no-edges") {
		head += edgeFault
	}
	index = bytes.Replace(index, []byte("<head>"), []byte(head), 1)
	others := application.AssetFileServerFS(page)
	return http.HandlerFunc(func(writer http.ResponseWriter, request *http.Request) {
		if request.URL.Path != "/index.html" {
			others.ServeHTTP(writer, request)
			return
		}
		writer.Header().Set("Content-Type", "text/html; charset=utf-8")
		_, _ = writer.Write(index)
	})
}
