package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"strings"
	"sync"

	"github.com/wailsapp/wails/v3/pkg/application"
)

// host carries the messages between the page and the app's .NET process.
type host struct {
	mutex sync.Mutex
	// page names the open page, whose message with the number next is the next to take. waiting holds later ones.
	page    string
	next    int
	waiting map[int]string
	app     *appProcess
	// maximized is the state of the window that the app knows.
	maximized bool
}

// startApp starts the app's .NET process unless it runs.
func (h *host) startApp() {
	h.mutex.Lock()
	defer h.mutex.Unlock()
	h.ensureApp()
}

func (h *host) ensureApp() {
	if h.app != nil {
		return
	}
	app, err := startProcess()
	if err != nil {
		showFatal(err.Error())
		panic(err)
	}
	endPhase("AppProcessStarted")
	h.app = app
}

// receive takes a message of the page, "<page>:<number>:<message>", once it took all those before it.
func (h *host) receive(window application.Window, text string, _ *application.OriginInfo) {
	parts := strings.SplitN(text, ":", 3)
	number, err := strconv.Atoi(parts[1])
	if err != nil {
		panic(err)
	}
	h.mutex.Lock()
	defer h.mutex.Unlock()
	if parts[0] != h.page {
		h.openPage(parts[0])
	}
	h.ensureApp()
	h.waiting[number] = parts[2]
	if number != h.next {
		fmt.Println("Message", number, "came before message", h.next)
	}
	for message, came := h.waiting[h.next]; came; message, came = h.waiting[h.next] {
		delete(h.waiting, h.next)
		h.next++
		h.take(window, message)
	}
}

// openPage prepares for the messages of a new page. A second page opens when the web process died, and gets a new app
// process, because the first one does not draw its window again.
func (h *host) openPage(page string) {
	if h.page != "" {
		if !fault("silent-ends") {
			fmt.Println("Ended web view process: the page opened again")
		}
		h.app.close()
		h.app, h.maximized = nil, false
	}
	h.page, h.next = page, 0
	clear(h.waiting)
}

// take does what a message of the page's host script asks for, which starts with the tag of its kind and a colon.
func (h *host) take(window application.Window, message string) {
	kind, text, _ := strings.Cut(message, ":")
	switch kind {
	case "Ready":
		// Lets the calls of ExecJS go to the page, which does not load Wails's own script.
		window.HandleMessage("wails:runtime:ready")
		go carry(h.app, window)
	case "Report", "Error":
		h.app.send(kind, text)
	case "Phase":
		fmt.Println("Phase", text)
		if strings.HasPrefix(text, "UIShown ") {
			removeSplash(window)
			endPhase("Revealed")
		}
	}
}

// carry does what the frames of the app ask for, until the app ends.
func carry(app *appProcess, window application.Window) {
	for {
		frame, err := app.read()
		if err != nil {
			break
		}
		switch frame.Kind {
		case "Update":
			text, _ := json.Marshal(frame.Text)
			window.ExecJS("external.apply(" + string(text) + ")")
		case "Minimize":
			window.Minimise()
		case "Maximize":
			window.Maximise()
		case "Restore":
			window.UnMaximise()
		case "Close":
			window.Close()
		default:
			panic("The app sent a frame of the unknown kind " + frame.Kind)
		}
	}
	if !app.closing.Load() && !fault("silent-ends") {
		fmt.Println("Ended app process")
		os.Exit(1)
	}
}

// tellMaximized tells the app of a change between a maximized and a normal window.
func (h *host) tellMaximized(maximized bool) {
	h.mutex.Lock()
	defer h.mutex.Unlock()
	if h.app != nil && maximized != h.maximized {
		h.maximized = maximized
		h.app.send("Maximized", strconv.FormatBool(maximized))
	}
}

// close ends the app's process with the host.
func (h *host) close() {
	h.mutex.Lock()
	defer h.mutex.Unlock()
	if h.app != nil {
		h.app.close()
	}
}
