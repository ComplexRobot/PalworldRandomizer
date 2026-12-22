package main

/*
#cgo gtk3 pkg-config: gtk+-3.0
#cgo !gtk3 pkg-config: gtk4
#include <stdlib.h>
void cover(void *window, const char *title, const void *picture, int size);
void uncover(void);
*/
import "C"

import (
	"os"
	"unsafe"

	"github.com/wailsapp/wails/v3/pkg/application"
)

const extension = ""

var background = application.NewRGB(18, 18, 18)

// reopenPage opens the page again in the window, whose web process ended.
var reopenPage func()

func prepare(*application.Options, func()) {
	if os.Getenv("TRIAL_SANDBOX") == "off" {
		_ = os.Setenv("WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS", "1")
	}
}

// showSplash lays the splash over the web view and shows the window.
func showSplash(window application.Window, h *host) {
	reopenPage = func() { window.SetURL(windowOptions().URL) }
	name := C.CString(title)
	defer C.free(unsafe.Pointer(name))
	application.InvokeSync(func() {
		picture := C.CBytes(splash)
		if fault("no-splash") {
			picture = nil
		}
		C.cover(window.NativeWindow(), name, picture, C.int(len(splash)))
	})
	window.Show()
	window.Center()
	if !fault("no-splash") {
		endPhase("SplashDrawn")
	}
	h.startApp()
}

// removeSplash shows the page, which has drawn its whole UI below the splash, and gives it the keys.
func removeSplash(application.Window) {
	application.InvokeSync(func() { C.uncover() })
}

//export webProcessEnded
func webProcessEnded() {
	go reopenPage()
}

func showFatal(string) {}
