//! What happens when the system loads the library into the app. With PROBE_BEHIND, the app stays behind the windows of
//! others and never takes the keys.

use crate::Mac::Probe::{Probe, World};
use block2::RcBlock;
use objc2::ffi::imp_implementationWithBlock;
use objc2::rc::Retained;
use objc2::runtime::{AnyClass, AnyObject, Bool, Imp, Sel};
use objc2::{ClassType as _, MainThreadOnly as _, sel};
use objc2_app_kit::{NSApplication, NSWindow};
use objc2_core_foundation::CGRect;
use objc2_foundation::NSString;
use objc2_web_kit::{WKUserScript, WKUserScriptInjectionTime, WKWebView, WKWebViewConfiguration};
use std::cell::Cell;
use std::env::{remove_var, var_os};
use std::error::Error;
use std::fs::read_to_string;
use std::mem::transmute;
use std::os::unix::net::UnixStream;

/// The method of WKWebView that makes a view.
type Make = unsafe extern "C-unwind" fn(*mut WKWebView, Sel, CGRect, *const WKWebViewConfiguration) -> *mut WKWebView;

/// Has the system call the function when it loads the library.
#[used]
#[unsafe(link_section = "__DATA,__mod_init_func")]
static _start: extern "C" fn() = Load;

/// Connects to the driver before the app starts, and keeps the probe out of the programs that the app starts.
extern "C" fn Load() {
    // SAFETY: The system loads the library before the app has a second thread.
    unsafe {
        remove_var("DYLD_INSERT_LIBRARIES");
    }

    let stream = var_os("PROBE_SOCKET").map(UnixStream::connect);

    if let Some(Err(failure)) = stream.map(|stream| Prepare(stream?)) {
        eprintln!("The probe does not work: {failure}");
    }
}

/// Stands before the methods of the system that the probe needs.
fn Prepare(stream: UnixStream) -> Result<(), Box<dyn Error>> {
    if var_os("PROBE_BEHIND").is_some() {
        StayBehind()?;
    }

    FollowFirstView(stream)
}

/// Stands before the method of WKWebView that makes a view. Each view gets the script of the driver, and the probe
/// follows the first one.
fn FollowFirstView(stream: UnixStream) -> Result<(), Box<dyn Error>> {
    let selector = sel!(initWithFrame:configuration:);
    let method = WKWebView::class()
        .instance_method(selector)
        .ok_or("WebKit makes its views in another way.")?;
    // SAFETY: WebKit declares the method with these types.
    let next = unsafe { transmute::<Imp, Make>(method.implementation()) };
    let script = read_to_string(var_os("PROBE_SCRIPT").ok_or("The driver named no script.")?)?;
    let stream = Cell::new(Some(stream));
    let make = RcBlock::new(
        move |view: *mut WKWebView, frame: CGRect, settings: *const WKWebViewConfiguration| {
            // SAFETY: The app hands over its settings, which live during the call.
            if let Some(settings) = unsafe { settings.as_ref() } {
                AddScript(settings, &script);
            }

            // SAFETY: The arguments are those of the app.
            let made = unsafe { next(view, selector, frame, settings) };

            // SAFETY: The method gives a view or null.
            let page = unsafe { Retained::retain(made) };

            let started = page.zip(stream.take()).map(|(page, stream)| Probe::Start(page, stream));

            if let Some(Err(failure)) = started {
                eprintln!("The probe does not work: {failure}");
            }

            made
        },
    );

    // SAFETY: The block takes what the method takes, without the selector, as the system asks for.
    unsafe { Replace(WKWebView::class(), selector, &make) }
}

/// Adds the script to the settings of a view, whose pages get it in the world of the probe.
fn AddScript(settings: &WKWebViewConfiguration, script: &str) {
    let thread = settings.mtm();

    // SAFETY: WebKit only keeps the script.
    unsafe {
        let script = WKUserScript::initWithSource_injectionTime_forMainFrameOnly_inContentWorld(
            WKUserScript::alloc(thread),
            &NSString::from_str(script),
            WKUserScriptInjectionTime::AtDocumentStart,
            true,
            &World(thread),
        );
        settings.userContentController().addUserScript(&script);
    }
}

/// Keeps the app from coming to the front.
fn StayBehind() -> Result<(), Box<dyn Error>> {
    let force = RcBlock::new(|_: *mut AnyObject, _: Bool| ());
    let activate = RcBlock::new(|_: *mut AnyObject| ());
    let show = RcBlock::new(|window: *mut NSWindow, sender: *mut AnyObject| {
        // SAFETY: AppKit hands over a window that lives, and a sender or null.
        if let (Some(window), sender) = unsafe { (window.as_ref(), sender.as_ref()) } {
            window.orderBack(sender);
        }
    });

    // SAFETY: Each block takes what its method takes, without the selector, and gives nothing as that does.
    unsafe {
        Replace(NSApplication::class(), sel!(activateIgnoringOtherApps:), &force)?;
        Replace(NSApplication::class(), sel!(activate), &activate)?;
        Replace(NSWindow::class(), sel!(makeKeyAndOrderFront:), &show)
    }
}

/// Has the method of the selector do nothing but what the block does. The block has to take the object and what the
/// method takes, and to give what the method gives.
unsafe fn Replace<Action: ?Sized>(
    class: &AnyClass,
    selector: Sel,
    block: &RcBlock<Action>,
) -> Result<(), Box<dyn Error>> {
    let method = class
        .instance_method(selector)
        .ok_or_else(|| format!("{class} has no method {selector}."))?;

    // SAFETY: The caller hands over a block of these types. The system keeps a copy of it.
    unsafe {
        method.set_implementation(imp_implementationWithBlock(RcBlock::as_ptr(block).cast()));
    }

    Ok(())
}