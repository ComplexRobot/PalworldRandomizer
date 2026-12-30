#import "MacInput.h"
#import <Carbon/Carbon.h>
#include <time.h>
#include <unistd.h>

// The longest time by which a sleep on a Mac of GitHub ends late, in seconds.
static const double LateSeconds = 0.01;

// The button of the mouse that a step names, with the events that it makes.
typedef struct MouseButton {
    CGMouseButton button;
    CGEventType down, up, dragged;
} MouseButton;

static const MouseButton Buttons[] = {
    {kCGMouseButtonLeft, kCGEventLeftMouseDown, kCGEventLeftMouseUp, kCGEventLeftMouseDragged},
    {kCGMouseButtonCenter, kCGEventOtherMouseDown, kCGEventOtherMouseUp, kCGEventOtherMouseDragged},
    {kCGMouseButtonRight, kCGEventRightMouseDown, kCGEventRightMouseUp, kCGEventRightMouseDragged},
};

// The state of the mouse and the keyboard, which each event tells too.
typedef struct Devices {
    CGPoint point;
    const MouseButton *held;
    CGEventFlags flags;
} Devices;

// The seconds since the start of the Mac.
static double Now(void) {
    return clock_gettime_nsec_np(CLOCK_UPTIME_RAW) / (double)NSEC_PER_SEC;
}

// Waits exactly as long as told. A sleep can last several times longer, so the end of the time is a loop.
static void Pause(double seconds) {
    double end = Now() + seconds;

    if (seconds > LateSeconds) {
        usleep((useconds_t)((seconds - LateSeconds) / 2 * USEC_PER_SEC));
    }

    while (Now() < end) {
    }
}

// The event that moves the pointer to the place, which drags while a button is down.
static CGEventRef Move(CGEventSourceRef source, Devices *devices, NSString *place) {
    NSArray<NSString *> *numbers = [place componentsSeparatedByString:@","];
    devices->point = CGPointMake(numbers[0].doubleValue, numbers[1].doubleValue);
    const MouseButton *held = devices->held;
    return CGEventCreateMouseEvent(source, held ? held->dragged : kCGEventMouseMoved, devices->point,
        held ? held->button : kCGMouseButtonLeft);
}

// The event that presses the button of the number, or releases it.
static CGEventRef PressButton(CGEventSourceRef source, Devices *devices, NSInteger number, BOOL isDown) {
    const MouseButton *button = &Buttons[number - 1];
    devices->held = isDown ? button : NULL;
    CGEventRef event = CGEventCreateMouseEvent(source, isDown ? button->down : button->up, devices->point,
        button->button);
    CGEventSetIntegerValueField(event, kCGMouseEventClickState, 1);
    return event;
}

// The flag that the key of the code sets while it is down, 0 for one that is no modifier.
static CGEventFlags FlagOf(CGKeyCode code) {
    switch (code) {
        case kVK_Command: return kCGEventFlagMaskCommand;
        case kVK_Shift: return kCGEventFlagMaskShift;
        case kVK_Control: return kCGEventFlagMaskControl;
        case kVK_Option: return kCGEventFlagMaskAlternate;
        default: return 0;
    }
}

// The event that presses the key of the code, or releases it.
static CGEventRef PressKey(CGEventSourceRef source, Devices *devices, CGKeyCode code, BOOL isDown) {
    CGEventFlags flag = FlagOf(code);
    devices->flags = isDown ? devices->flags | flag : devices->flags & ~flag;
    return CGEventCreateKeyboardEvent(source, code, isDown);
}

// The event of the step, or NULL for a step that only waits.
static CGEventRef EventOf(CGEventSourceRef source, Devices *devices, NSString *step) {
    NSString *rest = [step substringFromIndex:1];

    switch ([step characterAtIndex:0]) {
        case 'm': return Move(source, devices, rest);
        case 'd': return PressButton(source, devices, rest.integerValue, YES);
        case 'u': return PressButton(source, devices, rest.integerValue, NO);
        case 'k': return PressKey(source, devices, (CGKeyCode)rest.integerValue, YES);
        case 'K': return PressKey(source, devices, (CGKeyCode)rest.integerValue, NO);
        default:
            Pause(rest.doubleValue / USEC_PER_SEC);
            return NULL;
    }
}

void SendInput(NSString *steps) {
    static Devices devices;
    static CGEventSourceRef source;

    if (!source) {
        source = CGEventSourceCreate(kCGEventSourceStateHIDSystemState);
        // The system would leave out the input of a real mouse for a moment after each event.
        CGEventSourceSetLocalEventsSuppressionInterval(source, 0);
    }

    for (NSString *step in [steps componentsSeparatedByString:@" "]) {
        CGEventRef event = EventOf(source, &devices, step);

        if (event) {
            CGEventSetFlags(event, devices.flags);
            CGEventPost(kCGHIDEventTap, event);
            CFRelease(event);
        }
    }
}
