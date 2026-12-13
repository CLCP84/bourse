#!/usr/bin/env python3
"""Alertes d'achat sur bougies HORAIRES (même stratégie Heikin Ashi que scanner_heikin_ashi.py).

Envoie une notification push (application gratuite ntfy sur l'iPhone) quand une action
remplit toutes les conditions sur la dernière bougie horaire terminée.

Utilisation : python alertes_horaires.py            (envoie les alertes si NTFY_TOPIC est défini)
              python alertes_horaires.py --test      (envoie une notification de test)
Nécessite scanner_heikin_ashi.py dans le même dossier.
"""
import os
import sys
import json
import datetime as dt
import urllib.request
from pathlib import Path
from urllib.parse import quote

import pandas as pd

from scanner_heikin_ashi import analyser, ZONES, NOMS

DUREE_BARRE = pd.Timedelta(hours=1)
FICHIER_ETAT = Path("etat_alertes.json")
SERVEUR = "https://ntfy.sh/"


def barres_terminees(df, maintenant):
    """Retire la bougie en cours : on ne garde que celles dont l'heure de fin est passée."""
    return df[df.index + DUREE_BARRE <= maintenant]


def signal_sur_derniere_barre(df, maintenant):
    """Retourne l'horodatage de la dernière bougie terminée si elle déclenche le signal."""
    df = barres_terminees(df, maintenant)
    if len(df) < 70:
        return None
    a = analyser(df)
    return df.index[-1] if bool(a.signal.iloc[-1]) else None


def telecharger_horaire(codes):
    import yfinance as yf
    donnees = {}
    for i in range(0, len(codes), 150):          # par lots, pour ne pas surcharger Yahoo
        lot = codes[i:i + 150]
        brut = yf.download(lot, period="60d", interval="60m", group_by="ticker",
                           auto_adjust=True, progress=False)
        for code in lot:
            try:
                df = brut[code][["Open", "High", "Low", "Close"]].dropna()
            except KeyError:
                continue
            if len(df):
                df.index = df.index.tz_convert("UTC")
                donnees[code] = df
    return donnees


def envoyer(topic, titre, message, lien=None):
    charge = {"topic": topic, "title": titre, "message": message, "priority": 4, "tags": ["chart_with_upwards_trend"]}
    if lien:
        charge["click"] = lien
    requete = urllib.request.Request(SERVEUR, data=json.dumps(charge).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(requete, timeout=20) as r:
        r.read()


def charger_etat():
    try:
        return json.loads(FICHIER_ETAT.read_text())
    except (OSError, ValueError):
        return []


def main():
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if "--test" in sys.argv:
        if not topic:
            sys.exit("Définissez NTFY_TOPIC (le nom de votre sujet ntfy).")
        envoyer(topic, "Test réussi", "Les alertes d'achat arriveront sur ce téléphone.")
        print("Notification de test envoyée.")
        return

    maintenant = pd.Timestamp.now(tz="UTC")
    donnees = telecharger_horaire(list(ZONES))
    if not donnees:
        sys.exit("Aucune donnée reçue.")

    etat = charger_etat()
    deja = set(etat)
    nouveaux = 0
    for code, df in donnees.items():
        horodatage = signal_sur_derniere_barre(df, maintenant)
        if horodatage is None:
            continue
        cle = f"{code}|{horodatage.isoformat()}"
        if cle in deja:
            continue
        nom = NOMS.get(code, code)
        heure = horodatage.tz_convert("Europe/Paris").strftime("%d/%m %H:%M")
        cours = df.Close.loc[horodatage]
        message = (f"{nom} ({code}) : signal d'achat sur la bougie horaire de {heure} (Paris). "
                   f"Clôture {cours:.2f}. Conditions de la stratégie réunies.")
        print(message)
        if topic:
            envoyer(topic, f"Signal : {nom}", message, "https://finance.yahoo.com/quote/" + quote(code))
        etat.append(cle)
        nouveaux += 1
    FICHIER_ETAT.write_text(json.dumps(etat[-500:], indent=0))
    print(f"{len(donnees)} actions analysées, {nouveaux} nouvelle(s) alerte(s).")
    if nouveaux and not topic:
        print("(NTFY_TOPIC non défini : aucune notification envoyée.)")


if __name__ == "__main__":
    main()
