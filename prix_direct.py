#!/usr/bin/env python3
"""Publie les derniers cours (bougies de 5 minutes) des actions suivies dans prix.json.

Lancé régulièrement par GitHub pendant la Bourse (prix.yml). Le fichier est ensuite lu par la page à
chaque ouverture, et par le bouton « Actualiser les cours » du portefeuille. Il contient uniquement des cours publics :
aucune information sur ton portefeuille n'est envoyée ici.

  python3 prix_direct.py            cours réels (Yahoo Finance)
  python3 prix_direct.py --demo     cours fictifs, sans réseau
"""
import datetime as dt
import json
import random
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from scanner_heikin_ashi import ZONES

TAILLE_LOT = 100
FX = "EURUSD=X"


def extraire(df, lot, tz):
    """Dernier cours, plus bas de la séance (b) et clôture de la séance précédente de chaque code d'un lot téléchargé."""
    sortie = {}
    for c in lot:
        try:
            d = df[c] if isinstance(df.columns, pd.MultiIndex) else df
            d = d.dropna(subset=["Close"])
            s = d["Close"]
            if s.empty:
                continue
            idx = s.index.tz_localize("UTC") if s.index.tz is None else s.index
            jours = [d for d in idx.tz_convert(tz).date]
            dernier = jours[-1]
            passe = np.array([j < dernier for j in jours])
            avant = s[passe]
            bas = float(d["Low"][~passe].min())
            px = float(s.iloc[-1])
            if not px > 0:
                continue
            prev = float(avant.iloc[-1]) if len(avant) else None
            sortie[c] = {"p": round(px, 4), "v": round(prev, 4) if prev else None,
                         "t": int(idx[-1].timestamp())}
            if len(avant):
                sortie[c]["jv"] = [j for j in jours if j < dernier][-1]
            if bas > 0:
                sortie[c]["b"] = round(bas, 4)
        except Exception:
            continue
    return sortie


def corriger(res, df, lot, tz, maintenant=None):
    """Remplace par les clôtures officielles, lues dans les bougies journalières. La dernière bougie de 5 minutes
    ne contient pas le fixing de clôture de Paris (17 h 35) : la veille, et le cours une fois la séance finie."""
    fin = dt.time(17, 35) if tz == "Europe/Paris" else dt.time(16, 0)
    maintenant = maintenant or dt.datetime.now(ZoneInfo(tz))
    for c in lot:
        try:
            if c not in res:
                continue
            e = res[c]
            d = (df[c] if isinstance(df.columns, pd.MultiIndex) else df).dropna(subset=["Close"])
            clot = {i.date(): (float(x), float(b)) for i, x, b in zip(d.index, d["Close"], d["Low"])}
            jour = dt.datetime.fromtimestamp(e["t"], ZoneInfo(tz)).date()
            veille = e.pop("jv", None)               # date de la séance précédente
            if veille in clot and clot[veille][0] > 0:
                e["v"] = round(clot[veille][0], 4)
            cloture = dt.datetime.combine(jour, fin, ZoneInfo(tz))
            if jour in clot and clot[jour][0] > 0 and maintenant >= cloture + dt.timedelta(minutes=10):
                e["p"], e["t"] = round(clot[jour][0], 4), int(cloture.timestamp())
                if clot[jour][1] > 0:
                    e["b"] = round(min(e.get("b", clot[jour][1]), clot[jour][1]), 4)
        except Exception:
            continue


def telecharger_jour(yf, lot):
    return yf.download(lot, period="7d", interval="1d", group_by="ticker", progress=False,
                       threads=True, auto_adjust=False)


def telecharger(yf, lot):
    return yf.download(lot, period="2d", interval="5m", group_by="ticker", progress=False,
                       threads=True, auto_adjust=False)


def collecter(yf):
    codes = list(ZONES)
    marches = [([c for c in codes if c.endswith(".PA")], "Europe/Paris"),
               ([c for c in codes if not c.endswith(".PA")], "America/New_York")]
    res = {}
    for liste, tz in marches:
        for i in range(0, len(liste), TAILLE_LOT):
            lot = liste[i:i + TAILLE_LOT]
            try:
                res.update(extraire(telecharger(yf, lot), lot, tz))
            except Exception as e:
                print("  lot ignoré :", str(e)[:80])
        manquants = [c for c in liste if c not in res]
        for i in range(0, len(manquants), 50):          # un second essai pour les manquants
            lot = manquants[i:i + 50]
            try:
                res.update(extraire(telecharger(yf, lot), lot, tz))
            except Exception:
                pass
        for i in range(0, len(liste), TAILLE_LOT):
            lot = liste[i:i + TAILLE_LOT]
            try:
                corriger(res, telecharger_jour(yf, lot), lot, tz)
            except Exception as e:
                print("  clôtures officielles non lues pour un lot :", str(e)[:80])
    try:
        res.update(extraire(telecharger(yf, [FX]), [FX], "UTC"))
    except Exception:
        pass
    for e in res.values():
        e.pop("jv", None)
    return res


def demo():
    random.seed(7)
    now = int(time.time())
    res = {c: {"p": round(50 + random.random() * 300, 2), "v": round(50 + random.random() * 300, 2), "t": now}
           for c in ZONES}
    res[FX] = {"p": 1.1, "v": 1.09, "t": now}
    return res


def main():
    if "--demo" in sys.argv:
        res = demo()
    else:
        import yfinance as yf
        res = collecter(yf)
    total = len(ZONES) + 1
    print(f"VERIFICATION : prix reçus pour {len(res)} codes sur {total}")
    if FX not in res:
        print("VERIFICATION : taux EUR/USD indisponible")
    if len(res) < total * 0.5:
        print("Trop peu de cours reçus : le fichier n'est pas publié.")
        sys.exit(1)
    with open("prix.json", "w", encoding="utf-8") as f:
        json.dump({"genere": int(time.time()), "n": len(res), "cours": res}, f, separators=(",", ":"))
    print("prix.json écrit")


if __name__ == "__main__":
    main()
