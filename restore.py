import csv, os
from common import gmail

DRY = os.environ.get("DRY", "1") == "1"
g = gmail()

for row in csv.DictReader(open("senders.csv")):
    if row["decision"] != "drop":
        continue
    ids, tok = [], None
    while True:
        r = g.users().messages().list(userId="me", q=f"from:{row['sender']} in:trash",
                                      maxResults=500, pageToken=tok).execute()
        ids += [m["id"] for m in r.get("messages", [])]
        tok = r.get("nextPageToken")
        if not tok:
            break
    if ids and not DRY:
        for i in range(0, len(ids), 1000):
            g.users().messages().batchModify(
                userId="me", body={"ids": ids[i:i+1000], "removeLabelIds": ["TRASH"]}).execute()
    print(row["sender"], "|", len(ids), "mails")
print("DRY-RUN" if DRY else "Restauration terminée")