# Gmail Cleaning Agent

Scripts Python pour nettoyer une boîte Gmail : inventaire des expéditeurs, classification par LLM (OpenRouter), désabonnement et mise à la corbeille, avec restauration possible.

Seuls les **en-têtes** des mails (expéditeur, sujet, lien de désabonnement) sont lus. Le corps des mails n'est jamais envoyé au LLM. Les mails sont mis en **corbeille** (récupérables 30 jours) par les scripts, jamais supprimés définitivement.

## Prérequis

- Python 3.10+
- Un compte Google et un projet Google Cloud
- Une clé API [OpenRouter](https://openrouter.ai) (modèles `:free` possibles)
- Un backup Gmail (Google Takeout) avant toute suppression

## Installation

```bash
git clone https://github.com/tlerue/gmail-email-cleaning.git
cd gmail-email-cleaning
python3 -m venv .venv
source .venv/bin/activate
python -m pip install google-api-python-client google-auth-oauthlib requests
```

## Configuration Google API (une seule fois)

1. https://console.cloud.google.com → créer un projet
2. « API et services » → activer la **Gmail API**
3. Écran de consentement OAuth → **Externe** → ajouter ton adresse dans **Utilisateurs test**
4. Identifiants → Créer → **ID client OAuth** → Application de bureau → télécharger le JSON
5. Renommer le fichier en `credentials.json` et le placer à la racine du projet

Au premier lancement, le navigateur s'ouvre pour l'autorisation. Écran « Google n'a pas validé cette appli » : Paramètres avancés → Accéder à l'appli.
En mode Test, le jeton expire après 7 jours : supprimer `token.json` et relancer.

## Procédure complète, étape par étape

### Étape 0 : noter l'état initial

Relever les valeurs sur https://one.google.com/storage (Gmail, Drive, Photos, total) pour comparer après.

### Étape 1 : backup Google Takeout

1. https://takeout.google.com → **Tout désélectionner** → cocher **Mail**
2. Export unique, `.zip`, lien par e-mail
3. Télécharger et décompresser : les fichiers `.mbox` sont dans `Takeout/Mail/`
4. Vérifier le backup : l'ouvrir dans Thunderbird (extension ImportExportTools NG → Importer un fichier mbox) et contrôler quelques mails anciens avec pièces jointes
5. Copier le dossier `Takeout` sur un disque externe ou un autre stockage

**Ne pas continuer tant que le backup n'est pas vérifié.**

### Étape 2 : préparer l'environnement

```bash
cd ~/gmail-agent
source .venv/bin/activate
export OPENROUTER_API_KEY="sk-or-..."
```

### Étape 3 : inventaire des expéditeurs

```bash
python scan.py
```

Produit `senders.csv`, trié par poids décroissant. Le nombre de mails analysés se règle avec `MAX` dans `scan.py`.

Sauvegarder le fichier (relancer `scan.py` l'écrase) :

```bash
cp senders.csv senders_v1.csv
```

### Étape 4 : classification par le LLM

```bash
python classify.py
```

Remplit la colonne `decision` avec `drop` ou `keep` (en cas de doute : `keep`).

### Étape 5 : relecture manuelle

Ouvrir `senders.csv` (Numbers, Excel) et corriger la colonne `decision` : valeurs exactes `drop` ou `keep`, en minuscules, sans espace. Enregistrer au format **CSV** (Numbers : Fichier → Exporter vers → CSV), sous le nom `senders.csv`.

### Étape 6 : simulation

```bash
DRY=1 python act.py
```

Rien n'est modifié. Contrôler les expéditeurs listés et le nombre de mails par expéditeur.

### Étape 7 : exécution réelle

```bash
DRY=0 python act.py
```

Pour chaque ligne `drop` :
- désabonnement automatique si l'expéditeur supporte le one-click (RFC 8058)
- sinon affichage d'un lien `MANUEL ->` à ouvrir soi-même
- mise en corbeille de tous les mails de l'expéditeur

Ne jamais cliquer sur un lien de désabonnement d'un expéditeur inconnu : le marquer en spam à la place.

### Étape 8 : vérifier la corbeille dans Gmail

Ouvrir **Corbeille** et contrôler qu'aucun mail important ne s'y trouve.

Si un mail à garder a été supprimé par erreur, restaurer :

```bash
DRY=1 python restore.py   # simulation
DRY=0 python restore.py   # restauration
```

Puis corriger `decision` en `keep` dans `senders.csv` pour les expéditeurs concernés.

### Étape 9 : nettoyage complémentaire depuis Gmail (optionnel)

Dans la barre de recherche Gmail : sélectionner tout, puis « Sélectionner toutes les conversations », puis Corbeille.

```
category:promotions older_than:6m
category:social older_than:6m
category:forums older_than:6m
category:updates older_than:6m
larger:5M
in:drafts larger:1M
```

Vérifier `category:updates` avant : les factures et confirmations de commande y atterrissent parfois.

### Étape 10 : libérer l'espace

L'espace n'est libéré qu'au vidage définitif :

1. Gmail → **Corbeille** → **Vider la corbeille maintenant**
2. Gmail → **Spam** → **Supprimer tous
