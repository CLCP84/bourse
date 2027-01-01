#!/usr/bin/env python3
"""Alertes d'achat (avec stop et objectif) selon les conditions d'achat des règles officielles 2027 du simulateur :
tendance haussière sur 6 mois et sur 6 semaines, repli sous la MM50 (en journalier), puis bougie Heikin Ashi doji.

Utilisation : python alertes_achat.py               envoie les alertes (NTFY_TOPIC = nom du sujet ntfy)
              python alertes_achat.py --simulation  affiche les signaux sans rien envoyer
              python alertes_achat.py --test        envoie une notification de test
Les réglages de la stratégie (SEMAINES_TENDANCE, DUREE_MAX_REPLI, SEUIL_DOJI...) sont en haut
de scanner_heikin_ashi.py. Chaque doji n'est signalé qu'une fois (fichier etat_alertes.json).
"""
import os
import sys
import json
import datetime as dt
import urllib.request
from pathlib import Path
from urllib.parse import quote

import alertes_vente
from scanner_heikin_ashi import analyser, telecharger, niveaux, devise, taux_changes, decimales, ZONES, NOMS, SEMAINES_TENDANCE, ticker_prt

SERVEUR = "https://ntfy.sh/"
FICHIER_ETAT = Path("etat_alertes.json")


def envoyer(topic, titre, message, lien=None):
    charge = {"topic": topic, "title": titre, "message": message, "priority": 4,
              "tags": ["chart_with_upwards_trend"]}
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


def trouver_signaux(donnees):
    """Actions dont la dernière séance terminée est un signal d'achat des règles officielles 2027 (colonne « alerte », comme le simulateur)."""
    trouves = []
    for code, df in donnees.items():
        a = analyser(df)
        d = a.iloc[-1]
        if d.alerte:
            cours = float(df.Close.iloc[-1])
            trouves.append((code, df.index[-1].date(), cours, d, niveaux(cours, float(df.Low.iloc[-1]), float(d.mm50))))
    return sorted(trouves, key=lambda x: -x[3].hausse_avant)


def message(code, date, cours, d, n, taux=None):
    nom = NOMS.get(code, code)
    dv, k = devise(code), decimales(cours)
    titre = f"Doji en repli : {nom} ({ticker_prt(code)})"
    texte = (f"Bougie doji du {date:%d/%m} sous la MM50 ({d.ecart:+.1f} %), "
             f"{int(d.jours_sous)} séance(s) sous la MM50.\n"
             f"Avant le repli : {d.hausse_avant:+.0f} % sur {SEMAINES_TENDANCE} semaines.\n"
             f"Clôture {cours:.{k}f} {dv} · {ZONES.get(code, '')}\n"
             f"Stop {n['stop']:.{k}f} {dv} (−{n['risque_pct']:.1f} %) · Objectif MM50 {n['objectif']:.{k}f} {dv} (+{n['gain_pct']:.1f} %)\n"
             + (f"À l'ouverture : acheter seulement entre {n['ouv_min']:.{k}f} et {n['objectif']:.{k}f} {dv}\n" if n["ouv_min"] < n["objectif"]
                else "Pas d'achat selon les règles 2027 : stop trop proche de la MM50\n")
             + f"Gain/risque {n['ratio']:.1f} : {n['verdict']}")
    taux = (taux or {}).get(dv)
    if taux:
        texte += (f"\nEn euros (1 € = {taux:.4f} {dv}) : cours ≈ {cours / taux:.2f} € · stop ≈ {n['stop'] / taux:.2f} € "
                  f"· objectif ≈ {n['objectif'] / taux:.2f} €")
    return titre, texte, "https://fr.finance.yahoo.com/quote/" + quote(code)


def main():
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if "--test" in sys.argv:
        if not topic:
            sys.exit("Définissez NTFY_TOPIC (le nom de votre sujet ntfy).")
        envoyer(topic, "Test réussi", "Les alertes d'achat arriveront sur ce téléphone.")
        print("Notification de test envoyée.")
        return
    simulation = "--simulation" in sys.argv

    donnees = telecharger(list(ZONES))
    if not donnees:
        sys.exit("Aucune donnée reçue : Yahoo Finance n'a rien renvoyé.")
    signaux = trouver_signaux(donnees)
    etat = charger_etat()
    taux = taux_changes() if signaux else None
    nouveaux = []
    for code, date, cours, d, n in signaux:
        cle = f"{code}|{date}"
        if cle in etat and not simulation:
            continue
        nouveaux.append((cle, code, date, cours, d, n))
    print(f"{len(donnees)} actions analysées, {len(signaux)} signal(aux) à la dernière séance, "
          f"{len(nouveaux)} nouveau(x).")
    for cle, code, date, cours, d, n in nouveaux:
        titre, texte, lien = message(code, date, cours, d, n, taux)
        print(f"- {titre} | {texte.splitlines()[0]}")
        if simulation:
            continue
        if topic:
            envoyer(topic, titre, texte, lien)
        etat.append(cle)
    if not simulation:
        FICHIER_ETAT.write_text(json.dumps(etat[-500:], indent=0))
        if not topic and nouveaux:
            print("(NTFY_TOPIC non défini : aucune notification envoyée.)")
        if not alertes_vente.lancer(donnees):
            sys.exit(1)


if __name__ == "__main__":
    main()
