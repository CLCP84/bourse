#!/usr/bin/env python3
"""Test sur le passé de la règle : tendance haussière -> repli sous la MM50 -> doji Heikin Ashi.

Utilisation : python backtest.py              cours réels (3 ans, Yahoo Finance), page resultats_backtest.html
              python backtest.py --demo       cours FICTIFS (pour vérifier le fonctionnement)
              python backtest.py --notifier   envoie aussi un résumé sur ntfy (variable NTFY_TOPIC)
Sur GitHub, le résultat s'affiche aussi dans le « Summary » du lancement.

Hypothèses : achat à l'OUVERTURE de la séance qui suit le signal (l'alerte arrive le matin),
sortie à la clôture N séances plus tard. Frais et écart achat/vente NON comptés.
Un même titre n'est compté qu'une fois tous les 10 séances (pas de signaux en double).
"""
import os
import sys
import json
import html
import itertools
import datetime as dt
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

import scanner_heikin_ashi as s

HORIZONS = (5, 10, 20)
DELAI_ENTRE_SIGNAUX = 10      # séances minimum entre deux signaux du même titre
H_STOP = 20                   # durée maximale du trade avec stop et objectif
GRILLE = {"SEMAINES_TENDANCE": (4, 6, 8), "SEUIL_DOJI": (0.05, 0.10, 0.15), "DUREE_MAX_REPLI": (10, 15, 25)}


def indice(code):
    z = s.ZONES.get(code, "")
    return "Euronext Paris" if "Euronext" in z else ("S&P 500" if "S&P" in z else "Nasdaq")


def preparer(donnees):
    """Pour chaque jour i : rendement si achat à l'ouverture de i+1 et vente h séances plus tard."""
    prep = {}
    for code, df in donnees.items():
        o, c = df.Open.values, df.Close.values
        n = len(df)
        fwd = {}
        for h in HORIZONS:
            f = np.full(n, np.nan)
            if n > h + 1:
                f[:n - 1 - h] = c[1 + h:] / o[1:n - h] - 1
            fwd[h] = f
        prep[code] = fwd
    return prep


def trade_stop_objectif(df, a, i):
    """Achat à l'ouverture de i+1 ; stop sous le plus bas du doji, objectif = retour sur la MM50.
    Si stop et objectif sont touchés le même jour, on suppose le stop (hypothèse prudente).
    Renvoie (rendement, motif) ou None si le trade n'est pas simulable."""
    e = i + 1
    if e + H_STOP >= len(df):
        return None
    entree = df.Open.iloc[e]
    stop, cible = df.Low.iloc[i], a.mm50.iloc[i]
    if not (stop < entree < cible):
        return None
    for k in range(e, e + H_STOP + 1):
        o, h, l = df.Open.iloc[k], df.High.iloc[k], df.Low.iloc[k]
        if k > e and o <= stop:
            return o / entree - 1, "stop"
        if l <= stop:
            return stop / entree - 1, "stop"
        if k > e and o >= cible:
            return o / entree - 1, "objectif"
        if h >= cible:
            return cible / entree - 1, "objectif"
    return df.Close.iloc[e + H_STOP] / entree - 1, "durée"


def signaux(donnees, prep, avec_trade=False):
    """Tous les signaux (avec délai entre deux signaux d'un même titre) et leurs rendements."""
    lignes = []
    for code, df in donnees.items():
        a = s.analyser(df)
        dernier = -10**9
        for i in np.flatnonzero(a.signal.values):
            if i - dernier < DELAI_ENTRE_SIGNAUX:
                continue
            dernier = i
            ligne = {"code": code, "date": df.index[i], "indice": indice(code)}
            for h in HORIZONS:
                ligne[h] = prep[code][h][i]
            if avec_trade:
                t = trade_stop_objectif(df, a, i)
                ligne["trade"], ligne["motif"] = (t if t else (np.nan, ""))
            lignes.append(ligne)
    return pd.DataFrame(lignes)


def reperes(donnees, prep):
    """Moyennes de comparaison : tous les jours / en repli sans doji / en repli avec doji."""
    cat = {"tous": [], "repli": [], "signal": []}
    for code, df in donnees.items():
        a = s.analyser(df)
        valide = np.arange(len(df)) >= 80
        masques = {"tous": valide, "repli": valide & a.repli.values & ~a.doji.values,
                   "signal": valide & a.signal.values}
        for nom, m in masques.items():
            cat[nom].append(np.column_stack([prep[code][h][m] for h in HORIZONS]))
    res = {}
    for nom, parts in cat.items():
        arr = np.vstack(parts) if parts else np.empty((0, len(HORIZONS)))
        res[nom] = {h: arr[:, j][~np.isnan(arr[:, j])] for j, h in enumerate(HORIZONS)}
    return res


def stats(r):
    r = np.asarray(r, float)
    r = r[~np.isnan(r)]
    if len(r) == 0:
        return None
    return {"n": len(r), "gagnants": np.mean(r > 0), "moy": r.mean(), "med": np.median(r),
            "pire": r.min(), "meilleur": r.max()}


def pct(v, signe=True):
    return "—" if v is None or np.isnan(v) else (f"{v * 100:+.2f} %" if signe else f"{v * 100:.0f} %")


def construire(donnees, demo):
    prep = preparer(donnees)
    defauts = {k: getattr(s, k) for k in GRILLE}
    sections = []
    duree = f"{min(df.index[0] for df in donnees.values()):%m/%Y} à {max(df.index[-1] for df in donnees.values()):%m/%Y}"

    # 1) règle par défaut
    sig = signaux(donnees, prep, avec_trade=True)
    ref = reperes(donnees, prep)
    entete = (f"{len(donnees)} actions, période {duree}. Réglages actuels : tendance {defauts['SEMAINES_TENDANCE']} semaines, "
              f"doji {defauts['SEUIL_DOJI']:.0%}, repli max {defauts['DUREE_MAX_REPLI']} séances.")
    if sig.empty:
        sections.append(("Résultat", [], [], "Aucun signal sur la période : la règle est trop stricte pour ces données."))
        return entete, sections

    lignes = []
    for h in HORIZONS:
        st = stats(sig[h])
        b = {k: np.mean(ref[k][h]) if len(ref[k][h]) else np.nan for k in ref}
        lignes.append([f"{h} séances après l'achat", st["n"], pct(st["gagnants"], False), pct(st["moy"]), pct(st["med"]),
                       pct(st["pire"]), pct(b["tous"]), pct(b["repli"])])
    sections.append(("1. La règle telle qu'elle est (achat à l'ouverture le lendemain du doji)",
                     ["Sortie", "Signaux", "Gagnants", "Gain moyen", "Médiane", "Pire cas",
                      "Moyenne tous les jours", "Moyenne en repli sans doji"], lignes,
                     "À lire : la règle est utile si son gain moyen dépasse nettement les deux colonnes de comparaison. "
                     "Si « en repli sans doji » fait aussi bien, le doji n'apporte rien."))

    # 2) stop + objectif
    t = sig.dropna(subset=["trade"])
    if len(t):
        r = t.trade
        g, p = r[r > 0], r[r <= 0]
        motifs = t.motif.value_counts()
        sections.append(("2. Avec un stop (sous le plus bas du doji) et un objectif (retour sur la MM50)",
                         ["Trades", "Gagnants", "Gain moyen", "Gain moyen des gagnants", "Perte moyenne des perdants",
                          "Objectif atteint", "Stop touché", "Sortie au bout de 20 séances"],
                         [[len(t), pct((r > 0).mean(), False), pct(r.mean()), pct(g.mean() if len(g) else np.nan),
                           pct(p.mean() if len(p) else np.nan), motifs.get("objectif", 0), motifs.get("stop", 0),
                           motifs.get("durée", 0)]],
                         "Si le stop et l'objectif sont touchés le même jour, on suppose le stop. Trades non simulables écartés."))

    # 3) par indice
    lignes = []
    for nom in ("Euronext Paris", "S&P 500", "Nasdaq"):
        sub = sig[sig.indice == nom]
        if len(sub):
            st = stats(sub[10]); st20 = stats(sub[20])
            lignes.append([nom, len(sub), pct(st["gagnants"], False), pct(st["moy"]), pct(st20["moy"] if st20 else np.nan)])
    sections.append(("3. Par indice", ["Indice", "Signaux", "Gagnants à 10 séances", "Gain moyen à 10 séances",
                                       "Gain moyen à 20 séances"], lignes,
                     "Le S&P 500 et le Nasdaq partagent des actions : les doubles sont rangées sous S&P 500."))

    # 4) comparaison de réglages, avec les deux moitiés de la période
    lignes = []
    milieu_global = sig.date.median()
    for sem, seuil, dur in itertools.product(*GRILLE.values()):
        s.SEMAINES_TENDANCE, s.SEUIL_DOJI, s.DUREE_MAX_REPLI = sem, seuil, dur
        g = signaux(donnees, prep)
        if g.empty:
            continue
        st = stats(g[10]); st20 = stats(g[20])
        m1 = g[g.date <= milieu_global][20].mean(); m2 = g[g.date > milieu_global][20].mean()
        actuel = (sem, seuil, dur) == (defauts["SEMAINES_TENDANCE"], defauts["SEUIL_DOJI"], defauts["DUREE_MAX_REPLI"])
        lignes.append([("► " if actuel else "") + f"{sem} sem. / doji {seuil:.0%} / repli {dur} séances", len(g),
                       pct(st["gagnants"], False), pct(st["moy"]), pct(st20["moy"] if st20 else np.nan),
                       pct(m1), pct(m2)])
    for k, v in defauts.items():
        setattr(s, k, v)
    sections.append(("4. Comparaison de réglages (► = réglage actuel)",
                     ["Réglage", "Signaux", "Gagnants à 10 séances", "Gain moyen à 10 séances",
                      "Gain moyen à 20 séances", "1re moitié de la période", "2e moitié"], lignes,
                     "Ne retiens un réglage que s'il est bon dans les DEUX moitiés de la période et avec assez de signaux "
                     "(au moins une centaine). Le meilleur chiffre sur 27 essais est souvent dû au hasard."))
    return entete, sections


NOTES = ("Limites : les listes d'actions sont celles d'aujourd'hui (les entreprises sorties des indices après une chute n'y sont pas), "
         "ce qui flatte un peu les résultats. Frais et écart achat/vente non comptés. Les signaux d'un même jour sont souvent liés "
         "(krach). Un bon résultat passé ne garantit pas le futur. Ceci n'est pas un conseil en investissement.")


def en_texte(entete, sections, demo):
    out = ["TEST SUR LE PASSÉ" + (" (DONNÉES FICTIVES)" if demo else ""), entete, ""]
    for titre, cols, lignes, note in sections:
        out.append(titre)
        for l in lignes:
            out.append("  " + " | ".join(str(x) for x in l))
        out += ["  " + note, ""]
    return "\n".join(out + [NOTES])


def en_markdown(entete, sections, demo):
    out = ["# Test sur le passé" + (" (données FICTIVES)" if demo else ""), entete, ""]
    for titre, cols, lignes, note in sections:
        out.append(f"### {titre}")
        if cols:
            out += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
            out += ["| " + " | ".join(str(x) for x in l) + " |" for l in lignes]
        out += ["", f"_{note}_", ""]
    return "\n".join(out + [NOTES])


def en_html(entete, sections, demo):
    corps = []
    for titre, cols, lignes, note in sections:
        tete = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
        lg = "".join("<tr>" + "".join(f"<td>{html.escape(str(x))}</td>" for x in l) + "</tr>" for l in lignes)
        corps.append(f"<h2>{html.escape(titre)}</h2><div class='t'><table><tr>{tete}</tr>{lg}</table></div>"
                     f"<p class='n'>{html.escape(note)}</p>")
    bandeau = "<div class='d'>DONNÉES FICTIVES : ne pas utiliser pour investir.</div>" if demo else ""
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark"><title>Test sur le passé</title><style>
body{{font:15px/1.5 system-ui,sans-serif;margin:0;padding:16px;background:#f4f6fa;color:#111}}
@media(prefers-color-scheme:dark){{body{{background:#0f1218;color:#e8ebf0}}th{{background:#1b2130}}td,th{{border-color:#2a3142}}}}
h1{{font-size:20px}}h2{{font-size:16px;margin:26px 0 8px}}.t{{overflow-x:auto}}table{{border-collapse:collapse;min-width:100%}}
td,th{{border:1px solid #d5dae3;padding:6px 10px;text-align:right;white-space:nowrap}}th{{background:#e8ecf3}}
td:first-child,th:first-child{{text-align:left}}.n{{font-size:13px;opacity:.75}}.d{{background:#f6d8a8;color:#222;padding:8px 12px;border-radius:8px}}
</style></head><body><h1>Test sur le passé : doji pendant un repli sous la MM50</h1>{bandeau}<p>{html.escape(entete)}</p>
{''.join(corps)}<p class='n'>{html.escape(NOTES)}</p></body></html>"""


def notifier(topic, texte):
    charge = {"topic": topic, "title": "Test sur le passé terminé", "message": texte[:3800], "priority": 3}
    req = urllib.request.Request("https://ntfy.sh/", data=json.dumps(charge).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=20).read()


def resume_court(sections):
    """Quelques lignes pour la notification."""
    out = []
    for titre, cols, lignes, _ in sections[:2]:
        out.append(titre.split("(")[0].strip())
        for l in lignes:
            out.append("• " + " | ".join(str(x) for x in l[:6]))
    return "\n".join(out) + "\nDétail : Actions > Test sur le passé > Summary."


def main():
    demo = "--demo" in sys.argv
    codes = list(s.ZONES_SIM)
    donnees = (s.donnees_demo if demo else s.telecharger)(codes)
    if not donnees:
        sys.exit("Aucune donnée reçue : Yahoo Finance n'a rien renvoyé.")
    entete, sections = construire(donnees, demo)
    Path("resultats_backtest.html").write_text(en_html(entete, sections, demo), encoding="utf-8")
    texte = en_texte(entete, sections, demo)
    print(texte)
    resume = os.environ.get("GITHUB_STEP_SUMMARY")
    if resume:
        with open(resume, "a", encoding="utf-8") as f:
            f.write(en_markdown(entete, sections, demo))
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if "--notifier" in sys.argv and topic and not demo:
        notifier(topic, resume_court(sections))
    print("\nPage créée : resultats_backtest.html")


if __name__ == "__main__":
    main()
