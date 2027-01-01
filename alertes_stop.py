#!/usr/bin/env python3
"""Notification sur l'iPhone (ntfy) quand une action achetée atteint son stop, même page fermée.

Lancé par prix.yml après chaque publication des cours : lit prix.json et la liste des actions
achetées, rangée dans le secret GitHub POSITIONS (texte copié depuis le portefeuille de la page).
Le dépôt et ses journaux sont publics : ce programme n'affiche jamais une action, un stop ni leur nombre.

  python3 alertes_stop.py           vérifie les stops
  python3 alertes_stop.py --test    envoie aussi une notification de test
"""
import datetime as dt
import hashlib
import hmac
import json
import os
import sys
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

from scanner_heikin_ashi import NOMS, decimales, devise

SERVEUR = "https://ntfy.sh/"
PAGE = "https://clcp84.github.io/bourse/#portefeuille"
FICHIER_ETAT = Path("etat_stops/envoyes.json")     # empreintes illisibles des alertes déjà envoyées, jamais publiées


def envoyer(topic, titre, message):
    charge = {"topic": topic, "title": titre, "message": message, "priority": 5, "tags": ["rotating_light"], "click": PAGE}
    requete = urllib.request.Request(SERVEUR, data=json.dumps(charge).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(requete, timeout=20) as r:
        r.read()


def lire_positions(texte):
    """[(code, stop, date d'achat)] ; lève une erreur si le texte n'est pas celui copié depuis la page."""
    return [(str(x["c"]), float(x["s"]), str(x["d"])) for x in json.loads(texte)]


def stop_atteint(stop, achat, cours):
    """Même règle que la page. Le plus bas du jour de l'achat est ignoré : il peut précéder l'achat."""
    if not cours:
        return None
    jour = dt.datetime.fromtimestamp(cours["t"], ZoneInfo("Europe/Paris")).date().isoformat()
    if jour < achat:
        return None
    if cours["p"] <= stop:
        return "cours"
    if achat < jour and cours.get("b") and cours["b"] <= stop:
        return "bas"
    return None


def nombre(x):
    return f"{x:,.{decimales(x)}f}".replace(",", " ").replace(".", ",")


def message(code, stop, cours, motif):
    dv = devise(code)
    heure = dt.datetime.fromtimestamp(cours["t"], ZoneInfo("Europe/Paris"))
    if motif == "cours":
        detail = f"Cours {nombre(cours['p'])} {dv}"
    else:
        detail = f"Plus bas de la séance {nombre(cours['b'])} {dv}, cours remonté à {nombre(cours['p'])} {dv}"
    return f"Stop atteint : {NOMS.get(code, code)}", f"{detail} · stop {nombre(stop)} {dv}\nCours du {heure:%d/%m à %H:%M}"


def verifier(topic, texte, cours, etat, test=False):
    """Envoie les nouvelles alertes et complète etat (une seule alerte par achat et par stop)."""
    def empreinte(s):
        return hmac.new(topic.encode(), s.encode(), hashlib.sha256).hexdigest()

    try:
        positions = lire_positions(texte)
    except (ValueError, KeyError, TypeError):
        cle = empreinte("illisible|" + texte)
        if test or cle not in etat:
            envoyer(topic, "Alertes stop : liste illisible",
                    "Dans le portefeuille, ouvre « Alertes iPhone », copie le texte et remplace le secret POSITIONS.")
            etat.append(cle)
        return
    if test:
        envoyer(topic, "Test réussi", f"Alertes stop actives pour {len(positions)} position(s).")
    for code, stop, achat in positions:
        motif = stop_atteint(stop, achat, cours.get(code))
        cle = empreinte(f"{code}|{stop}|{achat}")
        if motif and cle not in etat:
            envoyer(topic, *message(code, stop, cours[code], motif))
            etat.append(cle)


def main():
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    texte = os.environ.get("POSITIONS", "").strip()
    if not topic or not texte:
        print("Alertes stop inactives : secret NTFY_TOPIC ou POSITIONS absent.")
        return
    try:
        etat = json.loads(FICHIER_ETAT.read_text())
    except (OSError, ValueError):
        etat = []
    erreur = False
    try:
        cours = json.loads(Path("prix.json").read_text(encoding="utf-8"))["cours"]
        verifier(topic, texte, cours, etat, "--test" in sys.argv)
        print("Stops vérifiés.")
    except Exception as e:                          # type d'erreur seulement : le journal est public
        print("Vérification des stops impossible :", type(e).__name__)
        erreur = True
    finally:
        FICHIER_ETAT.parent.mkdir(exist_ok=True)
        FICHIER_ETAT.write_text(json.dumps(etat[-500:]))
    if erreur:
        sys.exit(1)


if __name__ == "__main__":
    main()
