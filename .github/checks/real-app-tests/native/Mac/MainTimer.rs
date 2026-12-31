//! A timer on the main thread, on which alone AppKit runs.

use crate::Clock::LookPause;
use block2::RcBlock;
use objc2_foundation::{NSRunLoop, NSRunLoopCommonModes, NSTimer};
use std::ptr::NonNull;

/// Calls the look on the main thread again and again, also while a menu or a drag has a loop of its own there. Only the
/// main thread may call this.
pub(super) fn RepeatOnMain(look: impl Fn() + 'static) {
    let look = RcBlock::new(move |_: NonNull<NSTimer>| look());

    // SAFETY: The block stays on the main thread, whose loop alone gets the timer.
    unsafe {
        let timer = NSTimer::timerWithTimeInterval_repeats_block(LookPause.as_secs_f64(), true, &look);
        NSRunLoop::mainRunLoop().addTimer_forMode(&timer, NSRunLoopCommonModes);
    }
}