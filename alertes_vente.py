#!/usr/bin/env python3
"""Notification sur l'iPhone (ntfy) quand une action achetée doit être vendue selon les règles officielles 2027 :
doji rouge puis bougie rouge (Heikin Ashi), ou 60 séances de détention. Même calcul que le simulateur.

Lancé le matin par alertes_achat.py, avec les cours déjà téléchargés pour toutes les actions. La liste des actions achetées
est dans le secret GitHub POSITIONS. Le dépôt et ses journaux sont publics : ce programme n'affiche jamais une action,
un stop ni leur nombre. L'alerte stop est gérée à part, par alertes_stop.py.
"""
import hashlib
import hmac
import json
import os
from pathlib import Path

from alertes_stop import envoyer, lire_positions
from scanner_heikin_ashi import NOMS, REGLES_OFFICIELLES, analyser, vente_officielle

FICHIER_ETAT = Path("etat_ventes/envoyes.json")     # empreintes illisibles des alertes déjà envoyées, jamais publiées


def message(code, motif, date, seances):
    duree = REGLES_OFFICIELLES["duree_max"]
    titre = f"Vente à faire : {NOMS.get(code, code)}"
    if motif == "signal":
        return titre, (f"Doji rouge puis bougie rouge (Heikin Ashi), confirmé à la clôture du {date:%d/%m}.\n"
                       "Règles 2027 : vendre à la prochaine ouverture.")
    if seances < duree:
        return titre, f"La prochaine séance sera la {duree}e depuis l'achat.\nRègles 2027 : vendre à la clôture de cette séance."
    return titre, f"Position gardée depuis {seances} séances (maximum {duree}).\nRègles 2027 : vendre dès que possible."


def verifier(topic, texte, donnees, etat):
    """Envoie les nouvelles alertes et complète etat (une seule alerte par achat et par motif)."""
    faits = set()
    for code, _, achat in lire_positions(texte):
        if code not in donnees:
            continue
        v = vente_officielle(analyser(donnees[code]), achat)
        if not v:
            continue
        cle = hmac.new(topic.encode(), f"vente|{code}|{achat}|{v[0]}".encode(), hashlib.sha256).hexdigest()
        if cle in etat:
            continue
        texte_msg = message(code, *v)
        if texte_msg not in faits:                   # deux achats de la même action : une seule notification
            envoyer(topic, *texte_msg)
            faits.add(texte_msg)
        etat.append(cle)


def lancer(donnees):
    """Renvoie False si la vérification a échoué."""
    topic, texte = os.environ.get("NTFY_TOPIC", "").strip(), os.environ.get("POSITIONS", "").strip()
    if not topic or not texte:
        print("Alertes de vente inactives : secret NTFY_TOPIC ou POSITIONS absent.")
        return True
    try:
        etat = json.loads(FICHIER_ETAT.read_text())
    except (OSError, ValueError):
        etat = []
    try:
        verifier(topic, texte, donnees, etat)
        print("Ventes vérifiées.")
        return True
    except Exception as e:                           # type d'erreur seulement : le journal est public
        print("Vérification des ventes impossible :", type(e).__name__)
        return False
    finally:
        FICHIER_ETAT.parent.mkdir(exist_ok=True)
        FICHIER_ETAT.write_text(json.dumps(etat[-500:]))
