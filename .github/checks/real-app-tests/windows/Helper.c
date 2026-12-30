// The helper on Windows, a program beside the released app, which stays as it is. It tells the driver each change of
// the windows of the app and sends input through SendInput, which feeds the input of the system as a mouse and a
// keyboard do. It also has a window from which the driver drags. The driver reaches the page by itself, over the
// protocol of the browser.
//
// The driver sends orders on lines, each with a letter, a number and what it needs, and gets a line of JSON with the
// number:
//   W <number> <process>: tells of the windows of the process from now on
//   I <number> <steps>: sends the steps of input
//   S <number>: answers once the app came to rest
//   C <number> <path>: puts the path into the open dialog for a file
//   T <number> <name>: has the open dialog show the files of the type
//   Q <number>: answers with what the open message says
//   B <number> <label>: clicks the button of the open message
//   M <number> and R <number>: minimizes the window, and brings it back
//   F <number>: brings the window of the app to the front
//   P <number>: answers with the processes that the app started, each with its number, its name and its kind
//   Z <number> <process> and Y <number> <process>: stops the process, and lets it go on
//   O <number> <pattern>: opens the first file that the pattern finds once it exists, so that no program can rename or
//     remove it, and answers with its name
//   X <number>: closes that file
//   V <number> <0 or 1>: turns the contrast theme of Windows off or on
//   K <number>: ends the app with these processes
//   H <number> <points>: answers with the part of a window that Windows finds at each point of the screen
//   N <number> <point>: answers with the kind of the window at the point of the screen
//   G <number> <step>: sets the scale of the display, in steps from 100 percent, and answers with the step before
//   D <number> <left> <top> <size> <file or text> <value>: shows the window of the drags, or hides it for the size 0
#define COBJMACROS
#define UNICODE
#include <windows.h>
#include <ole2.h>
#include <shlobj.h>
#include <stdarg.h>
#include <stdio.h>
#include <tlhelp32.h>
#include <initguid.h>
#include <uiautomationclient.h>

// The milliseconds between two looks at the windows.
#define LOOK_MILLISECONDS 4

// The numbers of the box for the name and of the list of the types in the dialog for a file.
#define NAME_BOX 0x47C
#define TYPE_LIST 0x470

// The message that shows or hides the window of the drags.
#define SHOW_SOURCE (WM_APP + 1)

// The most dialogs and processes of an app that count.
#define DIALOG_LIMIT 4
#define FAMILY_LIMIT 256

// The packets through which the settings of Windows read and set the scale of a display. Microsoft does not document
// them.
#define READ_SCALE -3
#define SET_SCALE -4

static CRITICAL_SECTION Writing, Looking;

// The process of the app, 0 before the driver named it, and a handle to it, which keeps Windows from giving its number
// to another process.
static DWORD Process;
static HANDLE ProcessHandle;

// The file that the driver has this program hold.
static HANDLE HeldFile = INVALID_HANDLE_VALUE;

// The window of the drags, and what a drag from it holds.
static HWND Source;
static wchar_t Dragged[4096];
static BOOL IsText;

// A text that grows.
typedef struct Text {
    char *data;
    size_t length, room;
} Text;

// Adds what the format gives to the text.
static void Add(Text *text, const char *format, ...) {
    va_list list, again;
    va_start(list, format);
    va_copy(again, list);
    size_t length = vsnprintf(NULL, 0, format, list);

    if (text->length + length + 1 > text->room) {
        text->room = (text->length + length + 1) * 2;
        text->data = realloc(text->data, text->room);
    }

    vsnprintf(text->data + text->length, length + 1, format, again);
    text->length += length;
    va_end(list);
    va_end(again);
}

// Adds the string in JSON.
static void AddString(Text *text, const wchar_t *string) {
    char narrow[8192];

    if (!WideCharToMultiByte(CP_UTF8, 0, string, -1, narrow, sizeof(narrow), NULL, NULL)) narrow[0] = 0;

    Add(text, "\"");

    for (const unsigned char *at = (const unsigned char *)narrow; *at; at++) {
        if (*at == '"' || *at == '\\') Add(text, "\\%c", *at);
        else if (*at < 32) Add(text, "\\u%04x", *at);
        else Add(text, "%c", *at);
    }

    Add(text, "\"");
}

// Adds a truth value of JSON after its name.
static void AddFlag(Text *text, const char *name, BOOL value) {
    Add(text, ",\"%s\":%s", name, value ? "true" : "false");
}

// Sends the line to the driver and gives its memory back.
static void Send(Text *line) {
    EnterCriticalSection(&Writing);
    fputs(line->data, stdout);
    fflush(stdout);
    LeaveCriticalSection(&Writing);
    free(line->data);
}

// Answers the order of the number with the text, or as failed with it.
static void Reply(long number, BOOL isDone, const char *text) {
    Text line = {0};
    Add(&line, "{\"Id\":%ld,\"%s\":\"%s\"}\n", number, isDone ? "Value" : "Error", text);
    Send(&line);
}

// Answers the order of the number as done, or as failed with the text.
static void Judge(long number, BOOL isDone, const char *problem) { Reply(number, isDone, isDone ? "null" : problem); }

// The windows of the app that count: its own, its dialogs, and how many lists and menus of its page are open.
typedef struct Found {
    HWND window, dialogs[DIALOG_LIMIT];
    int dialogCount, popUps;
} Found;

// Whether the window belongs to a web view, whose program draws the lists of its pages in windows of their own.
static BOOL IsOfWebView(HWND window) {
    static DWORD known[64], others[256];
    static int knownCount, otherCount;
    DWORD process;
    GetWindowThreadProcessId(window, &process);

    for (int at = 0; at < knownCount && at < 64; at++) {
        if (known[at] == process) return TRUE;
    }

    for (int at = 0; at < otherCount && at < 256; at++) {
        if (others[at] == process) return FALSE;
    }

    wchar_t path[MAX_PATH] = L"";
    DWORD size = MAX_PATH;
    HANDLE handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, process);

    if (handle) {
        QueryFullProcessImageNameW(handle, 0, path, &size);
        CloseHandle(handle);
    }

    BOOL is = wcsstr(path, L"msedgewebview2.exe") != NULL;

    if (is) known[knownCount++ % 64] = process;
    else others[otherCount++ % 256] = process;

    return is;
}

// Notes the window when it is one that counts. The window in which Tao, the window library of the app, takes the
// messages of its threads counts as visible, but shows nothing.
static BOOL CALLBACK Collect(HWND window, LPARAM data) {
    Found *found = (Found *)data;
    wchar_t kind[64];
    DWORD process;

    if (!IsWindowVisible(window)) return TRUE;

    GetClassNameW(window, kind, 64);
    GetWindowThreadProcessId(window, &process);

    if (process == Process) {
        if (!wcscmp(kind, L"#32770")) {
            if (found->dialogCount < DIALOG_LIMIT) found->dialogs[found->dialogCount++] = window;
        } else if (wcscmp(kind, L"Tao Thread Event Target") && !GetWindow(window, GW_OWNER)) {
            found->window = window;
        }
    } else if (!wcsncmp(kind, L"Chrome_WidgetWin_", 17) && IsOfWebView(window)) {
        RECT place;
        GetWindowRect(window, &place);

        if (place.right > place.left && place.bottom > place.top) found->popUps++;
    }

    return TRUE;
}

// The windows of the app now.
static Found FindWindows(void) {
    Found found = {0};
    EnumWindows(Collect, (LPARAM)&found);
    return found;
}

// The box for the name in the dialog for a file, or none in a message.
static HWND NameBox(HWND dialog) {
    HWND box = GetDlgItem(dialog, NAME_BOX);
    HWND combo = box ? FindWindowExW(box, NULL, L"ComboBox", NULL) : NULL;
    HWND edit = combo ? FindWindowExW(combo, NULL, L"Edit", NULL) : NULL;
    return edit ? edit : box;
}

// Reads the text of the window, which can belong to a program that hangs.
static void TextOf(HWND window, wchar_t *text, int room) {
    DWORD_PTR length = 0;
    text[0] = 0;
    SendMessageTimeoutW(window, WM_GETTEXT, room, (LPARAM)text, SMTO_ABORTIFHUNG, 200, &length);
}

// Notes the folder of the dialog, which a bar shows as "Address: C:\Files".
static BOOL CALLBACK FindAddress(HWND window, LPARAM data) {
    wchar_t kind[64], text[MAX_PATH + 32];
    GetClassNameW(window, kind, 64);

    if (wcscmp(kind, L"ToolbarWindow32")) return TRUE;

    TextOf(window, text, MAX_PATH + 32);

    if (wcsncmp(text, L"Address: ", 9)) return TRUE;

    wcscpy((wchar_t *)data, text + 9);
    return FALSE;
}

// The texts and the buttons of a message.
typedef struct Message {
    Text said, buttons;
} Message;

// Notes the text or the button inside a message.
static BOOL CALLBACK FindMessagePart(HWND window, LPARAM data) {
    Message *message = (Message *)data;
    wchar_t kind[64], text[4096];
    GetClassNameW(window, kind, 64);

    if (!IsWindowVisible(window)) return TRUE;

    Text *part = !wcscmp(kind, L"Button") ? &message->buttons : !wcscmp(kind, L"Static") ? &message->said : NULL;
    TextOf(window, text, 4096);

    if (!part || !text[0]) return TRUE;

    if (part == &message->buttons) {
        Add(part, part->length ? "," : "");
        AddString(part, text);
    } else {
        // The texts of a message stand in one string of JSON, so each loses its quotes.
        Text string = {0};
        AddString(&string, text);
        Add(part, "%.*s", (int)string.length - 2, string.data + 1);
        free(string.data);
    }

    return TRUE;
}

// Whether the window has the keys.
static BOOL HasKeys(HWND window) {
    GUITHREADINFO info = {.cbSize = sizeof(info)};
    return GetGUIThreadInfo(GetWindowThreadProcessId(window, NULL), &info) && info.hwndFocus == window
        && GetForegroundWindow() == GetAncestor(window, GA_ROOT);
}

// The list of the types in the dialog, or none before the dialog has it.
static HWND TypeList(HWND dialog) {
    HWND list = GetDlgItem(dialog, TYPE_LIST);
    return list ? list : FindWindowExW(dialog, NULL, L"ComboBox", NULL);
}

// Asks the list and gives its answer, or CB_ERR when it does not answer.
static LRESULT AskList(HWND list, UINT message, WPARAM word, LPARAM data) {
    DWORD_PTR answer = (DWORD_PTR)CB_ERR;
    return SendMessageTimeoutW(list, message, word, data, SMTO_ABORTIFHUNG, 200, &answer) ? (LRESULT)answer : CB_ERR;
}

// Reads the name of the type at the place in the list.
static void TypeAt(HWND list, LRESULT place, wchar_t *name) {
    name[0] = 0;

    if (AskList(list, CB_GETLBTEXTLEN, place, 0) < 256) AskList(list, CB_GETLBTEXT, place, (LPARAM)name);
}

// Adds the names of the types of files that the dialog offers, the chosen one first.
static void AddTypes(Text *text, HWND dialog) {
    HWND list = TypeList(dialog);
    LRESULT count = list ? AskList(list, CB_GETCOUNT, 0, 0) : 0;
    LRESULT chosen = list ? AskList(list, CB_GETCURSEL, 0, 0) : CB_ERR;
    wchar_t name[256];

    if (chosen != CB_ERR) {
        TypeAt(list, chosen, name);
        AddString(text, name);
    }

    for (LRESULT place = 0; place < count; place++) {
        if (place == chosen) continue;

        TypeAt(list, place, name);
        Add(text, chosen != CB_ERR || place > 0 ? "," : "");
        AddString(text, name);
    }
}

// Adds the dialog for a file or the message.
static void DescribeDialog(Text *text, HWND dialog) {
    HWND box = NameBox(dialog);
    wchar_t words[MAX_PATH + 32];
    TextOf(dialog, words, MAX_PATH);
    Add(text, "{\"Title\":");
    AddString(text, words);
    AddFlag(text, "HasKeys", box ? HasKeys(box) : GetForegroundWindow() == dialog);

    if (!box) {
        Message message = {0};
        EnumChildWindows(dialog, FindMessagePart, (LPARAM)&message);
        Add(text, ",\"Text\":\"%s\",\"Buttons\":[%s],\"Types\":[],\"Folder\":null,\"File\":null}",
            message.said.data ? message.said.data : "", message.buttons.data ? message.buttons.data : "");
        free(message.said.data);
        free(message.buttons.data);
        return;
    }

    TextOf(box, words, MAX_PATH);
    Add(text, ",\"Text\":\"\",\"Buttons\":[],\"Types\":[");
    AddTypes(text, dialog);
    Add(text, "],\"File\":");

    if (words[0]) AddString(text, words);
    else Add(text, "null");

    words[0] = 0;
    EnumChildWindows(dialog, FindAddress, (LPARAM)words);
    Add(text, ",\"Folder\":");
    AddString(text, words);
    Add(text, "}");
}

// Whether the web view fills the window. At the start it lies beside the splash, which would take a click.
static BOOL IsPageInPlace(HWND window) {
    HWND view = FindWindowExW(window, NULL, L"WRY_WEBVIEW", NULL);
    RECT place, inside;
    POINT corner = {0, 0};

    if (!view || !GetWindowRect(view, &place) || !GetClientRect(window, &inside)) return FALSE;

    ClientToScreen(window, &corner);
    return place.left == corner.x && place.top == corner.y && place.right - place.left == inside.right
        && place.bottom - place.top == inside.bottom;
}

// Adds what Windows says of the windows of the app now.
static void Describe(Text *text) {
    Found found = FindWindows();
    HWND window = found.window;
    RECT inside = {0};
    POINT corner = {0, 0};
    wchar_t title[MAX_PATH] = L"";
    GUITHREADINFO info = {.cbSize = sizeof(info)};

    if (window) {
        GetClientRect(window, &inside);
        ClientToScreen(window, &corner);
        GetWindowTextW(window, title, MAX_PATH);
        GetGUIThreadInfo(GetWindowThreadProcessId(window, NULL), &info);
    }

    BOOL isDragged = (info.flags & GUI_INMOVESIZE) != 0;
    Add(text, "{\"Left\":%ld,\"Top\":%ld,\"Width\":%ld,\"Height\":%ld,\"Title\":", corner.x, corner.y, inside.right,
        inside.bottom);
    AddString(text, title);
    AddFlag(text, "IsVisible", window != NULL);
    AddFlag(text, "IsActive", window && GetForegroundWindow() == window);
    AddFlag(text, "IsMaximized", window && IsZoomed(window));
    AddFlag(text, "IsMinimized", window && IsIconic(window));
    AddFlag(text, "IsMouseHeld", isDragged || GetAsyncKeyState(VK_LBUTTON) < 0);
    AddFlag(text, "IsDragged", isDragged);
    AddFlag(text, "IsPageInPlace", window && IsPageInPlace(window));
    Add(text, ",\"PopUpCount\":%d,\"Dialogs\":[", found.popUps);

    for (int index = 0; index < found.dialogCount; index++) {
        Add(text, index ? "," : "");
        DescribeDialog(text, found.dialogs[index]);
    }

    Add(text, "]}");
}

// Tells the driver the state of the windows when it differs from the one told last.
static void Look(void) {
    static char *told;

    if (!Process) return;

    EnterCriticalSection(&Looking);
    Text line = {0};
    Add(&line, "{\"State\":");
    Describe(&line);
    Add(&line, "}\n");

    if (told && !strcmp(told, line.data)) {
        free(line.data);
    } else {
        free(told);
        told = _strdup(line.data);
        Send(&line);
    }

    LeaveCriticalSection(&Looking);
}

// Looks again and again.
static DWORD WINAPI KeepLooking(void *data) {
    for (;; Sleep(LOOK_MILLISECONDS)) Look();

    return 0;
}

// Waits for the milliseconds, the last two of them without sleep, which is not exact.
static void Pause(double milliseconds) {
    LARGE_INTEGER rate, start, now;
    double passed = 0;
    QueryPerformanceFrequency(&rate);
    QueryPerformanceCounter(&start);

    while (passed < milliseconds) {
        if (passed + 2 < milliseconds) Sleep(1);

        QueryPerformanceCounter(&now);
        passed = (now.QuadPart - start.QuadPart) * 1000.0 / rate.QuadPart;
    }
}

// The place on the screens in the unit of SendInput, which counts 65536 from side to side.
static LONG Share(long offset, int span) { return (LONG)(((LONGLONG)offset * 65536 + span - 1) / span); }

// The input of the step: m and a place moves the pointer, d and u with a number press and release a button, and k and K
// with a virtual key press and release that.
static INPUT InputOf(const char *step) {
    static const DWORD buttons[][2] = {{0, 0}, {MOUSEEVENTF_LEFTUP, MOUSEEVENTF_LEFTDOWN},
        {MOUSEEVENTF_MIDDLEUP, MOUSEEVENTF_MIDDLEDOWN}, {MOUSEEVENTF_RIGHTUP, MOUSEEVENTF_RIGHTDOWN}};
    INPUT input = {0};
    char *rest;
    long first = strtol(step + 1, &rest, 10);

    if (*step == 'k' || *step == 'K') {
        input.type = INPUT_KEYBOARD;
        input.ki.wVk = (WORD)first;
        input.ki.wScan = (WORD)MapVirtualKeyW(first, MAPVK_VK_TO_VSC);
        input.ki.dwFlags = (*step == 'K' ? KEYEVENTF_KEYUP : 0)
            | (first >= VK_PRIOR && first <= VK_DOWN ? KEYEVENTF_EXTENDEDKEY : 0);
    } else if (*step == 'm') {
        long second = strtol(rest + 1, NULL, 10);
        input.mi.dx = Share(first - GetSystemMetrics(SM_XVIRTUALSCREEN), GetSystemMetrics(SM_CXVIRTUALSCREEN));
        input.mi.dy = Share(second - GetSystemMetrics(SM_YVIRTUALSCREEN), GetSystemMetrics(SM_CYVIRTUALSCREEN));
        input.mi.dwFlags = MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK;
    } else {
        input.mi.dwFlags = buttons[first][*step == 'd'];
    }

    return input;
}

// Sends the steps of input. Steps without a pause between them go out in one call, so that nothing comes between them.
// p waits for the microseconds.
static void Input(char *steps) {
    INPUT inputs[1024];
    int count = 0;

    for (char *step = strtok(steps, " "); step; step = strtok(NULL, " ")) {
        if (*step == 'p') {
            SendInput(count, inputs, sizeof(INPUT));
            count = 0;
            Pause(strtol(step + 1, NULL, 10) / 1000.0);
        } else if (count < 1024) {
            inputs[count++] = InputOf(step);
        }
    }

    if (count) SendInput(count, inputs, sizeof(INPUT));
}

// Returns once the thread of the window took every message before this call.
static BOOL CALLBACK Meet(HWND window, LPARAM data) {
    DWORD_PTR answer;
    SendMessageTimeoutW(window, WM_NULL, 0, 0, SMTO_ABORTIFHUNG, 1000, &answer);
    return TRUE;
}

// Waits until the app and its web view took what came before, and tells the state after it.
static void Settle(void) {
    HWND window = FindWindows().window;

    if (window) {
        Meet(window, 0);
        EnumChildWindows(window, Meet, 0);
    }

    Look();
}

// The text of the order in the letters of Windows.
static void Widen(const char *text, wchar_t *wide, int room) {
    if (!MultiByteToWideChar(CP_UTF8, 0, text, -1, wide, room)) wide[0] = 0;
}

// Puts the path into the box of the open dialog.
static BOOL SelectFile(const char *path) {
    Found found = FindWindows();
    HWND box = found.dialogCount ? NameBox(found.dialogs[0]) : NULL;
    wchar_t wide[MAX_PATH];
    DWORD_PTR answer;
    Widen(path, wide, MAX_PATH);

    if (box) SendMessageTimeoutW(box, WM_SETTEXT, 0, (LPARAM)wide, SMTO_ABORTIFHUNG, 1000, &answer);

    Look();
    return box != NULL;
}

// Chooses the type of files with the name in the open dialog, as a click in its list does.
static BOOL ChooseType(const char *name) {
    Found found = FindWindows();
    HWND list = found.dialogCount ? TypeList(found.dialogs[0]) : NULL;
    LRESULT count = list ? AskList(list, CB_GETCOUNT, 0, 0) : 0;
    wchar_t wide[256], there[256];
    Widen(name, wide, 256);

    for (LRESULT place = 0; place < count; place++) {
        TypeAt(list, place, there);

        if (wcscmp(there, wide)) continue;

        AskList(list, CB_SETCURSEL, place, 0);
        PostMessageW(GetParent(list), WM_COMMAND, MAKEWPARAM(GetDlgCtrlID(list), CBN_SELCHANGE), (LPARAM)list);
        return TRUE;
    }

    return FALSE;
}

// The button with the label, which a walk through the windows of a message looks for.
typedef struct Search {
    wchar_t label[256];
    HWND button;
} Search;

// Notes the window when it is the button. The label of a button can mark a letter with an ampersand.
static BOOL CALLBACK FindButton(HWND window, LPARAM data) {
    Search *search = (Search *)data;
    wchar_t kind[64], text[256];
    GetClassNameW(window, kind, 64);
    TextOf(window, text, 256);

    if (wcscmp(kind, L"Button") || wcscmp(text[0] == L'&' ? text + 1 : text, search->label)) return TRUE;

    search->button = window;
    return FALSE;
}

// Clicks the button in the open message.
static BOOL ClickButton(const char *label) {
    Found found = FindWindows();
    Search search = {.button = NULL};
    Widen(label, search.label, 256);

    if (found.dialogCount) EnumChildWindows(found.dialogs[0], FindButton, (LPARAM)&search);

    // A click by BM_CLICK gets lost while the message is not the active window. This is what a clicked button sends.
    if (search.button) {
        PostMessageW(GetParent(search.button), WM_COMMAND, MAKEWPARAM(GetDlgCtrlID(search.button), BN_CLICKED),
            (LPARAM)search.button);
    }

    return search.button != NULL;
}

// Answers with the texts of the open message. One with a heading tells them only to what asks as a screen reader does.
static void TellMessage(long number) {
    Found found = FindWindows();
    IUIAutomation *reader = NULL;
    IUIAutomationElement *message = NULL;
    IUIAutomationCondition *everything = NULL;
    IUIAutomationElementArray *parts = NULL;
    wchar_t all[4096] = L"";
    int count = 0;
    Text text = {0};
    CoInitializeEx(NULL, COINIT_MULTITHREADED);

    if (found.dialogCount && SUCCEEDED(CoCreateInstance(&CLSID_CUIAutomation, NULL, CLSCTX_INPROC_SERVER,
        &IID_IUIAutomation, (void **)&reader))
        && SUCCEEDED(IUIAutomation_ElementFromHandle(reader, found.dialogs[0], &message))
        && SUCCEEDED(IUIAutomation_CreateTrueCondition(reader, &everything))
        && SUCCEEDED(IUIAutomationElement_FindAll(message, TreeScope_Descendants, everything, &parts)) && parts) {
        IUIAutomationElementArray_get_Length(parts, &count);
    }

    for (int at = 0; at < count; at++) {
        IUIAutomationElement *part = NULL;
        BSTR name = NULL;

        if (SUCCEEDED(IUIAutomationElementArray_GetElement(parts, at, &part))
            && SUCCEEDED(IUIAutomationElement_get_CurrentName(part, &name)) && name
            && wcslen(all) + wcslen(name) + 2 < 4096) {
            wcscat(wcscat(all, name), L"\n");
        }

        SysFreeString(name);

        if (part) IUIAutomationElement_Release(part);
    }

    if (parts) IUIAutomationElementArray_Release(parts);
    if (everything) IUIAutomationCondition_Release(everything);
    if (message) IUIAutomationElement_Release(message);
    if (reader) IUIAutomation_Release(reader);

    AddString(&text, all);
    // The answer is a text of JSON already, so this one loses its quotes.
    text.data[text.length - 1] = 0;
    Reply(number, TRUE, text.data + 1);
    free(text.data);
}

// Brings the window of the app to the front. Windows lets a program do that when an input that this one sent was the
// last of the system, so a key that does nothing goes first.
static void BringToFront(void) {
    char nothing[] = "k135 K135";
    HWND window = FindWindows().window;
    Input(nothing);

    if (window) SetForegroundWindow(window);
}

// The processes that descend from the app, itself first, with their names.
typedef struct Family {
    DWORD numbers[FAMILY_LIMIT];
    ULONGLONG starts[FAMILY_LIMIT];
    wchar_t names[FAMILY_LIMIT][64];
    int count;
} Family;

// The time at which the process started, 0 when it is gone or belongs to the system.
static ULONGLONG StartOf(DWORD number) {
    FILETIME start = {0}, other;
    HANDLE process = number == Process ? ProcessHandle : OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, number);

    if (process) GetProcessTimes(process, &start, &other, &other, &other);

    if (process && process != ProcessHandle) CloseHandle(process);

    return (ULONGLONG)start.dwHighDateTime << 32 | start.dwLowDateTime;
}

// Adds the process of the entry when a process of the family started it. Windows soon gives the number of an ended
// parent to another process, which then starts after the child.
static void AddChild(Family *family, const PROCESSENTRY32W *entry) {
    ULONGLONG start = 0;
    BOOL isChild = FALSE;

    for (int at = 0; at < family->count; at++) {
        if (family->numbers[at] == entry->th32ProcessID) return;

        if (family->numbers[at] == entry->th32ParentProcessID) {
            start = StartOf(entry->th32ProcessID);
            isChild |= start >= family->starts[at];
        }
    }

    if (!isChild || family->count == FAMILY_LIMIT) return;

    family->numbers[family->count] = entry->th32ProcessID;
    family->starts[family->count] = start;
    wcsncpy(family->names[family->count++], entry->szExeFile, 63);
}

// Finds the family of the app.
static void FindFamily(Family *family) {
    PROCESSENTRY32W entry = {.dwSize = sizeof(entry)};
    HANDLE all = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    int before = 0;
    memset(family, 0, sizeof(*family));
    family->numbers[0] = Process;
    family->starts[0] = StartOf(Process);
    family->count = 1;

    while (before != family->count) {
        before = family->count;

        for (BOOL is = Process32FirstW(all, &entry); is; is = Process32NextW(all, &entry)) AddChild(family, &entry);
    }

    CloseHandle(all);
}

// What Windows gives through a function that its headers leave out: the command line of a process.
typedef LONG (WINAPI *ReadProcess)(HANDLE process, int kind, void *data, ULONG size, ULONG *used);
typedef LONG (WINAPI *ChangeProcess)(HANDLE process);

// The function of the name in the library that every program has.
static FARPROC NativeFunction(const char *name) { return GetProcAddress(GetModuleHandleW(L"ntdll.dll"), name); }

// Adds what a process of WebView2 does, such as "renderer", as its command line says it. The one without that is the
// browser itself.
static void AddKind(Text *text, DWORD number) {
    static const wchar_t start[] = L"--type=";
    static union {
        struct { USHORT length, room; wchar_t *text; } line;
        BYTE bytes[65536];
    } data;
    ULONG used;
    HANDLE process = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, number);

    if (!process) return;

    if (!((ReadProcess)(void *)NativeFunction("NtQueryInformationProcess"))(process, 60, &data, sizeof(data), &used)) {
        wchar_t *kind = wcsstr(data.line.text, start);

        if (kind) Add(text, " %.*ls", (int)wcscspn(kind + 7, L" "), kind + 7);
    }

    CloseHandle(process);
}

// Stops the process or lets it go on.
static BOOL Hold(DWORD number, BOOL isHeld) {
    HANDLE process = OpenProcess(PROCESS_SUSPEND_RESUME, FALSE, number);

    if (!process) return FALSE;

    LONG result = ((ChangeProcess)(void *)NativeFunction(isHeld ? "NtSuspendProcess" : "NtResumeProcess"))(process);
    CloseHandle(process);
    return result >= 0;
}

// Answers with the family of the app without itself.
static void TellFamily(long number) {
    static Family family;
    Text line = {0};
    FindFamily(&family);
    Add(&line, "{\"Id\":%ld,\"Value\":\"", number);

    for (int at = 1; at < family.count; at++) {
        Add(&line, "%lu %ls", family.numbers[at], family.names[at]);
        AddKind(&line, family.numbers[at]);
        Add(&line, ";");
    }

    Add(&line, "\"}\n");
    Send(&line);
}

// Ends the app and its family.
static void KillFamily(void) {
    static Family family;
    FindFamily(&family);

    for (int at = 0; at < family.count; at++) {
        HANDLE process = OpenProcess(PROCESS_TERMINATE, FALSE, family.numbers[at]);

        if (process) {
            TerminateProcess(process, 1);
            CloseHandle(process);
        }
    }
}

// Answers with the part of a window at each point, by the codes that windows give to Windows.
static void TellParts(long number, char *points) {
    Text line = {0};
    Add(&line, "{\"Id\":%ld,\"Value\":\"", number);

    for (char *point = strtok(points, " "); point; point = strtok(NULL, " ")) {
        char *rest;
        POINT place;
        DWORD_PTR part = 0;
        place.x = strtol(point, &rest, 10);
        place.y = strtol(rest + 1, NULL, 10);
        SendMessageTimeoutW(WindowFromPoint(place), WM_NCHITTEST, 0, MAKELPARAM(place.x, place.y), SMTO_ABORTIFHUNG,
            1000, &part);
        Add(&line, "%d ", (int)part);
    }

    Add(&line, "\"}\n");
    Send(&line);
}

// Answers with the class of the window at the point.
static void TellKind(long number, const char *point) {
    char *rest, kind[128] = "";
    POINT place;
    place.x = strtol(point, &rest, 10);
    place.y = strtol(rest + 1, NULL, 10);
    GetClassNameA(WindowFromPoint(place), kind, sizeof(kind));
    Reply(number, TRUE, kind);
}

// The packets of the scale: how far the scales reach in steps from the one that Windows recommends, and the present
// one, and the step to set.
typedef struct ReadScale {
    DISPLAYCONFIG_DEVICE_INFO_HEADER header;
    int least, present, most;
} ReadScale;

typedef struct SetScale {
    DISPLAYCONFIG_DEVICE_INFO_HEADER header;
    int step;
} SetScale;

// Sets the scale of the first active display and answers with the step before.
static void ChangeScale(long number, int step) {
    UINT32 pathCount = 8, modeCount = 32;
    DISPLAYCONFIG_PATH_INFO paths[8];
    DISPLAYCONFIG_MODE_INFO modes[32];
    char before[16];
    LONG result = QueryDisplayConfig(QDC_ONLY_ACTIVE_PATHS, &pathCount, paths, &modeCount, modes, NULL);
    ReadScale present = {{READ_SCALE, sizeof(ReadScale), paths[0].sourceInfo.adapterId, paths[0].sourceInfo.id}};
    SetScale change = {{SET_SCALE, sizeof(SetScale), paths[0].sourceInfo.adapterId, paths[0].sourceInfo.id}, step};

    if (!result) result = DisplayConfigGetDeviceInfo(&present.header);

    if (!result) result = DisplayConfigSetDeviceInfo(&change.header);

    snprintf(before, sizeof(before), "%d", present.present);
    Reply(number, !result, result ? "Windows does not set this scale of the display." : before);
}

// Holds the first file that the pattern finds, for which it waits, and answers with its name. The file has to last at
// the pattern only for a moment, so nothing waits between two looks.
static void HoldFile(long number, const char *pattern) {
    wchar_t wide[MAX_PATH], path[MAX_PATH];
    char name[4 * MAX_PATH];
    WIN32_FIND_DATAW found;
    ULONGLONG end = GetTickCount64() + 20000;
    Widen(pattern, wide, MAX_PATH);

    while (HeldFile == INVALID_HANDLE_VALUE && GetTickCount64() < end) {
        HANDLE search = FindFirstFileW(wide, &found);

        if (search == INVALID_HANDLE_VALUE) continue;

        FindClose(search);
        swprintf(path, MAX_PATH, L"%.*ls\\%ls", (int)(wcsrchr(wide, L'\\') - wide), wide, found.cFileName);
        HeldFile = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
    }

    snprintf(name, sizeof(name), "%ls", found.cFileName);
    Reply(number, HeldFile != INVALID_HANDLE_VALUE, HeldFile != INVALID_HANDLE_VALUE ? name : "No file to hold came.");
}

// Turns the contrast theme on or off for the whole machine.
static BOOL SetContrast(BOOL isOn) {
    HIGHCONTRASTW theme = {.cbSize = sizeof(theme), .dwFlags = HCF_AVAILABLE | (isOn ? HCF_HIGHCONTRASTON : 0),
        .lpszDefaultScheme = L"High Contrast Black"};
    return SystemParametersInfoW(SPI_SETHIGHCONTRAST, sizeof(theme), &theme, SPIF_SENDCHANGE);
}

// Tells what the window of the drags does.
static void TellSource(const char *word) {
    Text line = {0};
    Add(&line, "{\"Source\":\"%s\"}\n", word);
    Send(&line);
}

// The data of the dragged file, as Explorer gives it.
static HRESULT FileData(HWND window, IDataObject **data) {
    PIDLIST_ABSOLUTE place = NULL;
    PCUITEMID_CHILD child;
    IShellFolder *folder = NULL;
    HRESULT result = SHParseDisplayName(Dragged, NULL, &place, 0, NULL);

    if (SUCCEEDED(result)) result = SHBindToParent(place, &IID_IShellFolder, (void **)&folder, &child);

    if (SUCCEEDED(result)) {
        result = IShellFolder_GetUIObjectOf(folder, window, 1, &child, &IID_IDataObject, NULL, (void **)data);
    }

    if (folder) IShellFolder_Release(folder);

    CoTaskMemFree(place);
    return result;
}

// The data of the dragged text.
static HRESULT TextData(IDataObject **data) {
    size_t size = (wcslen(Dragged) + 1) * sizeof(wchar_t);
    FORMATETC format = {CF_UNICODETEXT, NULL, DVASPECT_CONTENT, -1, TYMED_HGLOBAL};
    STGMEDIUM medium = {.tymed = TYMED_HGLOBAL, .hGlobal = GlobalAlloc(GMEM_MOVEABLE, size)};
    HRESULT result = SHCreateDataObject(NULL, 0, NULL, NULL, &IID_IDataObject, (void **)data);
    memcpy(GlobalLock(medium.hGlobal), Dragged, size);
    GlobalUnlock(medium.hGlobal);
    return SUCCEEDED(result) ? IDataObject_SetData(*data, &format, &medium, TRUE) : result;
}

// Takes the messages of the window of the drags: an order to show or to hide it, and a press, which starts the drag.
static LRESULT CALLBACK TakeSourceMessage(HWND window, UINT message, WPARAM word, LPARAM place) {
    if (message == SHOW_SOURCE) {
        int size = (int)word;
        SetWindowPos(window, HWND_TOPMOST, (short)LOWORD(place), (short)HIWORD(place), size, size,
            SWP_NOACTIVATE | (size ? SWP_SHOWWINDOW : SWP_HIDEWINDOW));
        UpdateWindow(window);
        TellSource(size ? "ready" : "hidden");
        return 0;
    }

    if (message == WM_LBUTTONDOWN) {
        IDataObject *data = NULL;
        DWORD effect = 0;

        if (SUCCEEDED(IsText ? TextData(&data) : FileData(window, &data))) {
            SHDoDragDrop(window, data, NULL, DROPEFFECT_COPY | DROPEFFECT_LINK, &effect);
        }

        if (data) IDataObject_Release(data);

        TellSource("ended");
        return 0;
    }

    return DefWindowProcW(window, message, word, place);
}

// Runs the window of the drags on a thread of its own, because a drag holds its thread.
static DWORD WINAPI RunSource(void *data) {
    MSG message;
    WNDCLASSW kind = {.lpfnWndProc = TakeSourceMessage, .hInstance = GetModuleHandleW(NULL),
        .lpszClassName = L"Drag source", .hbrBackground = (HBRUSH)(COLOR_HIGHLIGHT + 1),
        .hCursor = LoadCursorW(NULL, IDC_ARROW)};
    OleInitialize(NULL);
    RegisterClassW(&kind);
    Source = CreateWindowExW(WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST, kind.lpszClassName, L"", WS_POPUP, 0,
        0, 1, 1, NULL, NULL, kind.hInstance, NULL);
    SetEvent((HANDLE)data);

    while (GetMessageW(&message, NULL, 0, 0)) {
        TranslateMessage(&message);
        DispatchMessageW(&message);
    }

    return 0;
}

// Shows the window of the drags with the value, or hides it.
static void ShowSource(const char *order) {
    int left, top, size, used = 0;
    char kind[8];

    if (!Source) {
        HANDLE isOpen = CreateEventW(NULL, TRUE, FALSE, NULL);
        CreateThread(NULL, 0, RunSource, isOpen, 0, NULL);
        WaitForSingleObject(isOpen, INFINITE);
    }

    if (sscanf(order, "%d %d %d %7s %n", &left, &top, &size, kind, &used) < 4) return;

    IsText = !strcmp(kind, "text");
    Widen(order + used, Dragged, 4096);
    PostMessageW(Source, SHOW_SOURCE, size, MAKELPARAM(left, top));
}

// Tells of the windows of the process from now on.
static void Watch(DWORD process) {
    ProcessHandle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, process);
    Process = process;
}

// Brings the minimized window back.
static void Restore(void) {
    HWND window = FindWindows().window;
    DWORD_PTR answer;
    SendMessageTimeoutW(window, WM_SYSCOMMAND, SC_RESTORE, 0, SMTO_ABORTIFHUNG, 5000, &answer);

    if (GetForegroundWindow() != window) BringToFront();
}

// Closes the held file.
static void CloseFile(void) {
    CloseHandle(HeldFile);
    HeldFile = INVALID_HANDLE_VALUE;
}

// Takes the order with the letter and the number.
static void TakeOrder(char letter, long number, char *rest) {
    if (letter == 'H') { TellParts(number, rest); return; }
    if (letter == 'N') { TellKind(number, rest); return; }
    if (letter == 'P') { TellFamily(number); return; }
    if (letter == 'G') { ChangeScale(number, atoi(rest)); return; }
    if (letter == 'C') { Judge(number, SelectFile(rest), "No dialog for a file is open."); return; }
    if (letter == 'B') { Judge(number, ClickButton(rest), "No message with this button is open."); return; }
    if (letter == 'T') { Judge(number, ChooseType(rest), "No open dialog offers this type of files."); return; }
    if (letter == 'Z') { Judge(number, Hold(atoi(rest), TRUE), "Windows does not stop the process."); return; }
    if (letter == 'Y') { Judge(number, Hold(atoi(rest), FALSE), "The process does not go on."); return; }
    if (letter == 'V') { Judge(number, SetContrast(atoi(rest)), "Windows keeps its theme."); return; }
    if (letter == 'Q') { TellMessage(number); return; }
    if (letter == 'O') { HoldFile(number, rest); return; }

    if (letter == 'W') Watch(strtoul(rest, NULL, 10));
    else if (letter == 'M') ShowWindowAsync(FindWindows().window, SW_MINIMIZE);
    else if (letter == 'R') Restore();
    else if (letter == 'X') CloseFile();
    else if (letter == 'I') Input(rest);
    else if (letter == 'S') Settle();
    else if (letter == 'F') BringToFront();
    else if (letter == 'K') KillFamily();
    else if (letter == 'D') ShowSource(rest);

    Reply(number, TRUE, "null");
}

int main(void) {
    static char line[65536];
    InitializeCriticalSection(&Writing);
    InitializeCriticalSection(&Looking);
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    // Windows Server moves only an outline until the release. Windows for users moves the window itself.
    SystemParametersInfoW(SPI_SETDRAGFULLWINDOWS, TRUE, NULL, 0);
    CreateThread(NULL, 0, KeepLooking, NULL, 0, NULL);

    while (fgets(line, sizeof(line), stdin)) {
        char *rest;
        line[strcspn(line, "\r\n")] = 0;
        long number = strtol(line + 1, &rest, 10);
        TakeOrder(line[0], number, *rest ? rest + 1 : rest);
    }

    return 0;
}