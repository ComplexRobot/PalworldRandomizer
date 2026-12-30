// The probe that DYLD_INSERT_LIBRARIES brings into the released app on macOS. The app itself stays as it is. The probe
// adds the script of PROBE_SCRIPT to the web view, in a script world of its own that the page cannot see. It listens at
// the socket PROBE_SOCKET of the driver, to which it tells the state of the windows after each change, and takes one
// order on each line:
// - E <number> <bytes> runs the script of so many bytes that follows the line in the page, and answers what it gives.
// - A <number> <bytes> does the same among the scripts of the app.
// - I <number> <steps> sends the steps as input, see MacInput.h.
// - S <number> answers once the app has handled everything that came before.
// - F <number> brings the app to the front.
// - H <number> <x>,<y> answers the kind of the control at the point of the screen.
// - W <number> answers the number of the process that runs the page.
// With PROBE_BEHIND, the app stays behind the windows of others and never takes the keys.
#import "MacInput.h"
#import <AppKit/AppKit.h>
#import <WebKit/WebKit.h>
#import <objc/runtime.h>
#import <sys/socket.h>
#import <sys/un.h>
#import <fcntl.h>

static NSString *const World = @"probe";

// The time between two looks at the windows. No single event tells of every change.
static const uint64_t LookNanoseconds = 4 * NSEC_PER_MSEC;

// What the probe knows of the app. Only the main thread uses it.
static struct {
    __weak WKWebView *view;
    NSData *told;
    int menuCount;
    BOOL isFullScreen;
} App;

// The connection to the driver, which is open before the web view comes.
static struct {
    int socket;
    dispatch_queue_t writer;
    NSString *script;
} Driver;

// Writes the object to the driver as a line of JSON.
static void Send(NSDictionary *line) {
    NSMutableData *data = [[NSJSONSerialization dataWithJSONObject:line options:NSJSONWritingSortedKeys error:nil]
        mutableCopy];
    [data appendBytes:"\n" length:1];
    dispatch_async(Driver.writer, ^{
        const char *rest = data.bytes;
        size_t left = data.length;

        while (left > 0) {
            ssize_t sent = write(Driver.socket, rest, left);

            if (sent <= 0) {
                return;
            }

            rest += sent;
            left -= sent;
        }
    });
}

// Answers the order of the number with the value.
static void Answer(NSInteger number, NSString *value) {
    Send(@{@"Id": @(number), @"Value": value});
}

// The truth as JSON writes it. A literal would turn a comparison into a number.
static NSNumber *Truth(BOOL value) {
    return value ? @YES : @NO;
}

// The upper left corner of the frame. The driver counts from the top of the screen, and AppKit from its bottom.
static NSPoint CornerOf(NSRect frame) {
    return NSMakePoint(NSMinX(frame), NSMaxY(NSScreen.screens[0].frame) - NSMaxY(frame));
}

// The middle of the button of the system on the screen, or null for one that is in no window.
static id MiddleOf(NSWindow *window, NSWindowButton kind) {
    NSButton *button = [window standardWindowButton:kind];

    if (!button.window) {
        return NSNull.null;
    }

    NSRect place = [button.window convertRectToScreen:[button convertRect:button.bounds toView:nil]];
    NSPoint corner = CornerOf(place);
    return @[@(corner.x + NSWidth(place) / 2), @(corner.y + NSHeight(place) / 2)];
}

// What the dialog for a file shows. While the box for a path is open over it, the keys go to that box.
static NSDictionary *DescribeDialog(NSSavePanel *dialog) {
    NSURL *file = [dialog isKindOfClass:NSOpenPanel.class] ? ((NSOpenPanel *)dialog).URLs.firstObject : dialog.URL;
    return @{@"Title": dialog.message ?: dialog.title ?: @"", @"Text": @"", @"Buttons": @[], @"Types": @[],
        @"HasKeys": Truth(dialog.keyWindow || dialog.sheets.count > 0),
        @"Folder": dialog.directoryURL.path ?: NSNull.null, @"File": file.path ?: NSNull.null};
}

// The open dialogs for a file.
static NSArray<NSSavePanel *> *OpenDialogs(void) {
    NSPredicate *isOpen = [NSPredicate predicateWithBlock:^BOOL(NSWindow *window, NSDictionary *unused) {
        return window.visible && [window isKindOfClass:NSSavePanel.class];
    }];
    return (NSArray<NSSavePanel *> *)[NSApp.windows filteredArrayUsingPredicate:isOpen];
}

// Whether a click in the middle of the window reaches the window. A closed dialog stays on the screen for a moment.
static BOOL IsOnTop(NSWindow *window) {
    NSPoint middle = NSMakePoint(NSMidX(window.frame), NSMidY(window.frame));
    return [NSWindow windowNumberAtPoint:middle belowWindowWithWindowNumber:0] == window.windowNumber;
}

// The state of the windows of the app, with the names of IMacWindowState.ts.
static NSDictionary *Describe(void) {
    NSWindow *window = App.view.window;
    NSRect inside = [window convertRectToScreen:window.contentView.frame];
    NSPoint corner = CornerOf(inside);
    NSRect page = [App.view convertRect:App.view.bounds toView:window.contentView];
    NSMutableArray *dialogs = [NSMutableArray array];
    BOOL hasPathBox = NO;

    for (NSSavePanel *dialog in OpenDialogs()) {
        [dialogs addObject:DescribeDialog(dialog)];
        hasPathBox |= dialog.sheets.count > 0;
    }

    return @{@"Left": @(corner.x), @"Top": @(corner.y), @"Width": @(NSWidth(inside)), @"Height": @(NSHeight(inside)),
        @"Title": window.title, @"IsVisible": Truth(window.visible),
        @"IsActive": Truth(NSApp.active && window.keyWindow), @"IsFullScreen": Truth(App.isFullScreen),
        @"IsMaximized": Truth(window.zoomed), @"IsMinimized": Truth(window.miniaturized),
        @"IsMouseHeld": Truth(NSEvent.pressedMouseButtons != 0), @"IsDragged": NSNull.null,
        @"IsPageInPlace": Truth(NSEqualRects(page, window.contentView.bounds)), @"PopUpCount": @(App.menuCount),
        @"Dialogs": dialogs, @"HasPathBox": Truth(hasPathBox), @"IsOnTop": Truth(IsOnTop(window)),
        @"CloseButton": MiddleOf(window, NSWindowCloseButton), @"ZoomButton": MiddleOf(window, NSWindowZoomButton)};
}

// Tells the driver the state of the windows when it differs from the one told last.
static void Look(void) {
    if (!App.view.window) {
        return;
    }

    NSDictionary *line = @{@"State": Describe()};
    NSData *data = [NSJSONSerialization dataWithJSONObject:line options:NSJSONWritingSortedKeys error:nil];

    if (![data isEqualToData:App.told]) {
        App.told = data;
        Send(line);
    }
}

// Runs the body of an async function in the page, and answers the order of the number with what it gives.
static void Evaluate(NSInteger number, NSString *body, WKContentWorld *world) {
    [App.view callAsyncJavaScript:body arguments:nil inFrame:nil inContentWorld:world
        completionHandler:^(id value, NSError *error) {
            if (error) {
                Send(@{@"Id": @(number), @"Error": error.userInfo[@"WKJavaScriptExceptionMessage"]
                    ?: error.localizedDescription});
            } else {
                Answer(number, [NSString stringWithFormat:@"%@", value ?: @"null"]);
            }
        }];
}

// The kind of the control at the point of the screen, as x and y with a comma between them. The accessibility interface
// alone knows the buttons that macOS shows over a window in full screen. It asks the main thread, so another one asks.
static NSString *KindAt(NSString *point) {
    NSArray<NSString *> *numbers = [point componentsSeparatedByString:@","];
    AXUIElementRef screen = AXUIElementCreateSystemWide(), control = NULL;
    CFTypeRef kind = NULL;
    AXUIElementCopyElementAtPosition(screen, numbers[0].floatValue, numbers[1].floatValue, &control);
    CFRelease(screen);

    if (control) {
        AXUIElementCopyAttributeValue(control, kAXSubroleAttribute, &kind);
        CFRelease(control);
    }

    return CFBridgingRelease(kind) ?: @"none";
}

// Does what the letter of the order asks for on the main thread, and answers.
static void ObeyOnMainThread(unichar letter, NSInteger number, NSString *script) {
    switch (letter) {
        case 'E':
            Evaluate(number, script, [WKContentWorld worldWithName:World]);
            return;
        case 'A':
            Evaluate(number, script, WKContentWorld.pageWorld);
            return;
        case 'S':
            Look();
            break;
        case 'F':
            [NSApp activateIgnoringOtherApps:YES];
            [App.view.window makeKeyAndOrderFront:nil];
            break;
        case 'W':
            Answer(number, [[App.view valueForKey:@"_webProcessIdentifier"] stringValue]);
            return;
        default:
            Send(@{@"Id": @(number), @"Error": [NSString stringWithFormat:@"The probe knows no order %C.", letter]});
            return;
    }

    Answer(number, @"");
}

// Reads so many bytes from the driver. Gives nil once the driver closed the connection.
static NSData *ReadBytes(NSUInteger length) {
    NSMutableData *data = [NSMutableData dataWithLength:length];
    char *rest = data.mutableBytes;

    while (length > 0) {
        ssize_t got = read(Driver.socket, rest, length);

        if (got <= 0) {
            return nil;
        }

        rest += got;
        length -= got;
    }

    return data;
}

// Reads a line from the driver. Gives nil once the driver closed the connection. The driver sends the next order only
// after the answer to most of them, so a call of the system for each byte costs next to nothing.
static NSString *ReadLine(void) {
    NSMutableData *line = [NSMutableData data];
    char letter;

    while (read(Driver.socket, &letter, 1) == 1) {
        if (letter == '\n') {
            return [[NSString alloc] initWithData:line encoding:NSUTF8StringEncoding];
        }

        [line appendBytes:&letter length:1];
    }

    return nil;
}

// Does what the line asks for. Sends input from this thread, so that the app handles one event while the next one
// comes. Returns NO once the driver closed the connection.
static BOOL Take(NSString *line) {
    NSScanner *scanner = [NSScanner scannerWithString:line];
    NSInteger number;
    unichar letter = [line characterAtIndex:0];
    scanner.scanLocation = 1;
    [scanner scanInteger:&number];
    NSString *rest = [[line substringFromIndex:scanner.scanLocation]
        stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];

    if (letter == 'I') {
        SendInput(rest);
        Answer(number, @"");
    } else if (letter == 'H') {
        Answer(number, KindAt(rest));
    } else {
        NSData *script = ReadBytes(letter == 'E' || letter == 'A' ? rest.integerValue : 0);
        NSString *text = [[NSString alloc] initWithData:script encoding:NSUTF8StringEncoding];
        dispatch_async(dispatch_get_main_queue(), ^{ ObeyOnMainThread(letter, number, text); });
        return script != nil;
    }

    return YES;
}

// Takes the orders of the driver until it closes the connection.
static void Listen(void) {
    BOOL isOpen = YES;

    while (isOpen) @autoreleasepool {
        NSString *line = ReadLine();
        isOpen = line && Take(line);
    }
}

// Calls the block each time that the app gets the notification of the name.
static void Hear(NSNotificationName name, void (^block)(void)) {
    [NSNotificationCenter.defaultCenter addObserverForName:name object:nil queue:nil
        usingBlock:^(NSNotification *notification) { block(); }];
}

// Follows the windows of the app and takes the orders from now on.
static void Watch(void) {
    static dispatch_source_t timer;
    Hear(NSMenuDidBeginTrackingNotification, ^{ App.menuCount++; });
    Hear(NSMenuDidEndTrackingNotification, ^{ App.menuCount--; });
    // The window has the size of the screen before the animation ends, and takes no order about the full screen then.
    Hear(NSWindowDidEnterFullScreenNotification, ^{ App.isFullScreen = YES; });
    Hear(NSWindowDidExitFullScreenNotification, ^{ App.isFullScreen = NO; });
    timer = dispatch_source_create(DISPATCH_SOURCE_TYPE_TIMER, 0, 0, dispatch_get_main_queue());
    dispatch_source_set_timer(timer, DISPATCH_TIME_NOW, LookNanoseconds, 0);
    dispatch_source_set_event_handler(timer, ^{ Look(); });
    dispatch_resume(timer);
    [NSThread detachNewThreadWithBlock:^{ Listen(); }];
}

@implementation WKWebView (Probe)

// Takes the place of the method of WebKit, which the call by this name then reaches. Adds the script to the view.
- (instancetype)probe_initWithFrame:(CGRect)frame configuration:(WKWebViewConfiguration *)configuration {
    [configuration.userContentController addUserScript:[[WKUserScript alloc] initWithSource:Driver.script
        injectionTime:WKUserScriptInjectionTimeAtDocumentStart forMainFrameOnly:YES
        inContentWorld:[WKContentWorld worldWithName:World]]];
    App.view = [self probe_initWithFrame:frame configuration:configuration];
    Watch();
    return App.view;
}

@end

// Has the method of the selector do nothing but what the block does.
static void Replace(Class class, SEL selector, id block) {
    method_setImplementation(class_getInstanceMethod(class, selector), imp_implementationWithBlock(block));
}

// Keeps the app from coming to the front.
static void StayBehind(void) {
    Replace(NSApplication.class, @selector(activateIgnoringOtherApps:), ^(NSApplication *app, BOOL isForced) {});
    Replace(NSApplication.class, @selector(activate), ^(NSApplication *app) {});
    Replace(NSWindow.class, @selector(makeKeyAndOrderFront:), ^(NSWindow *window, id sender) {
        [window orderBack:sender];
    });
}

// Connects to the driver before the app starts.
__attribute__((constructor)) static void Load(void) {
    const char *address = getenv("PROBE_SOCKET");
    // The programs that the app starts must not get the probe.
    unsetenv("DYLD_INSERT_LIBRARIES");

    if (!address) {
        return;
    }

    @autoreleasepool {
        struct sockaddr_un place = {.sun_family = AF_UNIX};
        strlcpy(place.sun_path, address, sizeof(place.sun_path));
        Driver.script = [NSString stringWithContentsOfFile:@(getenv("PROBE_SCRIPT")) encoding:NSUTF8StringEncoding
            error:nil];
        Driver.writer = dispatch_queue_create("probe", DISPATCH_QUEUE_SERIAL);
        Driver.socket = socket(AF_UNIX, SOCK_STREAM, 0);
        fcntl(Driver.socket, F_SETFD, FD_CLOEXEC);

        if (connect(Driver.socket, (struct sockaddr *)&place, sizeof(place))) {
            perror("The probe cannot reach the driver");
            exit(1);
        }

        method_exchangeImplementations(
            class_getInstanceMethod(WKWebView.class, @selector(initWithFrame:configuration:)),
            class_getInstanceMethod(WKWebView.class, @selector(probe_initWithFrame:configuration:)));

        if (getenv("PROBE_BEHIND")) {
            StayBehind();
        }
    }
}
