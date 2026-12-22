package main

import (
	"github.com/ebitengine/purego/objc"
	"github.com/wailsapp/wails/v3/pkg/application"
)

const extension = ""

// The mask that lets a view grow in both directions with the view that holds it.
const growsBothWays = 2 | 16

var background = application.NewRGB(18, 18, 18)

// splashView is the view of the splash as long as it covers the page.
var splashView objc.ID

// rectangle is an NSRect.
type rectangle struct{ left, top, width, height float64 }

func prepare(*application.Options, func()) {}

func class(name string) objc.ID {
	return objc.ID(objc.GetClass(name))
}

func call(target objc.ID, method string, arguments ...any) objc.ID {
	return target.Send(objc.RegisterName(method), arguments...)
}

// showSplash lays the splash over the web view and shows the window.
func showSplash(window application.Window, h *host) {
	application.InvokeSync(func() {
		// Wails sets no title on a frameless window.
		name := call(class("NSString"), "stringWithUTF8String:", title)
		call(objc.ID(window.NativeWindow()), "setTitle:", name)
	})
	if !fault("no-splash") {
		application.InvokeSync(func() {
			content := call(objc.ID(window.NativeWindow()), "contentView")
			data := call(class("NSData"), "dataWithBytes:length:", &splash[0], len(splash))
			picture := call(call(class("NSImage"), "alloc"), "initWithData:", data)
			splashView = call(call(class("NSImageView"), "imageViewWithImage:", picture), "retain")
			call(splashView, "setWantsLayer:", true)
			gray := call(class("NSColor"), "colorWithWhite:alpha:", 18.0/255, 1.0)
			call(call(splashView, "layer"), "setBackgroundColor:", call(gray, "CGColor"))
			call(splashView, "setFrame:", objc.Send[rectangle](content, objc.RegisterName("bounds")))
			call(splashView, "setAutoresizingMask:", growsBothWays)
			call(content, "addSubview:", splashView)
		})
	}
	window.Show()
	if !fault("no-splash") {
		endPhase("SplashDrawn")
	}
	h.startApp()
}

// removeSplash shows the page, which has drawn its whole UI below the splash, and gives it the keys.
func removeSplash(window application.Window) {
	application.InvokeSync(func() {
		call(splashView, "removeFromSuperview")
		native := objc.ID(window.NativeWindow())
		call(native, "makeFirstResponder:", call(native, "webView"))
	})
}

func showFatal(string) {}
