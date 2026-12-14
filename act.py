import csv, re, os, requests
from common import gmail

DRY = os.environ.get("DRY", "1") == "1"   # DRY=0 pour exécuter pour de vrai
g = gmail()

def unsubscribe(row):
    links = re.findall(r"<([^>]+)>", row["unsub"])
    https = [l for l in links if l.startswith("https://")]
    mailto = [l for l in links if l.startswith("mailto:")]
    if https and row["post"] == "True":
        if not DRY:
            requests.post(https[0], data="List-Unsubscribe=One-Click", timeout=20,
                          headers={"Content-Type": "application/x-www-form-urlencoded"})
        return "one-click"
    if https:
        print("   MANUEL ->", https[0])
        return "lien manuel"
    if mailto:
        print("   MANUEL (mailto) ->", mailto[0])
        return "mailto manuel"
    return "aucun lien"

def trash_all(sender):
    ids, tok = [], None
    while True:
        r = g.users().messages().list(userId="me", q=f"from:{sender}", maxResults=500, pageToken=tok).execute()
        ids += [m["id"] for m in r.get("messages", [])]
        tok = r.get("nextPageToken")
        if not tok:
            break
    if not DRY:
        for i in range(0, len(ids), 1000):
            g.users().messages().batchModify(
                userId="me", body={"ids": ids[i:i+1000], "addLabelIds": ["TRASH"]}).execute()
    return len(ids)

for row in csv.DictReader(open("senders.csv")):
    if row["decision"] != "drop":
        continue
    print(row["sender"], "|", unsubscribe(row), "|", trash_all(row["sender"]), "mails")
print("DRY-RUN, rien n'a été modifié" if DRY else "Terminé. Vide la corbeille dans Gmail.")