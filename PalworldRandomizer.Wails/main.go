// Package main is the desktop host of Palworld Randomizer: it opens the window, draws the splash in it, shows the page
// from the executable and carries the messages between the page and the app's .NET process, which it starts.
package main

import (
	_ "embed"
	"errors"
	"fmt"
	"log"
	"net"
	"os"
	"runtime"
	"time"

	"github.com/wailsapp/wails/v3/pkg/application"
	"github.com/wailsapp/wails/v3/pkg/events"
)

const (
	title     = "Palworld Randomizer"
	isMac     = runtime.GOOS == "darwin"
	isWindows = runtime.GOOS == "windows"
)

// The icon and the name of the app on the color that the page has at first.
//
//go:embed Pictures/splash.png
var splash []byte

//go:embed Pictures/icon.png
var icon []byte

// fault tells whether the environment plants the fault for a check of the trial.
func fault(name string) bool {
	return os.Getenv("TRIAL_FAULT") == name
}

// endPhase writes the phase of the start as ended now, in milliseconds since 1970.
func endPhase(phase string) {
	fmt.Println("Phase", phase, time.Now().UnixMilli())
}

// reportError writes an error of Wails, and shows the user one that ends the app.
func reportError(err error) {
	fmt.Println("Error:", err)
	var fatal *application.FatalError
	if errors.As(err, &fatal) {
		showFatal(fatal.Error())
	}
}

// windowOptions describes the window. The app's own code shows it on Linux and macOS, once the splash covers it.
func windowOptions() application.WebviewWindowOptions {
	side := "Right"
	if isMac {
		side = "Left"
	}
	// The mode in which Wails lets Windows offer its snap layouts at a button that the page draws.
	snap := os.Getenv("TRIAL_SNAP") != ""
	// On macOS the system resizes the window by its edges, without the page.
	fixed := fault("no-snap") || isMac && fault("no-edges")
	return application.WebviewWindowOptions{
		Title: title, Width: 1000, Height: 700, MinWidth: 480, MinHeight: 360,
		Frameless: true, Hidden: !isWindows, DisableResize: fixed, DefaultContextMenuDisabled: true,
		URL: "/index.html?buttons=" + side, BackgroundColour: background,
		Windows: application.WindowsWindow{
			Theme: application.Dark, WebView2CompositionHosting: snap, NonClientRegionSupport: snap,
		},
	}
}

func main() {
	endPhase("MainStarted")
	if fault("open-port") {
		listener, _ := net.Listen("tcp", "127.0.0.1:0")
		defer listener.Close()
	}
	h := &host{waiting: map[int]string{}}
	options := application.Options{
		Name: title, Icon: icon, ErrorHandler: reportError, RawMessageHandler: h.receive, OnShutdown: h.close,
		Assets: application.AssetOptions{Handler: servePage()},
		Mac:    application.MacOptions{ApplicationShouldTerminateAfterLastWindowClosed: true},
	}
	prepare(&options, h.startApp)
	app := application.New(options)
	if isMac {
		// Through these commands macOS sends the editing keys to the page.
		menu := app.Menu.New()
		menu.AddSubmenu(title).AddRole(application.Hide).AddRole(application.Quit)
		menu.AddRole(application.EditMenu)
		app.Menu.Set(menu)
	}
	app.Event.OnApplicationEvent(events.Common.ApplicationStarted, func(*application.ApplicationEvent) {
		window := app.Window.NewWithOptions(windowOptions())
		endPhase("WebViewOpened")
		showSplash(window, h)
		// The GTK 3 build of Wails tells of no change between a maximized and a normal window, only of the new size.
		for _, event := range []events.WindowEventType{
			events.Common.WindowMaximise, events.Common.WindowUnMaximise, events.Common.WindowDidResize,
		} {
			window.OnWindowEvent(event, func(*application.WindowEvent) { h.tellMaximized(window.IsMaximised()) })
		}
	})
	if err := app.Run(); err != nil {
		log.Fatal(err)
	}
}
