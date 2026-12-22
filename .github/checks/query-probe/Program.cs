// Trial probe for #161: ways for the page to get a synchronous answer from the app in Photino.NET.
// Modes: listener (HttpListener on loopback with a per-launch token, as the trial host does plus the token),
// scheme-app (Photino custom scheme "app"), scheme-http (Photino custom scheme handler for "http", Windows only).
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using Photino.NET;

internal static class Probe {
    private static readonly Stopwatch _clock = Stopwatch.StartNew();
    private static long _lastProgress;
    private static string _phase = "start";

    private static void Log(string text) {
        Console.WriteLine($"QP {_clock.ElapsedMilliseconds,7} ms | {text}");
        Console.Out.Flush();
    }

    private static void Progress(string phase) {
        _phase = phase;
        Interlocked.Exchange(ref _lastProgress, _clock.ElapsedMilliseconds);
    }

    [STAThread]
    public static int Main(string[] args) {
        string mode = args.Length > 0 ? args[0] : "listener";
        string token = Convert.ToHexString(RandomNumberGenerator.GetBytes(16));
        Log($"mode {mode} on {Environment.OSVersion}, .NET {Environment.Version}");
        Worker app = new("app");
        Worker sender = new("sender");
        int answered = 0;
        int reports = 0;
        string Answer(string query) {
            Interlocked.Increment(ref answered);
            Interlocked.Exchange(ref _lastProgress, _clock.ElapsedMilliseconds);
            return app.Run(() => "A:" + query);
        }

        PhotinoWindow window = new() {
            Title = "Query probe " + mode,
            Width = 800,
            Height = 600,
            UseOsDefaultSize = false,
            Centered = true,
            LogVerbosity = 0,
        };
        Progress("load");
        StartWatchdog();

        window.RegisterWebMessageReceivedHandler((_, message) => {
            if (message == "policy:request") {
                app.Post(() => window.SendWebMessage("policy:" + PolicyJson));
            } else if (message.StartsWith("report:", StringComparison.Ordinal)) {
                app.Post(() => reports++);
            } else if (message == "reports-done") {
                app.Post(() => window.SendWebMessage("reports:" + reports));
            } else if (message.StartsWith("ping:", StringComparison.Ordinal)) {
                app.Post(() => window.SendWebMessage("pong:" + message[5..]));
            } else if (message == "kick:safe") {
                Progress("contention-safe");
                app.Post(() => {
                    Thread.Sleep(300);
                    sender.Post(() => window.SendWebMessage("kicked"));
                });
            } else if (message == "kick:raw") {
                Progress("contention-raw");
                app.Post(() => {
                    Thread.Sleep(300);
                    window.SendWebMessage("kicked");
                });
            } else if (message.StartsWith("result:", StringComparison.Ordinal)) {
                Progress("after-result");
                Log("RESULT " + message[7..]);
            } else if (message.StartsWith("phase:", StringComparison.Ordinal)) {
                Progress(message[6..]);
                Log("PHASE " + message[6..]);
            } else if (message == "done") {
                Log($"DONE answered={answered}");
                Environment.Exit(0);
            } else if (message.StartsWith("fail:", StringComparison.Ordinal)) {
                Log("PAGE FAILED " + message[5..]);
                Environment.Exit(1);
            } else {
                Log("message " + message);
            }
        });

        string askKind;
        string start;

        if (mode.StartsWith("listener", StringComparison.Ordinal)) {
            askKind = "post";
            int port = FreePort();
            string root = $"http://{(mode == "listener-ip" ? "127.0.0.1" : "localhost")}:{port}/";
            HttpListener listener = new();
            listener.Prefixes.Add(root);
            listener.Start();
            _ = Task.Run(async () => {
                while (true) {
                    HttpListenerContext context = await listener.GetContextAsync();
                    _ = Task.Run(() => ServeListener(context, token, Answer));
                }
            });
            CheckToken(root, token);
            start = root + "index.html";
        } else {
            askKind = "get";
            string scheme = mode == "scheme-http" ? "http" : "app";
            window.RegisterCustomSchemeHandler(scheme, (object _, string _, string url, out string contentType) => {
                (byte[] body, string type) = Respond(new Uri(url), askKind, token, Answer);
                contentType = type;
                return new MemoryStream(body);
            });
            start = scheme == "http" ? "http://app.localhost/index.html" : "app://localhost/index.html";
        }

        Page = PageTemplate.Replace("__MODE__", mode).Replace("__ASK__", askKind).Replace("__TOKEN__", token);
        Log("load " + start);
        window.Load(new Uri(start));
        window.WaitForClose();
        return 0;
    }

    private static string Page = "";

    private const string PolicyJson =
        "{\"Keys\":[\"Control|LetterT\",\"Control|LetterW\",\"Control,Shift|LetterT\",\"Alt|Left\"]}";

    private static void StartWatchdog() {
        Thread watchdog = new(() => {
            while (true) {
                Thread.Sleep(500);
                long idle = _clock.ElapsedMilliseconds - Interlocked.Read(ref _lastProgress);

                if (idle > 20000) {
                    Log($"STUCK in phase {_phase} for {idle} ms");
                    Environment.Exit(3);
                }
            }
        }) { IsBackground = true };
        watchdog.Start();
    }

    private static int FreePort() {
        using TcpListener probe = new(IPAddress.Loopback, 0);
        probe.Start();
        return ((IPEndPoint)probe.LocalEndpoint).Port;
    }

    private static void CheckToken(string root, string token) {
        using HttpClient client = new();
        HttpResponseMessage without = client.PostAsync(root + "ask", new StringContent("x")).GetAwaiter().GetResult();
        HttpRequestMessage request = new(HttpMethod.Post, root + "ask") { Content = new StringContent("x") };
        request.Headers.Add("X-Token", token);
        HttpResponseMessage with = client.Send(request);
        Log($"TOKEN another process without the token gets {(int)without.StatusCode}, with it {(int)with.StatusCode}");
    }

    private static (byte[] Body, string Type) Respond(Uri url, string askKind, string token,
        Func<string, string> answer) {
        switch (url.AbsolutePath) {
            case "/index.html":
                return (Encoding.UTF8.GetBytes(Page), "text/html");
            case "/mod.js":
                return (Encoding.UTF8.GetBytes("export const value = 42;\n"), "text/javascript");
            case "/ask":
                string query = Uri.UnescapeDataString(url.Query.StartsWith("?q=", StringComparison.Ordinal)
                    ? url.Query[3..] : "");
                return (Encoding.UTF8.GetBytes(answer(query)), "text/plain");
            default:
                return (Encoding.UTF8.GetBytes("not found " + url), "text/plain");
        }
    }

    private static void ServeListener(HttpListenerContext context, string token, Func<string, string> answer) {
        using HttpListenerResponse response = context.Response;
        string path = context.Request.Url?.AbsolutePath ?? "";

        if (path == "/ask") {
            if (context.Request.Headers["X-Token"] != token) {
                response.StatusCode = 403;
                return;
            }

            using StreamReader reader = new(context.Request.InputStream, Encoding.UTF8);
            byte[] body = Encoding.UTF8.GetBytes(answer(reader.ReadToEnd()));
            response.ContentType = "text/plain";
            response.OutputStream.Write(body);
            return;
        }

        (byte[] page, string type) = Respond(context.Request.Url!, "post", token, answer);
        response.ContentType = type;
        response.OutputStream.Write(page);
    }

    private sealed class Worker {
        private readonly BlockingCollection<Action> _queue = new();

        public Worker(string name) {
            Thread thread = new(() => {
                foreach (Action action in _queue.GetConsumingEnumerable()) {
                    action();
                }
            }) { IsBackground = true, Name = name };
            thread.Start();
        }

        public void Post(Action action) => _queue.Add(action);

        public T Run<T>(Func<T> work) {
            TaskCompletionSource<T> done = new(TaskCreationOptions.RunContinuationsAsynchronously);
            _queue.Add(() => {
                try {
                    done.SetResult(work());
                } catch (Exception error) {
                    done.SetException(error);
                }
            });
            return done.Task.GetAwaiter().GetResult();
        }
    }

    private const string PageTemplate = """
<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Query probe</title></head>
<body><p id="status">probing</p>
<script type="application/json" id="config">{"mode":"__MODE__","ask":"__ASK__","token":"__TOKEN__"}</script>
<script type="module">
const config = JSON.parse(document.getElementById("config").textContent);
const host = window.external;
const send = message => host.sendMessage(message);
const waiting = new Map();
const prefixWaiters = new Map();
host.receiveMessage(message => {
    const resolve = waiting.get(message);
    if (resolve) { waiting.delete(message); resolve(); return; }
    for (const [prefix, done] of prefixWaiters) {
        if (message.startsWith(prefix)) { prefixWaiters.delete(prefix); done(message.slice(prefix.length)); return; }
    }
});
const keyNames = { KeyT: "LetterT", KeyW: "LetterW", Tab: "Tab", ArrowLeft: "Left" };
const chords = [["t", "KeyT", { ctrlKey: true }], ["q", "KeyQ", { ctrlKey: true }], ["Tab", "Tab", {}],
    ["ArrowLeft", "ArrowLeft", { altKey: true }]];
async function policyPhase(out) {
    const policy = JSON.parse(await new Promise(resolve => {
        prefixWaiters.set("policy:", resolve);
        send("policy:request");
    }));
    const taken = new Set(policy.Keys);
    const listener = event => {
        const held = [event.ctrlKey && "Control", event.shiftKey && "Shift", event.altKey && "Alt",
            event.metaKey && "Command"].filter(Boolean).join(",");
        const chord = held + "|" + (keyNames[event.code] ?? "Other");
        const cancels = taken.has(chord);
        if (cancels) event.preventDefault();
        send("report:" + chord + "|" + cancels);
    };
    document.addEventListener("keydown", listener, true);
    let prevented = 0;
    const times = [];
    for (let i = 0; i < 200; i++) {
        const [key, code, held] = chords[i % 4];
        const event = new KeyboardEvent("keydown", { key, code, ...held, bubbles: true, cancelable: true });
        const s = performance.now();
        document.body.dispatchEvent(event);
        times.push(performance.now() - s);
        if (event.defaultPrevented) prevented++;
    }
    document.removeEventListener("keydown", listener, true);
    const received = await new Promise(resolve => {
        prefixWaiters.set("reports:", resolve);
        send("reports-done");
    });
    const batchStart = performance.now();
    for (let i = 0; i < 1000; i++) {
        const [key, code, held] = chords[i % 4];
        const event = new KeyboardEvent("keydown", { key, code, ...held, bubbles: true, cancelable: true });
        const name = (event.ctrlKey ? "Control" : "") + "|" + (keyNames[event.code] ?? "Other");
        if (taken.has(name)) event.preventDefault();
    }
    const decideMicroseconds = Math.round((performance.now() - batchStart) * 1000 / 1000 * 1000) / 1000;
    out.policy = { ...stats(times), prevented, expectedPrevented: 100, reportsReceived: Number(received),
        decideMicroseconds };
}
function ask(query) {
    const request = new XMLHttpRequest();
    if (config.ask === "post") {
        request.open("POST", "ask", false);
        request.setRequestHeader("X-Token", config.token);
        request.send(query);
    } else {
        request.open("GET", "ask?q=" + encodeURIComponent(query), false);
        request.send();
    }
    if (request.status !== 200) throw new Error("status " + request.status + " " + request.responseText);
    return request.responseText;
}
function stats(values) {
    const sorted = [...values].sort((a, b) => a - b);
    const n = sorted.length;
    const round = v => Math.round(v * 1000) / 1000;
    return { n, median: round(sorted[n >> 1]), p95: round(sorted[Math.floor(n * 0.95)]), max: round(sorted[n - 1]),
        mean: round(sorted.reduce((s, v) => s + v, 0) / n) };
}
const query = JSON.stringify({ Kind: "Query", Version: 1, Query: { Kind: "KeyPressed", Key: "LetterT",
    Modifiers: ["Control"] } });
async function main() {
    const out = { mode: config.mode, href: location.href, agent: navigator.userAgent };
    out.sharedArrayBuffer = typeof SharedArrayBuffer;
    out.crossOriginIsolated = self.crossOriginIsolated;
    try {
        const shared = new SharedArrayBuffer(4);
        out.atomicsWait = Atomics.wait(new Int32Array(shared), 0, 0, 1);
    } catch (error) { out.atomicsWait = String(error); }
    try { out.moduleImport = (await import("./mod.js")).value; } catch (error) { out.moduleImport = String(error); }
    try { out.fetchStatus = (await fetch("mod.js")).status; } catch (error) { out.fetchStatus = String(error); }
    send("phase:policy");
    try { await policyPhase(out); } catch (error) { out.policyError = String(error) + " | " + String(error.stack); }
    send("phase:sync");
    try {
        for (let i = 0; i < 20; i++) ask(query);
        const times = [];
        let wrong = 0;
        const batchStart = performance.now();
        for (let i = 0; i < 300; i++) {
            const q = query + i;
            const s = performance.now();
            const a = ask(q);
            times.push(performance.now() - s);
            if (a !== "A:" + q) wrong++;
        }
        out.syncBatchMeanMs = Math.round((performance.now() - batchStart) / 300 * 1000) / 1000;
        out.sync = stats(times);
        out.syncWrongAnswers = wrong;
        send("phase:in-event");
        let prevented = 0;
        const eventTimes = [];
        const listener = event => { if (ask(query).startsWith("A:")) event.preventDefault(); };
        document.addEventListener("keydown", listener, true);
        for (let i = 0; i < 50; i++) {
            const event = new KeyboardEvent("keydown", { key: "t", code: "KeyT", ctrlKey: true, bubbles: true,
                cancelable: true });
            const s = performance.now();
            document.body.dispatchEvent(event);
            eventTimes.push(performance.now() - s);
            if (event.defaultPrevented) prevented++;
        }
        document.removeEventListener("keydown", listener, true);
        out.inEvent = { ...stats(eventTimes), prevented };
    } catch (error) { out.syncError = String(error) + " | " + String(error && error.stack); }
    send("phase:async");
    const trips = [];
    for (let i = 0; i < 100; i++) {
        const s = performance.now();
        await new Promise(resolve => { waiting.set("pong:" + i, resolve); send("ping:" + i); });
        trips.push(performance.now() - s);
    }
    out.asyncRoundTrip = stats(trips);
    const policy = new Set();
    for (const key of ["LetterT", "LetterW", "Tab", "Digit1", "Digit2", "Digit3", "Digit4", "Digit5", "Digit6",
        "Digit7", "Digit8", "Digit9", "OpenBracket", "CloseBracket", "Left", "Right"]) {
        for (const held of ["Control", "Control,Shift", "Command", "Command,Shift", "Alt"]) policy.add(held + "|" + key);
    }
    const keys = ["Control|LetterT", "Alt|LetterQ", "Command,Shift|OpenBracket", "|Other"];
    let hits = 0;
    const lookupStart = performance.now();
    for (let i = 0; i < 200000; i++) { if (policy.has(keys[i & 3])) hits++; }
    out.policyLookupMicroseconds = Math.round((performance.now() - lookupStart) * 1000 / 200000 * 1000) / 1000;
    out.policyHits = hits;
    send("result:" + JSON.stringify(out));
    if (!out.syncError) {
        send("kick:safe");
        await new Promise(resolve => setTimeout(resolve, 50));
        const safe = ask(query);
        send("phase:contention-safe passed " + (safe === "A:" + query));
        await new Promise(resolve => { waiting.set("kicked", resolve); });
        send("kick:raw");
        await new Promise(resolve => setTimeout(resolve, 50));
        const raw = ask(query);
        send("phase:contention-raw passed " + (raw === "A:" + query));
        await new Promise(resolve => { waiting.set("kicked", resolve); });
    }
    send("done");
}
main().catch(error => send("fail:" + String(error) + " | " + String(error && error.stack)));
</script></body></html>
""";
}
