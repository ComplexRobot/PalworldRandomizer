# Trial for #307, never landed. Usage: python3 -B tcc_digest.py <tcc.log>
# Groups tccd's AUTHREQ lines by message id and prints, for the Accessibility requests, the count per answer and the
# full lines of every request whose answer was not authValue=2, then the System Events lines that name -25211.
import re
import sys
from collections import Counter, defaultdict

MESSAGE = re.compile(r"msgID=([0-9.]+)")
SERVICE = re.compile(r"service=(kTCCService\w+)")
ANSWER = re.compile(r"authValue=(\d+)")
SHOWN_REFUSALS = 30

lines = open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
requests: dict[str, list[str]] = defaultdict(list)

for line in lines:
    found = MESSAGE.search(line)

    if found and "AUTHREQ" in line:
        requests[found.group(1)].append(line)

answers: Counter[tuple[str, str]] = Counter()
refusals = []

for message, group in requests.items():
    text = "\n".join(group)
    service = SERVICE.search(text)
    answer = ANSWER.search(" ".join(line for line in group if "AUTHREQ_RESULT" in line))
    key = (service.group(1) if service else "?", answer.group(1) if answer else "?")
    answers[key] += 1

    if key[0] in ("kTCCServiceAccessibility", "kTCCServiceAppleEvents") and key[1] != "2":
        refusals.append(group)

print("requests per service and answer:")

for (service, answer), count in sorted(answers.items()):
    print(f"  {service} authValue={answer}: {count}")

print(f"Accessibility and Apple Events requests not answered 2: {len(refusals)}; first {SHOWN_REFUSALS}:")

for group in refusals[:SHOWN_REFUSALS]:
    print("----")
    print("\n".join(line[:900] for line in group))

print("System Events lines naming 25211 or assistive access:")

for line in lines:
    if "System Events" in line and ("25211" in line or "assistive" in line):
        print(line[:600])
