#!/usr/bin/env python3
"""Alertes d'achat en deux temps, avec la même stratégie Heikin Ashi :

1. SÉLECTION JOURNALIÈRE : on repère les actions dont la dernière bougie journalière terminée
   remplit tous les critères (doji puis 2 bougies vertes, MM20 croisant la MM50, tendance haussière).
   Une action reste sous surveillance pendant DUREE_SURVEILLANCE séances.
2. TIMING HORAIRE : pour ces actions seulement, on applique la même stratégie sur les bougies
   d'une heure. Quand le signal horaire apparaît, notification push (application ntfy sur iPhone).

Chaque action n'est signalée qu'une fois par signal journalier.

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

# ---------------- RÉGLAGES (modifiables) ----------------
DUREE_SURVEILLANCE = 3          # une action reste suivie 3 séances après son signal journalier
EXIGER_CROISEMENT_HORAIRE = True  # True : même modèle complet en horaire (croisement MM20/MM50 récent
                                  # inclus). False : seulement doji + 2 vertes, MM20 > MM50, tendance.

# Filtres de renfort sur la bougie horaire du signal (True = actif, False = ignoré)
FILTRE_VOLUME = True            # volume de la bougie > moyenne des dernières bougies
VOLUME_NB_BARRES = 20           #   moyenne calculée sur les 20 bougies précédentes
VOLUME_RATIO = 1.0              #   1.0 = au-dessus de la moyenne ; 1.5 = 50 % au-dessus
FILTRE_VWAP = True              # clôture au-dessus du VWAP de la séance
FILTRE_HEURE = True             # pas dans les 30 premières minutes ; actions .PA : pas entre 12 h et 14 h
EXIGER_MOMENT_ACTIF = False     # True : seulement ouverture américaine (15 h 30 Paris) ou dernière heure
FILTRE_CASSURE = True           # clôture au-dessus du plus haut de la première heure de la séance
# --------------------------------------------------------
DUREE_BARRE = pd.Timedelta(hours=1)
FICHIER_ETAT = Path("etat_alertes.json")
SERVEUR = "https://ntfy.sh/"


def maintenant_utc():
    return pd.Timestamp.now(tz="UTC")


def barres_terminees(df, maintenant):
    """Retire la bougie en cours : on ne garde que celles dont l'heure de fin est passée."""
    return df[df.index + DUREE_BARRE <= maintenant]


def signal_sur_derniere_barre(df, maintenant):
    """Retourne l'horodatage de la dernière bougie horaire terminée si elle déclenche le signal."""
    df = barres_terminees(df, maintenant)
    if len(df) < 70:
        return None
    a = analyser(df)
    if EXIGER_CROISEMENT_HORAIRE:
        ok = a.signal.iloc[-1]
    else:
        ok = a.motif.iloc[-1] and a.monte.iloc[-1] and a.mm20.iloc[-1] > a.mm50.iloc[-1]
    return df.index[-1] if bool(ok) else None


def marche(code):
    """Fuseau et horaires d'ouverture/fermeture de la place de l'action (heure locale)."""
    if code.endswith(".PA"):
        return "Europe/Paris", 9 * 60, 17 * 60 + 30
    return "America/New_York", 9 * 60 + 30, 16 * 60


def verifier_filtres(code, df, horodatage):
    """Vérifie les filtres de renfort sur la bougie horodatée. Retourne (ok, [explications])."""
    fuseau, ouverture, fermeture = marche(code)
    local = df.index.tz_convert(fuseau)
    i = df.index.get_loc(horodatage)
    debut = local[i].hour * 60 + local[i].minute
    fin = debut + 60
    jour = df[local.date == local[i].date()]
    jour = jour[jour.index <= horodatage]
    raisons, infos = [], []
    a_volume = "Volume" in df.columns and df.Volume.iloc[-1] > 0

    if FILTRE_VOLUME and a_volume:
        precedent = df.Volume.iloc[max(0, i - VOLUME_NB_BARRES):i]
        moyenne = precedent[precedent > 0].mean()
        if pd.notna(moyenne) and moyenne > 0:
            rapport = df.Volume.iloc[i] / moyenne
            (infos if rapport > VOLUME_RATIO else raisons).append(f"volume x{rapport:.1f} la moyenne")

    if FILTRE_VWAP and a_volume and jour.Volume.sum() > 0:
        vwap = (((jour.High + jour.Low + jour.Close) / 3) * jour.Volume).sum() / jour.Volume.sum()
        cloture = df.Close.iloc[i]
        (infos if cloture > vwap else raisons).append(
            f"clôture {cloture:.2f} {'au-dessus du' if cloture > vwap else 'sous le'} VWAP {vwap:.2f}")

    if FILTRE_HEURE:
        if fin - ouverture < 30:
            raisons.append("dans les 30 premières minutes de la séance")
        elif fuseau == "Europe/Paris" and not (fin <= 12 * 60 or debut >= 14 * 60):
            raisons.append("creux de midi (12 h à 14 h)")
        else:
            infos.append("hors ouverture et creux de midi")

    actif = (debut < ouverture + 60 and debut >= ouverture) or fin > fermeture - 60
    if fuseau == "Europe/Paris":
        paris = local[i].hour * 60 + local[i].minute
        actif = actif or (paris < 16 * 60 + 30 and paris + 60 > 15 * 60 + 30)   # ouverture américaine
    if EXIGER_MOMENT_ACTIF and not actif:
        raisons.append("pas à un moment très actif (ouverture américaine ou dernière heure)")
    elif actif:
        infos.append("moment très actif")

    if FILTRE_CASSURE:
        if len(jour) < 2:
            raisons.append("bougie d'ouverture : pas de cassure possible")
        else:
            haut = jour.High.iloc[0]
            cloture = df.Close.iloc[i]
            (infos if cloture > haut else raisons).append(
                f"clôture {cloture:.2f} {'au-dessus du' if cloture > haut else 'sous le'} plus haut de la 1re heure {haut:.2f}")
    return (not raisons), (raisons if raisons else infos)


def selection_journaliere(donnees_j):
    """{code: date du dernier signal journalier} pour les actions encore sous surveillance."""
    selection = {}
    for code, df in donnees_j.items():
        if len(df) < 70:
            continue
        signaux = analyser(df).signal.tail(DUREE_SURVEILLANCE)
        if signaux.any():
            selection[code] = signaux[signaux].index[-1].date()
    return selection


def _telecharger(codes, periode, intervalle):
    import yfinance as yf
    resultat = {}
    for i in range(0, len(codes), 150):          # par lots, pour ne pas surcharger Yahoo
        lot = codes[i:i + 150]
        brut = yf.download(lot, period=periode, interval=intervalle, group_by="ticker",
                           auto_adjust=True, progress=False)
        for code in lot:
            try:
                df = brut[code][["Open", "High", "Low", "Close", "Volume"]]
            except KeyError:
                continue
            df = df.dropna(subset=["Open", "High", "Low", "Close"]).copy()
            df["Volume"] = df["Volume"].fillna(0)
            if len(df):
                resultat[code] = df
    return resultat


def telecharger_journalier(codes):
    """Bougies journalières terminées (la séance du jour, inachevée, est retirée)."""
    donnees = _telecharger(codes, "1y", "1d")
    aujourdhui = pd.Timestamp.now(tz="UTC").date()
    return {c: df[df.index.date < aujourdhui] for c, df in donnees.items()}


def telecharger_horaire(codes):
    donnees = _telecharger(codes, "60d", "60m")
    for df in donnees.values():
        df.index = df.index.tz_convert("UTC")
    return donnees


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


def main():
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if "--test" in sys.argv:
        if not topic:
            sys.exit("Définissez NTFY_TOPIC (le nom de votre sujet ntfy).")
        envoyer(topic, "Test réussi", "Les alertes d'achat arriveront sur ce téléphone.")
        print("Notification de test envoyée.")
        return

    maintenant = maintenant_utc()
    etat = charger_etat()
    deja = set(etat)

    # 1. sélection journalière
    journalier = telecharger_journalier(list(ZONES))
    if not journalier:
        sys.exit("Aucune donnée journalière reçue.")
    selection = selection_journaliere(journalier)
    print(f"{len(journalier)} actions analysées (journalier) : {len(selection)} sous surveillance"
          + (" : " + ", ".join(NOMS.get(c, c) for c in selection) if selection else "."))

    # 2. timing horaire, pour ces actions seulement
    nouveaux = 0
    if selection:
        horaire = telecharger_horaire(list(selection))
        for code, df in horaire.items():
            horodatage = signal_sur_derniere_barre(df, maintenant)
            if horodatage is None:
                continue
            jour = selection[code]
            cle_jour = f"{code}|J|{jour}"          # une seule alerte par signal journalier
            cle_barre = f"{code}|{horodatage.isoformat()}"
            if cle_jour in deja or cle_barre in deja:
                continue
            nom = NOMS.get(code, code)
            ok, details = verifier_filtres(code, barres_terminees(df, maintenant), horodatage)
            if not ok:
                print(f"{nom} ({code}) : signal horaire écarté, " + " ; ".join(details))
                continue
            heure = horodatage.tz_convert("Europe/Paris").strftime("%d/%m %H:%M")
            cours = df.Close.loc[horodatage]
            message = (f"{nom} ({code}) : signal d'achat horaire, bougie de {heure} (Paris), "
                       f"après un signal journalier du {jour:%d/%m}. Clôture {cours:.2f}. "
                       + " · ".join(details) + ".")
            print(message)
            if topic:
                envoyer(topic, f"Signal : {nom}", message,
                        "https://finance.yahoo.com/quote/" + quote(code))
            etat += [cle_jour, cle_barre]
            nouveaux += 1
    FICHIER_ETAT.write_text(json.dumps(etat[-500:], indent=0))
    print(f"{nouveaux} nouvelle(s) alerte(s).")
    if nouveaux and not topic:
        print("(NTFY_TOPIC non défini : aucune notification envoyée.)")


if __name__ == "__main__":
    main()
