import csv, re, time, collections
from common import gmail

g = gmail()
Q = "unsubscribe OR category:promotions OR category:social OR category:updates"
MAX = 20000

ids, tok = [], None
while len(ids) < MAX:
    r = g.users().messages().list(userId="me", q=Q, maxResults=500, pageToken=tok).execute()
    ids += [m["id"] for m in r.get("messages", [])]
    tok = r.get("nextPageToken")
    if not tok:
        break
print(len(ids), "messages à analyser")

stats = collections.defaultdict(lambda: {"n": 0, "size": 0, "unsub": "", "post": False, "subj": ""})

def cb(_, resp, err):
    if err:
        return
    h = {x["name"].lower(): x["value"] for x in resp["payload"]["headers"]}
    m = re.search(r"([\w.+-]+@[\w.-]+)", h.get("from", ""))
    s = stats[m.group(1).lower() if m else h.get("from", "?")]
    s["n"] += 1
    s["size"] += resp.get("sizeEstimate", 0)
    s["subj"] = h.get("subject", "")[:60]
    if h.get("list-unsubscribe"):
        s["unsub"] = h["list-unsubscribe"]
        s["post"] = "list-unsubscribe-post" in h

for i in range(0, len(ids), 25):
    b = g.new_batch_http_request(callback=cb)
    for mid in ids[i:i+25]:
        b.add(g.users().messages().get(
            userId="me", id=mid, format="metadata",
            metadataHeaders=["From", "Subject", "List-Unsubscribe", "List-Unsubscribe-Post"]))
    b.execute()
    time.sleep(0.5)

rows = sorted(stats.items(), key=lambda kv: -kv[1]["size"])
with open("senders.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["sender", "n", "size_mb", "subject", "unsub", "post", "decision"])
    for k, v in rows:
        w.writerow([k, v["n"], round(v["size"] / 1e6, 1), v["subj"], v["unsub"], v["post"], ""])
print("senders.csv écrit")