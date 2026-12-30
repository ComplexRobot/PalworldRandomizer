//! The mouse and the keyboard.

use crate::Clock;
use crate::InputStep::InputStep;
use crate::MouseButton::MouseButton;
use std::io::{Error, Result};
use windows::Win32::UI::Input::KeyboardAndMouse::{
    INPUT, INPUT_0, INPUT_KEYBOARD, INPUT_MOUSE, KEYBD_EVENT_FLAGS, KEYBDINPUT, KEYEVENTF_EXTENDEDKEY, KEYEVENTF_KEYUP,
    MAPVK_VK_TO_VSC, MOUSE_EVENT_FLAGS, MOUSEEVENTF_ABSOLUTE, MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP,
    MOUSEEVENTF_MOVE, MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP, MOUSEEVENTF_VIRTUALDESK, MOUSEINPUT, MapVirtualKeyW,
    SendInput, VIRTUAL_KEY, VK_DOWN, VK_PRIOR,
};
use windows::Win32::UI::WindowsAndMessaging::{
    GetSystemMetrics, SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN, SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN,
    SYSTEM_METRICS_INDEX,
};

/// The parts into which SendInput divides each side of the screens.
const _parts: i64 = 65536;

/// Sends the steps. Those without a pause between them go out in one call, so that nothing comes between them.
pub(super) fn Send(steps: &[InputStep]) -> Result<()> {
    steps
        .split_inclusive(|step| matches!(step, InputStep::Pause(_)))
        .try_for_each(SendGroup)
}

/// Sends the steps in one call, the last of which can be a pause.
fn SendGroup(group: &[InputStep]) -> Result<()> {
    let inputs: Vec<INPUT> = group.iter().filter_map(InputOf).collect();
    // SAFETY: The size is that of each input in the list.
    let sent = unsafe { SendInput(&inputs, size_of::<INPUT>() as i32) };

    if sent as usize != inputs.len() {
        return Err(Error::last_os_error());
    }

    if let Some(&InputStep::Pause(time)) = group.last() {
        Clock::Wait(time);
    }

    Ok(())
}

/// The input of the step, or none for a pause.
fn InputOf(step: &InputStep) -> Option<INPUT> {
    match *step {
        InputStep::Move(left, top) => Some(MouseInput(
            Share(left, SM_XVIRTUALSCREEN, SM_CXVIRTUALSCREEN),
            Share(top, SM_YVIRTUALSCREEN, SM_CYVIRTUALSCREEN),
            MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
        )),
        InputStep::Button(button, isDown) => Some(MouseInput(
            0,
            0,
            match (button, isDown) {
                (MouseButton::Left, true) => MOUSEEVENTF_LEFTDOWN,
                (MouseButton::Left, false) => MOUSEEVENTF_LEFTUP,
                (MouseButton::Right, true) => MOUSEEVENTF_RIGHTDOWN,
                (MouseButton::Right, false) => MOUSEEVENTF_RIGHTUP,
            },
        )),
        InputStep::Key(key, isDown) => Some(KeyInput(VIRTUAL_KEY(key as u16), isDown)),
        InputStep::Pause(_) => None,
    }
}

/// An input of the mouse.
fn MouseInput(left: i32, top: i32, flags: MOUSE_EVENT_FLAGS) -> INPUT {
    INPUT {
        r#type: INPUT_MOUSE,
        Anonymous: INPUT_0 {
            mi: MOUSEINPUT {
                dx: left,
                dy: top,
                dwFlags: flags,
                ..MOUSEINPUT::default()
            },
        },
    }
}

/// An input of the keyboard. The keys from Page Up to the arrows are not those of the number pad.
fn KeyInput(key: VIRTUAL_KEY, isDown: bool) -> INPUT {
    let none = KEYBD_EVENT_FLAGS(0);
    let isExtended = (VK_PRIOR.0..=VK_DOWN.0).contains(&key.0);
    INPUT {
        r#type: INPUT_KEYBOARD,
        Anonymous: INPUT_0 {
            ki: KEYBDINPUT {
                wVk: key,
                // SAFETY: The function only looks up a number.
                wScan: unsafe { MapVirtualKeyW(key.0.into(), MAPVK_VK_TO_VSC) } as u16,
                dwFlags: if isDown { none } else { KEYEVENTF_KEYUP }
                    | if isExtended { KEYEVENTF_EXTENDEDKEY } else { none },
                ..KEYBDINPUT::default()
            },
        },
    }
}

/// The place on the screens in the unit of SendInput.
fn Share(place: f64, start: SYSTEM_METRICS_INDEX, span: SYSTEM_METRICS_INDEX) -> i32 {
    // SAFETY: The function only looks up a number.
    let (start, span) = unsafe { (GetSystemMetrics(start), i64::from(GetSystemMetrics(span))) };
    ((i64::from(place as i32 - start) * _parts + span - 1) / span) as i32
}