// The window of another program on macOS, from which the driver drags a file or a text. Runs for the whole test and
// takes one order on each line:
// - show <left> <top> <size> <address or text> <value> shows the window as a square at the place, which offers the file
//   of the address or the text.
// - hide hides it.
// Writes ready once the window shows, and ended after each drag.
#import <AppKit/AppKit.h>

// The side of the picture that goes along with the pointer.
static const double PictureSize = 16;

// The window, which never takes the keys from the app under test.
static NSPanel *Window;

// The address of a file or the text that the window offers.
static id<NSPasteboardWriting> Offered;

// Writes the word to the driver.
static void Say(const char *word) {
    puts(word);
    fflush(stdout);
}

// The picture of what is dragged. A picture of the system would come from its service for icons, which can hang on a
// Mac of GitHub.
static NSImage *DrawPicture(void) {
    return [NSImage imageWithSize:NSMakeSize(PictureSize, PictureSize) flipped:NO drawingHandler:^BOOL(NSRect place) {
        [NSColor.systemOrangeColor setFill];
        NSRectFill(place);
        return YES;
    }];
}

// What the window shows, which starts a drag at each press.
@interface SourceView : NSView <NSDraggingSource, NSWindowDelegate>
@end

@implementation SourceView

- (BOOL)acceptsFirstMouse:(NSEvent *)event {
    return YES;
}

- (NSDragOperation)draggingSession:(NSDraggingSession *)session
    sourceOperationMaskForDraggingContext:(NSDraggingContext)context {
    return NSDragOperationCopy;
}

- (void)draggingSession:(NSDraggingSession *)session endedAtPoint:(NSPoint)point operation:(NSDragOperation)operation {
    Say("ended");
}

- (void)windowDidChangeOcclusionState:(NSNotification *)notification {
    if (Window.occlusionState & NSWindowOcclusionStateVisible) {
        Say("ready");
    }
}

- (void)mouseDown:(NSEvent *)event {
    NSDraggingItem *item = [[NSDraggingItem alloc] initWithPasteboardWriter:Offered];
    NSPoint pointer = event.locationInWindow;
    [item setDraggingFrame:NSMakeRect(pointer.x, pointer.y, PictureSize, PictureSize) contents:DrawPicture()];
    NSDraggingSession *session = [self beginDraggingSessionWithItems:@[item] event:event source:self];
    session.animatesToStartingPositionsOnCancelOrFail = NO;
}

@end

// Makes the window, which stays hidden.
static void MakeWindow(void) {
    Window = [[NSPanel alloc] initWithContentRect:NSZeroRect
        styleMask:NSWindowStyleMaskBorderless | NSWindowStyleMaskNonactivatingPanel backing:NSBackingStoreBuffered
        defer:NO];
    SourceView *view = [SourceView new];
    Window.contentView = view;
    Window.delegate = view;
    Window.level = NSFloatingWindowLevel;
    Window.hidesOnDeactivate = NO;
}

// Shows the window with its offer as told, or hides it.
static void Obey(const char *order) {
    int left, top, size, used;
    char kind[sizeof("address")];

    if (sscanf(order, "show %d %d %d %7s %n", &left, &top, &size, kind, &used) < 4) {
        [Window orderOut:nil];
        return;
    }

    NSString *value = @(order + used);
    Offered = strcmp(kind, "address") ? value : [NSURL URLWithString:value];
    double height = NSHeight(NSScreen.screens[0].frame);
    [Window setFrame:NSMakeRect(left, height - top - size, size, size) display:YES];
    [Window orderFrontRegardless];
}

// Takes the orders of the driver until it closes the input, and then ends the program.
static void Listen(void) {
    char *line = NULL;
    size_t size = 0;

    while (getline(&line, &size, stdin) > 0) {
        line[strcspn(line, "\n")] = 0;
        dispatch_sync(dispatch_get_main_queue(), ^{ Obey(line); });
    }

    exit(0);
}

int main(void) {
    @autoreleasepool {
        [NSApplication.sharedApplication setActivationPolicy:NSApplicationActivationPolicyAccessory];
        MakeWindow();
        [NSThread detachNewThreadWithBlock:^{ Listen(); }];
        [NSApp run];
    }

    return 0;
}
