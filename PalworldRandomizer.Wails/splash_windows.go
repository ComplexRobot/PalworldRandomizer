package main

import (
	"bytes"
	"image/png"
	"os"
	"path/filepath"
	"strings"
	"sync/atomic"
	"unsafe"

	"github.com/wailsapp/wails/v3/pkg/application"
	"github.com/wailsapp/wails/v3/pkg/w32"
	"golang.org/x/sys/windows/registry"
)

const extension = ".exe"

// The color of the splash's edge, transparent, so that the web view shows the splash below it until the page draws.
var background = application.NewRGBA(18, 18, 18, 0)

// covers tells whether the window paints the splash.
var covers atomic.Bool

// prepare makes the window of Wails draw the splash while Windows creates it, which is before Wails opens the web view.
func prepare(options *application.Options, startApp func()) {
	var window w32.HWND
	opening := false
	options.Windows.WebviewUserDataPath = filepath.Join(os.Getenv("LOCALAPPDATA"), "Palworld-Randomizer", "WebViewWails")
	if !hasWebView() {
		showFatal("")
		os.Exit(1)
	}
	options.Windows.WndProcInterceptor = func(target uintptr, message uint32, first, second uintptr) (uintptr, bool) {
		if message == w32.WM_CREATE && w32.GetWindowText(target) == title && !fault("no-splash") {
			window, opening = target, true
			covers.Store(true)
			w32.CenterWindow(window)
			w32.SetWindowPos(window, 0, 0, 0, 0, 0, w32.SWP_NOMOVE|w32.SWP_NOSIZE|w32.SWP_NOZORDER|w32.SWP_FRAMECHANGED)
			_ = w32.ExtendFrameIntoClientArea(window, true)
			w32.ShowWindow(window, w32.SW_SHOW)
			w32.UpdateWindow(window)
			opening = false
			endPhase("SplashDrawn")
			if os.Getenv("TRIAL_LATE_APP") == "" {
				go startApp()
			}
		}
		if target != window || !covers.Load() {
			return 0, false
		}
		switch message {
		case w32.WM_NCCALCSIZE:
			// The whole window is its content, as Wails has it for a frameless window from a later moment on.
			return 0, opening && first != 0
		case w32.WM_ERASEBKGND:
			return 1, true
		case w32.WM_PAINT:
			paintSplash(window)
			return 0, true
		}
		return 0, false
	}
}

// hasWebView tells whether the WebView2 Runtime is installed, for all users or for this one. Wails ends without a message
// when it is not.
func hasWebView() bool {
	if strings.HasPrefix(os.Getenv("TRIAL_FAULT"), "no-webview2") {
		return false
	}
	const client = `Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}`
	for path, root := range map[string]registry.Key{
		`SOFTWARE\WOW6432Node\` + client: registry.LOCAL_MACHINE, `Software\` + client: registry.CURRENT_USER,
	} {
		if key, err := registry.OpenKey(root, path, registry.QUERY_VALUE); err == nil {
			version, _, _ := key.GetStringValue("pv")
			_ = key.Close()
			if version != "" && version != "0.0.0.0" {
				return true
			}
		}
	}
	return false
}

// paintSplash fills the window with the color of the picture's edge and copies the picture into its middle, enlarged by
// the scale of the screen in whole steps.
func paintSplash(window w32.HWND) {
	picture, err := png.Decode(bytes.NewReader(splash))
	if err != nil {
		panic(err)
	}
	scale := max(1, (int(w32.GetDpiForWindow(window))+48)/96)
	width, height := picture.Bounds().Dx()*scale, picture.Bounds().Dy()*scale
	pixels := make([]byte, 0, 4*width*height)
	for y := range height {
		for x := range width {
			red, green, blue, _ := picture.At(x/scale, y/scale).RGBA()
			pixels = append(pixels, byte(blue>>8), byte(green>>8), byte(red>>8), 0)
		}
	}
	var paint w32.PAINTSTRUCT
	context := w32.BeginPaint(window, &paint)
	defer w32.EndPaint(window, &paint)
	area := w32.GetClientRect(window)
	brush := w32.CreateSolidBrush(w32.COLORREF(18 | 18<<8 | 18<<16))
	defer w32.DeleteObject(w32.HGDIOBJ(brush))
	w32.FillRect(context, area, brush)
	// A negative height puts the first row at the top.
	info := w32.BITMAPINFO{BmiHeader: w32.BITMAPINFOHEADER{
		BiWidth: int32(width), BiHeight: -int32(height), BiPlanes: 1, BiBitCount: 32,
	}}
	info.BmiHeader.BiSize = uint32(unsafe.Sizeof(info.BmiHeader))
	left, top := (int(area.Right)-width)/2, (int(area.Bottom)-height)/2
	w32.SetDIBitsToDevice(context, left, top, width, height, 0, 0, 0, uint(height), pixels, &info, 0)
}

// showSplash does nothing, because the window drew the splash when it opened.
func showSplash(application.Window, *host) {}

// removeSplash stops drawing the splash, which the page covers by now, and gives the page the keys.
func removeSplash(window application.Window) {
	covers.Store(false)
	window.Focus()
}

// showFatal tells the user why the app ends.
func showFatal(text string) {
	if fault("no-webview2-silent") {
		return
	}
	w32.MessageBox(0, strings.TrimSpace(text+"\n\nPalworld Randomizer needs the Microsoft Edge WebView2 Runtime, which "+
		"https://developer.microsoft.com/microsoft-edge/webview2/ offers."), title, w32.MB_ICONERROR)
}
