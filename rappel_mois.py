#!/usr/bin/env python3
"""Rappel ntfy le dernier jour ouvré de chaque mois : saisir le relevé des comptes et sauvegarder.

Lancé par GitHub (rappel.yml) les jours 26 à 31 ; le programme ne s'exécute vraiment que si
c'est le dernier jour ouvré du mois (week-ends pris en compte, jours fériés non).

  NTFY_TOPIC=nom-du-sujet python3 rappel_mois.py          envoie le rappel si c'est le bon jour
  NTFY_TOPIC=nom-du-sujet python3 rappel_mois.py --test   envoie un rappel de test tout de suite
  python3 rappel_mois.py --date 2027-04-30                dit seulement si ce jour-là serait un jour de rappel
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from zoneinfo import ZoneInfo

SERVEUR = "https://ntfy.sh/"
PAGE = "https://pat130484.github.io/bourse/#performance"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
        "octobre", "novembre", "décembre"]


def dernier_jour_ouvre(d):
    """Vrai si d est un jour de semaine et que le prochain jour de semaine tombe dans un autre mois."""
    if d.weekday() >= 5:
        return False
    n = d + dt.timedelta(days=1)
    while n.weekday() >= 5:
        n += dt.timedelta(days=1)
    return n.month != d.month


def texte(d):
    mois = f"{MOIS[d.month - 1]} {d.year}"
    if d.month == 12 and d.year == 2026:
        return ("Point de départ 2027",
                "Dernier jour ouvré de 2026 : note la valeur de ton CTO (Trade Republic) et de ton PEA (Bourse Direct), "
                "puis saisis-les comme point de départ de l'objectif 2027.")
    if d.month == 12:
        return (f"Relevé de {mois}",
                "Dernier relevé de l'année : saisis la valeur de tes comptes pour voir si l'objectif de +12,68 % est atteint, "
                "puis télécharge une sauvegarde.")
    return (f"Relevé de {mois}",
            "Dernier jour ouvré du mois : saisis la valeur de ton CTO (Trade Republic) et de ton PEA (Bourse Direct), "
            "puis télécharge une sauvegarde.")


def envoyer(topic, titre, message):
    charge = {"topic": topic, "title": titre, "message": message, "priority": 3, "tags": ["calendar"], "click": PAGE}
    requete = urllib.request.Request(SERVEUR, data=json.dumps(charge).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(requete, timeout=20) as r:
        r.read()


def main():
    args = sys.argv[1:]
    if "--date" in args:
        d = dt.date.fromisoformat(args[args.index("--date") + 1])
        print(f"{d} : " + ("jour de rappel" if dernier_jour_ouvre(d) else "pas de rappel"))
        return
    d = dt.datetime.now(ZoneInfo("Europe/Paris")).date()
    test = "--test" in args
    if not test and not dernier_jour_ouvre(d):
        print(f"{d} : ce n'est pas le dernier jour ouvré du mois, rien à envoyer.")
        return
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        sys.exit("Définissez NTFY_TOPIC (le nom de votre sujet ntfy).")
    titre, message = ("Test du rappel de fin de mois", "Si tu lis ceci, le rappel mensuel fonctionne.") if test else texte(d)
    envoyer(topic, titre, message)
    print("Rappel envoyé :", titre)


if __name__ == "__main__":
    main()
