import csv, json, os, requests

MODEL = "meta-llama/llama-3.3-70b-instruct:free"  # ou n'importe quel modèle ":free" / payant sur openrouter.ai/models
KEY = os.environ["OPENROUTER_API_KEY"]

rows = list(csv.DictReader(open("senders.csv")))

def ask(chunk):
    items = [{"sender": r["sender"], "n": r["n"], "subject": r["subject"]} for r in chunk]
    prompt = (
        "Tu tries des expéditeurs d'e-mails. Pour chacun, réponds 'drop' (newsletter, promo, "
        "marketing, notification sociale sans valeur) ou 'keep' (banque, impôts, santé, admin, "
        "factures, personnes réelles, employeur, achats à conserver). En cas de doute : 'keep'. "
        "Réponds UNIQUEMENT par un objet JSON {sender: decision}, sans markdown.\n"
        + json.dumps(items, ensure_ascii=False))
    r = requests.post("https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {KEY}"},
        json={"model": MODEL, "messages": [{"role": "user", "content": prompt}]}, timeout=120)
    txt = r.json()["choices"][0]["message"]["content"].strip().strip("`").removeprefix("json").strip()
    return json.loads(txt)

for i in range(0, len(rows), 60):
    chunk = rows[i:i+60]
    try:
        res = ask(chunk)
    except Exception as e:
        print("lot ignoré:", e)
        continue
    for r in chunk:
        r["decision"] = res.get(r["sender"], "keep")

with open("senders.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
print("classification terminée")