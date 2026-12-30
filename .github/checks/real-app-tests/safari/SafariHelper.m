// Usage: SafariHelper <process of Safari>
// Sends input to the Mac, places the window of Safari and watches its dialog for a file, because no page can do that.
// Takes one order on each line, and answers its number once it is done:
// - I <number> <steps> sends the steps as input, see MacInput.h.
// - W <number> <left> <top> <width> <height> places the window in front.
// - D <number> <1 or 0> watches the dialog from now on, or no longer.
// Tells each change of the watched dialog as an object with the names of ISafariDialog.ts, and null for no dialog.
#import "../mac/MacInput.h"
#import <AppKit/AppKit.h>

// The seconds between two looks at the dialog. The system tells no event when it takes a file or its button wakes up.
static const NSTimeInterval LookSeconds = 0.01;

static AXUIElementRef Safari;

// The attribute of the control, or nil when it has none.
static id Read(id control, CFStringRef name) {
    CFTypeRef value = NULL;

    if (control) {
        AXUIElementCopyAttributeValue((__bridge AXUIElementRef)control, name, &value);
    }

    return CFBridgingRelease(value);
}

// Whether the control has the role.
static BOOL IsOfRole(id control, CFStringRef role) {
    return [Read(control, kAXRoleAttribute) isEqual:(__bridge NSString *)role];
}

// Writes the object to the driver as a line of JSON. Two threads do so.
static void Send(NSDictionary *line) {
    NSData *data = [NSJSONSerialization dataWithJSONObject:line options:NSJSONWritingSortedKeys error:nil];

    @synchronized (NSApp) {
        fwrite(data.bytes, 1, data.length, stdout);
        fputs("\n", stdout);
        fflush(stdout);
    }
}

// The button of the dialog that takes the file, which can lie in a group of the dialog.
static id TakingButton(id dialog) {
    for (id part in Read(dialog, kAXChildrenAttribute)) {
        if ([Read(part, kAXIdentifierAttribute) isEqual:@"OKButton"]) {
            return part;
        }

        id button = IsOfRole(part, kAXSplitGroupRole) ? TakingButton(part) : nil;

        if (button) {
            return button;
        }
    }

    return nil;
}

// The name of the file that is chosen in the list with the keys, or null. A part of the chosen entry holds the name.
static id ChosenFile(void) {
    id list = Read((__bridge id)Safari, kAXFocusedUIElementAttribute);

    for (id part in Read([Read(list, kAXSelectedChildrenAttribute) firstObject], kAXChildrenAttribute)) {
        id name = Read(part, kAXValueAttribute);

        if ([name isKindOfClass:NSString.class] && [name containsString:@"."]) {
            return name;
        }
    }

    return NSNull.null;
}

// What the dialog over the window shows, or null. The box for a path is a sheet over the sheet of the dialog.
static id DescribeDialog(void) {
    static id button;
    id sheet = Read((__bridge id)Safari, kAXFocusedWindowAttribute);

    if (!IsOfRole(sheet, kAXSheetRole)) {
        button = nil;
        return NSNull.null;
    }

    if (IsOfRole(Read(sheet, kAXParentAttribute), kAXSheetRole)) {
        return @{@"HasPathBox": @YES, @"IsReady": @NO, @"File": NSNull.null};
    }

    button = button ?: TakingButton(sheet);
    return @{@"HasPathBox": @NO, @"IsReady": [Read(button, kAXEnabledAttribute) boolValue] ? @YES : @NO,
        @"File": ChosenFile()};
}

// Tells the driver what the dialog shows when that changed.
static void Look(void) {
    static id told;
    id dialog = DescribeDialog();

    if (![dialog isEqual:told]) {
        told = dialog;
        Send(@{@"Dialog": dialog});
    }
}

// Watches the dialog from now on, or no longer.
static void Watch(BOOL isWatched) {
    static NSTimer *timer;
    [timer invalidate];
    timer = isWatched ? [NSTimer scheduledTimerWithTimeInterval:LookSeconds repeats:YES
        block:^(NSTimer *unused) { Look(); }] : nil;
}

// Gives the window in front the place, as its left, top, width and height with a space between them.
static void Place(NSString *place) {
    NSArray<NSString *> *numbers = [place componentsSeparatedByString:@" "];
    AXUIElementRef window = (__bridge AXUIElementRef)Read((__bridge id)Safari, kAXFocusedWindowAttribute);
    CGPoint corner = {numbers[0].doubleValue, numbers[1].doubleValue};
    CGSize size = {numbers[2].doubleValue, numbers[3].doubleValue};
    id corners = CFBridgingRelease(AXValueCreate(kAXValueTypeCGPoint, &corner));
    id sizes = CFBridgingRelease(AXValueCreate(kAXValueTypeCGSize, &size));
    AXUIElementSetAttributeValue(window, kAXPositionAttribute, (__bridge CFTypeRef)corners);
    AXUIElementSetAttributeValue(window, kAXSizeAttribute, (__bridge CFTypeRef)sizes);
}

// Does what the letter of the order asks for.
static void Obey(char letter, NSString *rest) {
    switch (letter) {
        case 'I':
            SendInput(rest);
            break;
        case 'W':
            Place(rest);
            break;
        case 'D':
            dispatch_sync(dispatch_get_main_queue(), ^{ Watch(rest.boolValue); });
            break;
    }
}

// Takes the orders of the driver until it closes the input, and then ends the program.
static void Listen(void) {
    char *line = NULL;
    size_t size = 0;

    while (getline(&line, &size, stdin) > 0) @autoreleasepool {
        char letter;
        long number;
        int used;
        line[strcspn(line, "\n")] = 0;
        sscanf(line, "%c %ld %n", &letter, &number, &used);
        Obey(letter, @(line + used));
        Send(@{@"Id": @(number), @"Value": @""});
    }

    exit(0);
}

int main(int count, char **values) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        Safari = AXUIElementCreateApplication(atoi(values[1]));
        [NSThread detachNewThreadWithBlock:^{ Listen(); }];
        CFRunLoopRun();
    }

    return 0;
}
