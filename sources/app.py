import os # utilisé pour les chemins de fichiers et dossiers
import re #utile pour  vérifier  un montant ou un en-tête sur un fichier importé
import csv #permet de lire le fichiers CSV
import secrets #permet de comparer des valeurs de sécurité
import json #utilisé pour envoyer les réponses de la clé API
import sqlite3 #permet de communiquer avec notre base de données sqlite
import uuid #utilisé  pour donner un nom temporaire unique à un fichier importé
from urllib import error, request as requete_url #permet d’envoyer des requêtes http vers l'API
from datetime import date, datetime # sert à manipuler des dates, comme la date du jour

import pdfplumber #bibliothèque permettant de prendre les informations voulu sur un fichier pdf
from dotenv import load_dotenv
from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for

DOSSIER_APP = os.path.dirname(__file__)
load_dotenv(os.path.join(DOSSIER_APP, ".env"), override=True)
CHEMIN_BDD = os.path.join(DOSSIER_APP, "budgetmind.db")
DOSSIER_ENVOIS = os.path.join(DOSSIER_APP, "uploads")
EXTENSIONS_IMPORT_AUTORISEES = {".pdf", ".csv", ".txt"}
MODELE_IA = "openrouter/auto"
TAILLE_MAX_IMPORT = 10 * 1024 * 1024

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY") or os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = TAILLE_MAX_IMPORT
os.makedirs(DOSSIER_ENVOIS, exist_ok=True)
# Centralise les messages d'erreur et de succes  pour guider l'utilisateur, cela permet egalement de centraliser l'ensemble des messages d'erreurs
MESSAGES = { 
    "pas_de_donnees": "Ajoute quelques operations pour recevoir des recommandations utiles.",
    "pas_de_fichier": "Aucun fichier selectionne.",
    "format_non_supporte": "Format non supporte. Utilise un fichier PDF, CSV ou TXT.",
    "import_impossible": "Impossible d extraire des operations depuis ce fichier.",
    "import_erreur": "Le fichier n a pas pu etre traite.",
    "import_aucune_nouvelle_operation": "Aucune nouvelle operation a importer.",
    "montant_invalide": "Montant invalide.",
    "date_invalide": "Date invalide.",
    "type_invalide": "Type d operation invalide.",
    "libelle_obligatoire": "Libelle obligatoire.",
    "categorie_obligatoire": "Categorie obligatoire.",
    "objectif_invalide": "L objectif doit etre inferieur a la depense de reference.",
    "date_limite_passee": "La date limite doit etre aujourd hui ou plus tard.",
    "operation_ajoutee": "Operation ajoutee.",
    "operation_supprimee": "Operation supprimee.",
    "operation_introuvable": "Operation introuvable.",
    "import_reussi": "Import termine: {count} operation(s) ajoutee(s).",
    "objectif_ajoute": "Objectif ajoute.",
}

def message(cle, **kwargs):
    texte = MESSAGES.get(cle, cle)
    if kwargs:
        return texte.format(**kwargs)
    return texte

def lire_cle_ia():
    cle = (os.environ.get("")).strip()
    if cle:
        return cle
    return ""

def diagnostic_cle_ia(): # Verifie si la cle API d'Openrouter est disponible et indique d'ou elle provient
    cle_env = (os.environ.get("").strip()
    cle_code = ("").strip()
    cle = lire_cle_ia()

    if cle_env:
        source = "variable d environnement"
    elif cle_code:
        source = "app.py"
    else:
        source = "aucune"

    masque = ""
    if cle:
        masque = f"{cle[:10]}...{cle[-6:]}" if len(cle) > 20 else cle

    return {
        "active": bool(cle),
        "source": source,
        "masque": masque,
        "longueur": len(cle),
        "modele": MODELE_IA,
    }

def generer_token_csrf():
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token

@app.context_processor
def injecter_utilitaires():
    return {"csrf_token": generer_token_csrf}

def verifier_csrf_formulaire(): # Verifie que le formulaire contient un jeton CSRF valide
    token_recu = request.form.get("csrf_token", "")
    token_attendu = session.get("csrf_token", "")
    if not token_attendu or not token_recu or not secrets.compare_digest(token_recu, token_attendu):
        abort(400, description="Jeton CSRF invalide.")

def verifier_csrf_json():
    token_recu = request.headers.get("X-CSRF-Token", "")
    token_attendu = session.get("csrf_token", "")
    if not token_attendu or not token_recu or not secrets.compare_digest(token_recu, token_attendu):
        return False
    return True

def ia_active():
    return bool(lire_cle_ia())

def construire_prompt_ia(contexte): #Prompte donner à OpenRouter pour qu'il donne des conseils précise pour améliorer le revenus de l'utilisateur
    totaux = contexte.get("totaux", {})
    categories = contexte.get("depenses_categories", [])
    objectifs = contexte.get("objectifs", [])
    resume_mensuel = contexte.get("donnees_mensuelles", [])

    lignes = [
        "Tu es un assistant utile, polyvalent et clair.",
        "Reponds en francais naturel.",
        "Tu peux repondre a des questions budget et aussi a des questions plus generales.",
        "Quand la question concerne le budget, base-toi sur les donnees ci-dessous.",
        "Donne une reponse en un seul paragraphe, sans liste a puces.",
        "Fais une reponse breve: 2 a 4 phrases maximum.",
        "Va droit au but et garde seulement les informations utiles.",
        "",
        f"Solde: {totaux.get('solde', 0):.2f}",
        f"Depenses totales: {totaux.get('depenses', 0):.2f}",
        f"Revenus totaux: {totaux.get('revenus', 0):.2f}",
        "",
        "Depenses par categorie:",
    ]

    for ligne in categories[:6]:
        lignes.append(f"- {ligne.get('categorie', 'Divers')}: {float(ligne.get('montant', 0)):.2f}")

    lignes.append("")
    lignes.append("Objectifs:")
    for objectif in objectifs[:3]:
        lignes.append(
            f"- {objectif.get('nom_projet', 'Objectif')} ({objectif.get('categorie', 'Divers')}), "
            f"progression {float(objectif.get('progression', 0)):.1f}%"
        )

    lignes.append("")
    lignes.append("Resume des derniers mois:")
    for mois in resume_mensuel[-4:]:
        lignes.append(
            f"- {mois.get('etiquette', '')}: depenses {float(mois.get('depenses', 0)):.2f}, "
            f"revenus {float(mois.get('revenus', 0)):.2f}"
        )

    return "\n".join(lignes)

def appeler_openrouter(messages, timeout=20):
    cle = lire_cle_ia()
    if not cle:
        return None, "Cle OpenRouter absente ou invalide."

    charge = {
        "model": MODELE_IA,
        "messages": messages,
        "temperature": 0.4,
        "max_tokens": 260,
    }

    requete = requete_url.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(charge).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {cle}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with requete_url.urlopen(requete, timeout=timeout) as reponse:
            brut = reponse.read().decode("utf-8")
        contenu = json.loads(brut)
        choix = contenu["choices"][0]
        texte = str(choix["message"]["content"]).strip()
        raison_fin = str(choix.get("finish_reason", "")).strip().lower()
        if not texte:
            return None, "Reponse OpenRouter vide."
        if raison_fin == "length":
            texte = re.sub(r"\s+[^\s.!?]*$", "", texte).strip()
            if texte and texte[-1] not in ".!?":
                texte += "."
        return texte, None
    except error.HTTPError as exc:
        details = ""
        try:
            corps = exc.read().decode("utf-8")
            donnees = json.loads(corps)
            details = (
                donnees.get("error", {}).get("message")
                or donnees.get("message")
                or corps
            )
        except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
            details = str(exc)
        return None, f"Erreur OpenRouter {exc.code}: {details}"
    except error.URLError as exc:
        raison = getattr(exc, "reason", exc)
        return None, f"Erreur reseau OpenRouter: {raison}"
    except (TimeoutError, json.JSONDecodeError, KeyError, IndexError, TypeError, ValueError) as exc:
        return None, f"Erreur OpenRouter: {exc}"

def generer_conseils_ia(contexte):
    prompt = construire_prompt_ia(contexte)
    texte, erreur_ia = appeler_openrouter(
        [
            {
                "role": "system",
                "content": "Tu aides un eleve de terminale avec un ton simple. "
                "Reponds en un seul paragraphe, sans puces, en 2 a 4 phrases maximum.",
            },
            {"role": "user", "content": prompt},
        ],
        timeout=15,
    )
    if erreur_ia:
        return None, erreur_ia
    reponse = " ".join(str(texte).split()).strip()
    if not reponse:
        return None, "Reponse OpenRouter vide."
    return [reponse], None

def repondre_chat_ia(question, contexte):# prompte constent donner à l'IA Open Router
    contexte_texte = construire_prompt_ia(contexte)
    texte, erreur_ia = appeler_openrouter(
        [
            {
                "role": "system",
                "content": "Tu es un assistant polyvalent. Reponds en francais avec un seul paragraphe clair, court et utile, "
                "sans puces, en 2 a 4 phrases maximum. Si la question parle de budget, utilise le contexte fourni.",
            },
            {"role": "system", "content": f"Contexte budget:\n{contexte_texte}"},
            {"role": "user", "content": question},
        ],
        timeout=20,
    )
    if erreur_ia:
        return None, erreur_ia
    return texte, None

def connexion_bdd():

    conn = sqlite3.connect(CHEMIN_BDD)
    conn.row_factory = sqlite3.Row
    return conn











def normaliser_source(source): #Permet de veirfier l'etat du fichier importé
    source = str(source or "").strip().lower()
    if source in {"import_pdf", "import_fichier", "manuel"}:
        return source
    if source in {"pdf"}:
        return "import_pdf"
    if source in {"fichier", "import_file"}:
        return "import_fichier"
    return "manuel"














def initialiser_bdd(): # Initialise la base de donnees en creant les tables et index necessaires
    with connexion_bdd() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS operations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date_operation TEXT NOT NULL,
                libelle TEXT NOT NULL,
                type_operation TEXT NOT NULL CHECK (type_operation IN ('depense', 'revenu')),
                montant REAL NOT NULL CHECK (montant >= 0),
                categorie TEXT NOT NULL DEFAULT 'Divers',
                source TEXT NOT NULL DEFAULT 'manuel',
                cree_le TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS objectifs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom_projet TEXT NOT NULL,
                categorie TEXT NOT NULL,
                depense_reference REAL NOT NULL CHECK (depense_reference >= 0),
                objectif_depense REAL NOT NULL CHECK (objectif_depense >= 0),
                date_limite TEXT,
                cree_le TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_operations_date ON operations(date_operation)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_operations_type ON operations(type_operation)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_operations_categorie ON operations(categorie)")












def filtrer_operations_nouvelles(operations): #Permet de garder uniquement les operations qui ne sont pas deja enregistrees
    if not operations:
        return []

    with connexion_bdd() as conn:
        existantes = {
            (
                ligne["date_operation"],
                ligne["libelle"],
                ligne["type_operation"],
                round(float(ligne["montant"]), 2),
                ligne["categorie"],
                normaliser_source(ligne["source"]),
            )
            for ligne in conn.execute(
                """
                SELECT date_operation, libelle, type_operation, montant, categorie, source
                FROM operations
                """
            ).fetchall()
        }

    resultat = []
    deja_vues = set()
    for op in operations:
        cle = (
            op["date_operation"],
            op["libelle"],
            op["type_operation"],
            round(float(op["montant"]), 2),
            op.get("categorie", "Divers"),
            normaliser_source(op.get("source", "manuel")),
        )
        if cle in existantes or cle in deja_vues:
            continue
        deja_vues.add(cle)
        resultat.append(op)

    return resultat
















def lire_montant(valeur): #Pemet de lire un montant en l'écrivant en texte et à le transformant en nombre float
    if valeur is None:
        return None
    texte = str(valeur).strip().replace(" ", "")
    if not texte:
        return None
    if re.search(r"\d+,\d{1,2}$", texte) and "." in texte:
        texte = texte.replace(".", "").replace(",", ".")
    elif "," in texte and "." not in texte:
        texte = texte.replace(",", ".")
    texte = re.sub(r"[^0-9\.\-]", "", texte)
    if not texte:
        return None
    try:
        return float(texte)
    except ValueError:
        return None

def lire_date(valeur):# Permet uniformiser les dates pour faciliter les comparaisons et l'enregistrement
    brut = str(valeur or "").strip()
    if not brut:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(brut, fmt).date().isoformat()
        except ValueError:
            continue
    return None

def normaliser_entete(valeur): # Permet de Nettoiyer un nom de colonne pour faciliter les comparaisons
    return re.sub(r"[^a-z0-9]", "", str(valeur or "").lower())

def lire_fichier_texte(chemin_fichier): # Permet de lire un fichier texte en essayant plusieurs encodages possibles
    for encodage in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            with open(chemin_fichier, "r", encoding=encodage) as fichier:
                return fichier.read()
        except UnicodeDecodeError:
            continue
    return ""

def prendre_valeur(ligne, cles):
    for cle in cles:
        valeur = ligne.get(cle, "").strip()
        if valeur:
            return valeur
    return ""

def lire_ligne_tableau(ligne_brute): # Transforme une ligne importee en operation valide si les donnees sont reconnues et viables
    ligne = {normaliser_entete(k): str(v or "").strip() for k, v in ligne_brute.items() if k}
    if not ligne:
        return None

    date_operation = lire_date(prendre_valeur(ligne, ["date", "dateoperation"]))
    if not date_operation:
        return None

    libelle = prendre_valeur(ligne, ["libelle", "intitule", "description"]) or "Transaction importee"
    categorie = prendre_valeur(ligne, ["categorie"]) or "Import fichier"

    debit = lire_montant(prendre_valeur(ligne, ["debit", "depense"]))
    credit = lire_montant(prendre_valeur(ligne, ["credit", "revenu"]))

    type_operation = None
    montant = None

    if credit is not None and credit > 0 and (debit is None or debit <= 0):
        type_operation, montant = "revenu", credit
    elif debit is not None and debit > 0:
        type_operation, montant = "depense", debit
    else:
        type_brut = prendre_valeur(ligne, ["type"]).lower()
        montant_brut = lire_montant(prendre_valeur(ligne, ["montant"]))
        if montant_brut is not None:
            if montant_brut < 0:
                type_operation, montant = "depense", abs(montant_brut)
            elif "depense" in type_brut or "debit" in type_brut:
                type_operation, montant = "depense", montant_brut
            elif "revenu" in type_brut or "credit" in type_brut:
                type_operation, montant = "revenu", montant_brut

    if type_operation is None or montant is None or montant <= 0:
        return None

    return {
        "date_operation": date_operation,
        "libelle": libelle,
        "type_operation": type_operation,
        "montant": float(montant),
        "categorie": categorie,
        "source": "import_fichier",
    }














def extraire_operations_fichier(chemin_fichier): # Permet d'Extraire les operations d'un fichier CSV en essayant d'abord une lecture par colonnes, puis une lecture simple

    texte = lire_fichier_texte(chemin_fichier)
    if not texte.strip():
        return []

    separateur = ";" if ";" in texte else ","

    operations = []
    lecteur_dict = csv.DictReader(texte.splitlines(), delimiter=separateur)
    if lecteur_dict.fieldnames and len(lecteur_dict.fieldnames) >= 3:
        for ligne in lecteur_dict:
            operation = lire_ligne_tableau(ligne)
            if operation:
                operations.append(operation)

    if operations:
        operations.sort(key=lambda op: op["date_operation"])
        return operations

    lignes = []
    for colonnes in csv.reader(texte.splitlines(), delimiter=separateur):
        if len(colonnes) >= 4:
            lignes.append([colonnes[0], colonnes[1], colonnes[2], colonnes[3]])

    return lignes_vers_operations(lignes, categorie_defaut="Import fichier", source="import_fichier")
















def extraire_tableaux_pdf(chemin_pdf): # Fonction directement reprise du projet gbourniq/bank-statement-analysis
    lignes = []
    with pdfplumber.open(chemin_pdf) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables() or []
            for table in tables:
                for ligne_brute in table:
                    if not ligne_brute or len(ligne_brute) < 4:
                        continue
                    cellules = [
                        c.strip() if isinstance(c, str) else ("" if c is None else str(c).strip())
                        for c in ligne_brute
                    ]
                    entete = " ".join(cellules).lower()
                    if "date" in entete and "debit" in entete and "credit" in entete:
                        continue
                    lignes.append([cellules[0], cellules[1], cellules[2], cellules[3]])
    return lignes

def lignes_vers_operations(
    lignes,
    categorie_defaut = "Releve PDF",
    source = "import_pdf",
):
    operations = []
    for date_brute, libelle_brut, debit_brut, credit_brut in lignes:
        debit = lire_montant(debit_brut)
        credit = lire_montant(credit_brut)

        type_operation = None
        montant = None

        if credit is not None and credit > 0 and (debit is None or debit == 0):
            type_operation, montant = "revenu", credit
        elif debit is not None and debit > 0:
            type_operation, montant = "depense", debit
        elif credit is not None and credit > 0:
            type_operation, montant = "revenu", credit

        if type_operation is None or montant is None:
            continue

        date_operation = lire_date(date_brute)
        if not date_operation:
            continue

        libelle = libelle_brut.strip() if libelle_brut else "Transaction importee"

        operations.append(
            {
                "date_operation": date_operation,
                "libelle": libelle,
                "type_operation": type_operation,
                "montant": float(montant),
                "categorie": categorie_defaut,
                "source": source,
            }
        )

    operations.sort(key=lambda op: op["date_operation"])
    return operations













def ajouter_operations(operations): #Pemret d'jouter des transactions manuellements
    if not operations:
        return 0

    lignes = [
        (
            op["date_operation"],
            op["libelle"],
            op["type_operation"],
            float(op["montant"]),
            op.get("categorie", "Divers"),
            normaliser_source(op.get("source", "manuel")),
        )
        for op in operations
    ]

    with connexion_bdd() as conn:
        conn.executemany(
            """
            INSERT INTO operations (date_operation, libelle, type_operation, montant, categorie, source)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            lignes,
        )

    return len(lignes)

def lire_totaux(): #Fonction permettant de faire le total des donnees stockés
    with connexion_bdd() as conn:
        ligne = conn.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN type_operation='depense' THEN montant ELSE 0 END), 0) AS total_depenses,
                COALESCE(SUM(CASE WHEN type_operation='revenu' THEN montant ELSE 0 END), 0) AS total_revenus,
                COUNT(*) AS nombre_operations
            FROM operations
            """
        ).fetchone()

    total_depenses = float(ligne["total_depenses"] or 0.0)
    total_revenus = float(ligne["total_revenus"] or 0.0)

    return {
        "depenses": total_depenses,
        "revenus": total_revenus,
        "solde": total_revenus - total_depenses,
        "nombre": int(ligne["nombre_operations"] or 0),
    }

def lire_operations_recentes(limite= 120): # Permet de recuperer les operations les plus recentes et les prepare pour l'affichage

    with connexion_bdd() as conn:
        lignes = conn.execute(
            """
            SELECT id, date_operation, libelle, type_operation, montant, categorie, source
            FROM operations
            ORDER BY date_operation DESC, id DESC
            LIMIT ?
            """,
            (limite,),
        ).fetchall()

    operations = []
    for ligne in lignes:
        montant = float(ligne["montant"] or 0.0)
        type_operation = ligne["type_operation"]
        operations.append(
            {
                "id": ligne["id"],
                "date_operation": ligne["date_operation"],
                "libelle": ligne["libelle"],
                "type_operation": type_operation,
                "montant": montant,
                "depense": montant if type_operation == "depense" else 0.0,
                "revenu": montant if type_operation == "revenu" else 0.0,
                "categorie": ligne["categorie"],
                "source": normaliser_source(ligne["source"]),
            }
        )
    return operations












def decaler_mois(annee, mois, delta):
    indice = annee * 12 + (mois - 1) + delta
    return indice // 12, indice % 12 + 1










def lire_resume_mensuel(nombre_mois= 6): #Cette fonction permet la lecture des données présentes dans le tableau également reprise du projet  gbourniq/bank-statement-analysis
    aujourd_hui = date.today()
    cles = []
    for i in range(nombre_mois - 1, -1, -1):
        annee, mois = decaler_mois(aujourd_hui.year, aujourd_hui.month, -i)
        cles.append(f"{annee:04d}-{mois:02d}")

    debut, fin = cles[0], cles[-1]

    with connexion_bdd() as conn:
        lignes = conn.execute(
            """
            SELECT
                substr(date_operation, 1, 7) AS ym,
                COALESCE(SUM(CASE WHEN type_operation='depense' THEN montant ELSE 0 END), 0) AS depenses,
                COALESCE(SUM(CASE WHEN type_operation='revenu' THEN montant ELSE 0 END), 0) AS revenus
            FROM operations
            WHERE substr(date_operation, 1, 7) BETWEEN ? AND ?
            GROUP BY ym
            ORDER BY ym
            """,
            (debut, fin),
        ).fetchall()

    par_mois = {
        ligne["ym"]: {
            "depenses": float(ligne["depenses"] or 0.0),
            "revenus": float(ligne["revenus"] or 0.0),
        }
        for ligne in lignes
    }

    resume = []
    for cle in cles:
        donnees = par_mois.get(cle, {"depenses": 0.0, "revenus": 0.0})
        depenses = donnees["depenses"]
        revenus = donnees["revenus"]
        resume.append(
            {
                "mois": cle,
                "etiquette": f"{cle[5:7]}/{cle[0:4]}",
                "depenses": round(depenses, 2),
                "revenus": round(revenus, 2),
                "solde": round(revenus - depenses, 2),
            }
        )

    return resume

def lire_depenses_categories(limite= 8): # Permet de calculer les depenses du mois courant par categorie
    mois_courant = date.today().strftime("%Y-%m")
    with connexion_bdd() as conn:
        lignes = conn.execute(
            """
            SELECT categorie, COALESCE(SUM(montant), 0) AS total
            FROM operations
            WHERE type_operation='depense' AND substr(date_operation, 1, 7)=?
            GROUP BY categorie
            ORDER BY total DESC
            LIMIT ?
            """,
            (mois_courant, limite),
        ).fetchall()

    return [{"categorie": ligne["categorie"], "montant": float(ligne["total"] or 0.0)} for ligne in lignes]













def lire_objectifs_progression(): # Lit les objectifs et les depenses mensuelles par categorie inspiré du projet github analyse_et_prediction_sur_des_donnees_bancaire
    mois_courant = date.today().strftime("%Y-%m")

    with connexion_bdd() as conn:
        objectifs = conn.execute(
            """
            SELECT id, nom_projet, categorie, depense_reference, objectif_depense, date_limite
            FROM objectifs
            ORDER BY cree_le DESC, id DESC
            """
        ).fetchall()

        depenses = conn.execute(
            """
            SELECT categorie, COALESCE(SUM(montant), 0) AS total
            FROM operations
            WHERE type_operation='depense' AND substr(date_operation, 1, 7)=?
            GROUP BY categorie
            """,
            (mois_courant,),
        ).fetchall()

    depenses_par_categorie = {ligne["categorie"]: float(ligne["total"] or 0.0) for ligne in depenses}




    resultat = []
    aujourd_hui = date.today()
    for objectif in objectifs:
        reference = float(objectif["depense_reference"] or 0.0)
        cible = float(objectif["objectif_depense"] or 0.0)
        depense_mois = depenses_par_categorie.get(objectif["categorie"], 0.0)
        date_limite = objectif["date_limite"]
        jours_restants = None

        if date_limite:
            try:
                jours_restants = (datetime.strptime(date_limite, "%Y-%m-%d").date() - aujourd_hui).days
            except ValueError:
                jours_restants = None

        if reference <= cible:
            progression = 100.0 if depense_mois <= cible else 0.0
        else:
            reduction_attendue = reference - cible
            reduction_actuelle = reference - depense_mois
            progression = (reduction_actuelle / reduction_attendue) * 100.0
            progression = min(100.0, max(0.0, progression))






        resultat.append(
            {
                "id": objectif["id"],
                "nom_projet": objectif["nom_projet"],
                "categorie": objectif["categorie"],
                "depense_reference": reference,
                "objectif_depense": cible,
                "date_limite": date_limite,
                "depense_mois": depense_mois,
                "reste_a_reduire": max(depense_mois - cible, 0.0),
                "progression": round(progression, 1),
                "jours_restants": jours_restants,
                "est_en_retard": jours_restants is not None and jours_restants < 0,
            }
        )

    return resultat











def generer_conseils( # Permet de Verifier si une URL de redirection est interne a l'application
    totaux,
    donnees_mensuelles,
    depenses_categories,
    objectifs,
):
    conseils = []

    solde = float(totaux.get("solde", 0.0))
    revenus = float(totaux.get("revenus", 0.0))
    nombre_operations = int(totaux.get("nombre", 0))

    if nombre_operations == 0:
        return [message("pas_de_donnees")]

    if solde < 0:
        conseils.append(f"Ton solde est negatif de {abs(solde):.2f}. Essaie de reduire tes depenses.")
    elif revenus > 0:
        taux = (solde / revenus) * 100.0
        conseils.append(f"Ton taux d epargne est de {taux:.1f}%.")

    if len(donnees_mensuelles) >= 2:
        dernier = float(donnees_mensuelles[-1]["depenses"])
        avant = float(donnees_mensuelles[-2]["depenses"])
        if dernier > avant:
            conseils.append("Tes depenses augmentent ce mois-ci, fais attention.")
        elif dernier < avant:
            conseils.append("Bonne nouvelle: tes depenses baissent ce mois-ci.")

    if depenses_categories:
        top = max(depenses_categories, key=lambda x: float(x["montant"]))
        conseils.append(f"Ta categorie la plus chere est '{top['categorie']}' ({float(top['montant']):.2f}).")

    if objectifs:
        obj = objectifs[0]
        reste = float(obj.get("reste_a_reduire", 0.0))
        if reste > 0:
            conseils.append(f"Pour l objectif '{obj['nom_projet']}', il reste {reste:.2f} a reduire.")
        else:
            conseils.append(f"Bravo, l objectif '{obj['nom_projet']}' est atteint.")
    else:
        conseils.append("Ajoute un objectif pour suivre ta progression plus facilement.")

    return conseils[:5]

def url_suivante_sure(url_candidat, url_defaut):
    if url_candidat and url_candidat.startswith("/"):
        return url_candidat
    return url_defaut

initialiser_bdd()










@app.get("/")
def accueil():
    return render_template(
        "accueil.html",
        current_page="accueil",
        totaux=lire_totaux(),
        operations_recentes=lire_operations_recentes(limite=8),
        date_du_jour=date.today().isoformat(),
    )








@app.get("/tableau-bord")
def tableau_bord(): # Structuration du tableau de bord
    totaux = lire_totaux()
    donnees_mensuelles = lire_resume_mensuel(nombre_mois=6)
    depenses_categories = lire_depenses_categories(limite=8)
    objectifs = lire_objectifs_progression()
    operations = lire_operations_recentes(limite=200)
    conseils_locaux = generer_conseils(totaux, donnees_mensuelles, depenses_categories, objectifs)
    conseils = conseils_locaux
    mode_conseils = "local"
    erreur_ia = None

    if ia_active():
        contexte_ia = {
            "totaux": totaux,
            "donnees_mensuelles": donnees_mensuelles,
            "depenses_categories": depenses_categories,
            "objectifs": objectifs,
        }
        conseils_ia, erreur_ia = generer_conseils_ia(contexte_ia)
        if conseils_ia:
            conseils = conseils_ia
            mode_conseils = "ia"

    max_depense_categorie = max((ligne["montant"] for ligne in depenses_categories), default=0.0)

    return render_template(
        "tableau_bord.html",
        current_page="tableau_bord",
        totaux=totaux,
        donnees_mensuelles=donnees_mensuelles,
        depenses_categories=depenses_categories,
        max_depense_categorie=max_depense_categorie,
        objectifs=objectifs,
        conseils=conseils,
        mode_conseils=mode_conseils,
        erreur_ia=erreur_ia,
        diagnostic_ia=diagnostic_cle_ia(),
        operations=operations,
        date_du_jour=date.today().isoformat(),
    )











@app.get("/objectifs")
def objectifs():
    return render_template(
        "objectifs.html",
        current_page="objectifs",
        objectifs=lire_objectifs_progression(),
    )

@app.post("/ia/chat")
def ia_chat(): #Pour la réalisation de cette fonction de lien entre les données du tableau et l'IA, je là faire nous nous sommes aidés du projet github raymond0208/finstatments_analysis ainsi que des conseil de Chat GPT pour l'implemantation
    if not verifier_csrf_json():
        return jsonify({"ok": False, "erreur": "Jeton CSRF invalide."}), 400

    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()

    if not question:
        return jsonify({"ok": False, "erreur": "Question vide."}), 400

    if not ia_active():
        return jsonify({"ok": False, "erreur": "Cle OpenRouter manquante."}), 400

    contexte_ia = {
        "totaux": lire_totaux(),
        "donnees_mensuelles": lire_resume_mensuel(nombre_mois=6),
        "depenses_categories": lire_depenses_categories(limite=8),
        "objectifs": lire_objectifs_progression(),
    }

    reponse, erreur_ia = repondre_chat_ia(question, contexte_ia)
    if not reponse:
        return jsonify({"ok": False, "erreur": erreur_ia or "Impossible de repondre pour le moment."}), 502

    return jsonify({"ok": True, "reponse": reponse})










@app.post("/operations/ajouter") 
def ajouter_operation(): #Permet d'ajouter manuellement des dépenses
    verifier_csrf_formulaire()
    url_suivante = url_suivante_sure(request.form.get("next", ""), url_for("tableau_bord"))

    date_operation = request.form.get("date_operation", "").strip()
    libelle = request.form.get("libelle", "").strip()
    type_operation = request.form.get("type_operation", "").strip().lower()
    montant_brut = request.form.get("montant", "").strip()
    categorie = request.form.get("categorie", "").strip()

    if not libelle:
        flash(message("libelle_obligatoire"), "error")
        return redirect(url_suivante)

    if type_operation not in {"depense", "revenu"}:
        flash(message("type_invalide"), "error")
        return redirect(url_suivante)

    montant = lire_montant(montant_brut)
    if montant is None or montant <= 0:
        flash(message("montant_invalide"), "error")
        return redirect(url_suivante)

    if not categorie:
        flash(message("categorie_obligatoire"), "error")
        return redirect(url_suivante)

    try:
        datetime.strptime(date_operation, "%Y-%m-%d")
    except ValueError:
        flash(message("date_invalide"), "error")
        return redirect(url_suivante)

    ajouter_operations(
        [
            {
                "date_operation": date_operation,
                "libelle": libelle,
                "type_operation": type_operation,
                "montant": montant,
                "categorie": categorie,
                "source": "manuel",
            }
        ]
    )

    flash(message("operation_ajoutee"), "success")
    return redirect(url_suivante)







@app.post("/operations/<int:operation_id>/supprimer")
def supprimer_operation(operation_id):
    verifier_csrf_formulaire()
    url_suivante = url_suivante_sure(request.form.get("next", ""), url_for("tableau_bord"))

    with connexion_bdd() as conn:
        curseur = conn.execute("DELETE FROM operations WHERE id = ?", (operation_id,))

    if curseur.rowcount:
        flash(message("operation_supprimee"), "success")
    else:
        flash(message("operation_introuvable"), "error")

    return redirect(url_suivante)


@app.post("/objectifs/ajouter")
def ajouter_objectif(): # Ajoute un objectif apres validation des champs permettant par la suite à l'IA d'OpenRouter de renvoyer en fonction de l'objectif mis
    verifier_csrf_formulaire()
    url_suivante = url_for("objectifs")

    nom_projet = request.form.get("nom_projet", "").strip()
    categorie = request.form.get("categorie", "").strip()
    depense_reference_brut = request.form.get("depense_reference", "").strip()
    objectif_depense_brut = request.form.get("objectif_depense", "").strip()
    date_limite_brut = request.form.get("date_limite", "").strip()

    if not nom_projet:
        flash(message("libelle_obligatoire"), "error")
        return redirect(url_suivante)

    if not categorie:
        flash(message("categorie_obligatoire"), "error")
        return redirect(url_suivante)

    depense_reference = lire_montant(depense_reference_brut)
    objectif_depense = lire_montant(objectif_depense_brut)
    if depense_reference is None or objectif_depense is None or depense_reference <= 0 or objectif_depense < 0:
        flash(message("montant_invalide"), "error")
        return redirect(url_suivante)

    if objectif_depense >= depense_reference:
        flash(message("objectif_invalide"), "error")
        return redirect(url_suivante)

    date_limite = None
    if date_limite_brut:
        try:
            date_limite = datetime.strptime(date_limite_brut, "%Y-%m-%d").date().isoformat()
        except ValueError:
            flash(message("date_invalide"), "error")
            return redirect(url_suivante)
        if date_limite < date.today().isoformat():
            flash(message("date_limite_passee"), "error")
            return redirect(url_suivante)

    with connexion_bdd() as conn:
        conn.execute(
            """
            INSERT INTO objectifs (nom_projet, categorie, depense_reference, objectif_depense, date_limite)
            VALUES (?, ?, ?, ?, ?)
            """,
            (nom_projet, categorie, depense_reference, objectif_depense, date_limite),
        )

    flash(message("objectif_ajoute"), "success")
    return redirect(url_suivante)









@app.post("/analyser")
def analyser(): # permet d'importer un fichier,verifier la structure, extrait les nouvelles operations et affiche un rapport comparent les dernier moi avec les depenses actuelles.
    verifier_csrf_formulaire()
    fichier = request.files.get("fichier")
    if not fichier or fichier.filename.strip() == "":
        flash(message("pas_de_fichier"), "error")
        return redirect(url_for("accueil"))

    extension = os.path.splitext(fichier.filename.strip())[1].lower()
    if extension not in EXTENSIONS_IMPORT_AUTORISEES:
        flash(message("format_non_supporte"), "error")
        return redirect(url_for("accueil"))

    nom_fichier = f"{uuid.uuid4().hex}{extension}"
    chemin_fichier = os.path.join(DOSSIER_ENVOIS, nom_fichier)
    try:
        fichier.save(chemin_fichier)

        if extension == ".pdf":
            lignes = extraire_tableaux_pdf(chemin_fichier)
            operations_importees = lignes_vers_operations(lignes)
        else:
            operations_importees = extraire_operations_fichier(chemin_fichier)

        if not operations_importees:
            flash(message("import_impossible"), "error")
            return redirect(url_for("accueil"))

        operations_importees = filtrer_operations_nouvelles(operations_importees)
        if not operations_importees:
            flash(message("import_aucune_nouvelle_operation"), "error")
            return redirect(url_for("accueil"))

        nombre_importe = ajouter_operations(operations_importees)
        flash(message("import_reussi", count=nombre_importe), "success")

        total_depenses = sum(op["montant"] for op in operations_importees if op["type_operation"] == "depense")
        total_revenus = sum(op["montant"] for op in operations_importees if op["type_operation"] == "revenu")

        return render_template(
            "rapport_import.html",
            current_page="tableau_bord",
            total_depenses=total_depenses,
            total_revenus=total_revenus,
            operations=operations_importees,
            nombre_importe=nombre_importe,
        )
    except Exception:
        flash(message("import_erreur"), "error")
        return redirect(url_for("accueil"))
    finally:
        if os.path.exists(chemin_fichier):
            os.remove(chemin_fichier)

if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "").strip().lower() in {"1", "true", "yes", "on"}
    app.run(debug=debug)

