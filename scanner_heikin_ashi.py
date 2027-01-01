#!/usr/bin/env python3
"""Scanner Heikin Ashi : action en tendance haussière depuis des semaines, repassée sous la MM50
(repli, en journalier), qui forme une bougie doji = signal d'achat à court terme.

Installation : pip install yfinance pandas
Utilisation  : python scanner_heikin_ashi.py          (cours réels, Yahoo Finance)
               python scanner_heikin_ashi.py --demo   (données FICTIVES, pour essayer)
Résultat     : tableau_de_bord.html (à ouvrir dans un navigateur)
"""
import base64
import sys
import hashlib
import json
import html
from urllib.parse import quote
import datetime as dt
from zoneinfo import ZoneInfo
import webbrowser
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------- RÉGLAGES (modifiables) ----------------
SEUIL_DOJI = 0.10        # corps HA <= 10 % de l'amplitude de la bougie
SEMAINES_TENDANCE = 6    # « plusieurs semaines » de tendance haussière avant le repli
PART_AU_DESSUS = 0.80    # part des séances passées au-dessus de la MM50 pendant cette période
STOP_MARGE = 0.005       # le stop est placé 0,5 % sous le plus bas de la bougie doji
DUREE_MAX_REPLI = 15     # séances maximum passées sous la MM50 (au-delà, le repli est trop long)
HORIZON_TEST = 20        # test historique : performance 20 séances après le signal
HISTORIQUE = "3y"
NB_TOP = 10              # nombre d'actions dans le classement des plus fortes hausses de la veille
URL_PRT = "https://www.prorealtime.com/fr/web"   # lien du bouton ProRealTime ; vide = bouton masqué

# Liste de départ (codes Yahoo Finance). Ajoutez ou retirez librement.
ACTIONS = {
    "Euronext Paris": "AC.PA AI.PA AIR.PA ALO.PA MT.PA CS.PA BNP.PA EN.PA CAP.PA CA.PA ACA.PA BN.PA DSY.PA EDEN.PA ENGI.PA EL.PA ERF.PA RMS.PA KER.PA LR.PA OR.PA MC.PA ML.PA ORA.PA RI.PA PUB.PA RNO.PA SAF.PA SGO.PA SAN.PA SU.PA GLE.PA STLAP.PA STMPA.PA HO.PA TTE.PA URW.PA VIE.PA DG.PA BVI.PA ENX.PA FGR.PA ADP.PA AF.PA AKE.PA AMUN.PA AYV.PA BIM.PA BOL.PA COFA.PA COV.PA AM.PA DEC.PA DIM.PA ELIS.PA ERA.PA ETL.PA EXA.PA FDJU.PA FRVIA.PA GFC.PA GTT.PA ICAD.PA IDL.PA IPN.PA IPS.PA LI.PA MF.PA MMT.PA NEX.PA NK.PA NXI.PA OVH.PA QDT.PA RCO.PA RUI.PA RXL.PA SCR.PA SESG.PA SK.PA SOI.PA SOP.PA SPIE.PA SW.PA TEP.PA TFI.PA TKO.PA TRI.PA UBI.PA VK.PA VRLA.PA WLN.PA ATO.PA CLARI.PA MERY.PA BEN.PA VIRP.PA ALTA.PA",
    "S&P 500": "MMM AOS ABT ABBV ACN ADBE AMD AFL A APD ABNB AKAM ALB ARE ALGN ALLE LNT ALL GOOGL GOOG MO AMZN AMCR AEE AEP AXP AIG AMT AWK AMP AME AMGN APH ADI AON APA APO AAPL AMAT APP APTV ACGL ADM ARES ANET AJG AIZ T ATO ADSK ADP AZO AVY AXON BKR BALL BAC BAX BDX BRK-B BBY BIIB BLK BX XYZ BE BNY BA BKNG BSX BMY AVGO BR BRO BF-B BG BXP CHRW CDNS CPT COF CAH CCL CARR CVNA CASY CAT CBOE CBRE CDW COR CNC CNP CF CRL SCHW CHTR CVX CMG CB CHD CIEN CI CINF CTAS CSCO C CFG CLX CME CMS KO CTSH COHR COIN CL CMCSA FIX COP ED STZ CEG COO CPRT GLW CPAY CSGP COST CRH CRWD CCI CSX CMI CVS DHR DRI DDOG DVA DECK DE DELL DAL DVN DXCM FANG DLR DG DLTR D DPZ DASH DOV DOW DHI DTE DUK DD ETN EBAY ECHO ECL EIX EW ELV EME EMR ETR EOG EQT EFX EQIX ERIE ESS EL EG EVRG P ES EXC EXE EXPE EXPD EXR XOM FFIV FDS FICO FAST FRT FDX FDXF FERG FIS FITB FSLR FE FISV FLEX F FTNT FTV FOXA FOX BEN FCX GRMN IT GE GEHC GEV GEN GNRC GD GIS GM GPC GILD GPN GL GDDY GS HAL HIG HAS HCA DOC HSIC HSY HPE HLT HD HONA HON HRL HST HWM HPQ HUBB HUM HBAN HII IBM IEX IDXX ITW ILMN INCY IR PODD INTC IBKR ICE IFF IP INTU ISRG IVZ INVH IQV IRM JBHT JBL JKHY J JNJ JCI JPM KDP KEY KEYS KMB KIM KMI KKR KLAC KHC KR LHX LH LRCX LVS LDOS LEN LII LLY LIN LYV LMT L LOW LULU LITE LYB MTB MPC MAR MRSH MLM MRVL MAS MA MKC MCD MCK MDT MRK META MET MTD MGM MCHP MU MSFT MAA MRNA MDLZ MPWR MNST MCO MS MOS MSI MSCI NDAQ NTAP NFLX NEM NWSA NWS NEE NKE NI NDSN NSC NTRS NOC NCLH NRG NUE NVDA NVR NXPI ORLY OXY OKTA ODFL OMC ON OKE ORCL OTIS PCAR PKG PLTR PANW PH PAYX PYPL PNR PEP PFE PCG PM PSX PNW PNC PPG PPL PFG PG PGR PLD PRU PTC PEG PSA PHM Q QCOM PWR DGX RL RJF RDDT O REG REGN RF RSG RMD RVTY HOOD RKT ROK ROL ROP ROST RCL RTX SPGI CRM SNDK SBAC SLB STX SRE NOW SN SHW SPG SKYD SWKS SJM SW SNA SOLV SO LUV SWK SBUX STT STLD STE SYK SMCI SYF SNPS SYY TMUS TROW TTWO TPR TRGP TGT TEL TDY TER TSLA TXN TPL TXT TMO TJX TKO TSCO TT TDG TRV TRMB TFC TWLO TYL TSN USB UBER UDR ULTA UNP UAL UPS URI UNH UHS VLO VEEV VTR VLTO VRSN VRSK VZ VRTX VRT VTRS VICI V VST VMRK VMC VYLR WRB GWW WAB WMT DIS WM WAT WEC WFC WELL WST WDC WY WSM WMB WTW WDAY WYNN XEL XYL YUM ZBRA ZBH ZTS",
    "Nasdaq": "AAPL MSFT NVDA AMZN META GOOGL TSLA AVGO COST NFLX ASML TMUS CSCO PEP LIN ADBE AMD AZN TXN QCOM INTU ISRG PDD AMGN BKNG HON AMAT ADP VRTX CMCSA PANW GILD ADI MU LRCX SBUX MELI KLAC REGN CRWD INTC CDNS SNPS CTAS MDLZ MAR PYPL ORLY ABNB MRVL CEG CSX FTNT DASH WDAY ADSK NXPI ROP CPRT PCAR AEP KDP FANG DDOG ODFL MNST FAST ROST PAYX TTD EA XEL VRSK KHC EXC LULU CCEP IDXX CTSH GEHC TEAM DXCM ON CDW GFS TTWO BIIB ZS MDB CSGP ARM APP PLTR AXON MSTR SHOP MCHP CHTR",
}

# Actions des 15 autres indices européens, ajoutées le 01/01/2027 (compositions de décembre 2026). Elles sont analysées comme les
# autres (signaux, alertes, portefeuille) mais n'entrent pas dans le simulateur ni dans les essais, dont les règles sont figées.
# Une action déjà suivie ci-dessus (Airbus, AstraZeneca, ASML...) n'est pas répétée ; une action cotée à plusieurs endroits n'a qu'un code.
EUROPE = {
    "Norvège (OBX)": "AKRBP.OL AKER.OL BNOR.OL BWLPG.OL DNB.OL EQNR.OL FRO.OL GJF.OL HAUTO.OL KOG.OL KMAR.OL MOWI.OL NAS.OL NOD.OL NHY.OL ORK.OL SALM.OL STB.OL SUBC.OL TEL.OL TGS.OL TOM.OL VAR.OL VEND.OL YAR.OL",
    "Belgique (BEL 20)": "ARGX.BR UCB.BR KBC.BR ABI.BR AGS.BR AED.BR ELI.BR ACKB.BR SYENS.BR GBLB.BR LOTB.BR UMI.BR DIE.BR WDP.BR SOF.BR AZE.BR APAM.AS SOLB.BR MELE.BR MONT.BR",
    "Autriche (ATX)": "EBS.VI VER.VI OMV.VI BG.VI ANDR.VI WIE.VI VOE.VI RBI.VI POS.VI CAI.VI EVN.VI ATS.VI POST.VI VIG.VI LNZ.VI UQA.VI MMK.VI CPI.VI STR.VI DOC.VI",
    "Pays-Bas (AEX)": "ABN.AS ADYEN.AS AGN.AS AD.AS AKZA.AS MT.AS ASM.AS ASRNL.AS BESI.AS CVC.AS DSFIR.AS EXO.AS HEIA.AS IMCD.AS INGA.AS KPN.AS NN.AS PHIA.AS PRX.AS RAND.AS REN.AS SHELL.AS UMG.AS UNA.AS WDP.BR WKL.AS SBMO.AS AALB.AS",
    "Portugal (PSI)": "BCP.LS EDP.LS GALP.LS EDPR.LS SON.LS JMT.LS RENE.LS NOS.LS NVG.LS CTT.LS EGL.LS SEM.LS COR.LS ALTR.LS IBS.LS TDSA.LS",
    "Grèce (Athènes)": "ALPHA.AT BELA.AT EUROB.AT ELLAKTOR.AT MTLN.AT ALWN.AT VIO.AT AEGN.AT EYDAP.AT OTOEL.AT TPEIR.AT CCH.L FOYRK.AT GEKTERNA.AT ELHA.AT EXAE.AT ELPE.AT HTO.AT INTRK.AT AKTR.AT BYLOT.AT AVAX.AT KRI.AT LAMDA.AT MOH.AT ETE.AT PPA.AT PPC.AT QUEST.AT SAR.AT OLTH.AT EYAPS.AT PLAT.AT TRASTOR.AT CREDIA.AT EKTER.AT ALMY.AT YKNOT.AT PROF.AT PRODEA.AT LAVI.AT PREMIA.AT CENER.AT ADMIE.AT PERF.AT TITC.AT INTEK.AT REALCONS.AT DIMAND.AT OPTIMA.AT TRESTATES.AT AIA.AT BOCHGR.AT AEM.AT NOVAL.AT FAIS.AT QLCO.AT SB.AT SBLK.AT",
    "Royaume-Uni (FTSE 100)": "III.L ABDN.L ADM.L AAF.L AMC.L ALW.L AAL.L ANTO.L ABF.L AUTO.L AV.L BAB.L BA.L BBY.L BARC.L BTRW.L BP.L BATS.L BLND.L BT-A.L BNZL.L BRBY.L CNA.L CCH.L CPG.L CCC.L CTEC.L CRDA.L DCC.L DGE.L DPLM.L EZJ.L EDV.L EXPN.L FCIT.L FRES.L GAW.L GLEN.L GSK.L HLN.L HLMA.L HSX.L HWDN.L HSBA.L ICG.L IHG.L IMI.L IMB.L INF.L IAG.MC ITRK.L INVP.L ITH.L JD.L BGEO.L KGF.L LAND.L LGEN.L LLOY.L LMP.L LSEG.L MNG.L MKS.L MRO.L MTLN.AT NG.L NWG.L NXT.L PSON.L PSH.L PCT.L PRU.L RKT.L REN.AS RTO.L RIO.L RR.L SGE.L SBRY.L SMT.L SGRO.L SVT.L SHELL.AS SMIN.L SN.L SPX.L SSE.L STAN.L SDLF.L STJ.L TSCO.L BBOX.L UNA.AS UU.L VOD.L WEIR.L WTB.L WPP.L",
    "Italie (FTSE MIB)": "A2A.MI AMP.MI AVIO.MI AZM.MI BGN.MI BMED.MI BMPS.MI BAMI.MI BPE.MI BC.MI BZU.MI CPR.MI ENEL.MI ENI.MI RACE.MI FCT.MI FBK.MI G.MI HER.MI ISP.MI INW.MI IG.MI LDO.MI LTMC.MI MB.MI MONC.MI NEXI.MI PIRC.MI PST.MI PRY.MI SPM.MI SRG.MI TPRO.MI TIT.MI TEN.MI TRN.MI UCG.MI UNI.MI",
    "Suisse (SMI)": "NOVN.SW ROP.SW NESN.SW ABBN.SW UBSG.SW CFR.SW ZURN.SW HOLN.SW SREN.SW LONN.SW GIVN.SW ALC.SW SIKA.SW AMRZ.SW SLHN.SW GEBN.SW PGHN.SW LOGN.SW GALD.SW SDZ.SW",
    "Suède (OMXS30)": "ABBN.SW ADDT-B.ST ALFA.ST ASSA-B.ST ATCO-A.ST BOL.ST EPI-A.ST EQT.ST ERIC-B.ST ESSITY-B.ST EVO.ST HM-B.ST HEXA-B.ST INDU-C.ST INVE-B.ST LIFCO-B.ST NIBE-B.ST NDA-FI.HE SAAB-B.ST SAND.ST SEB-A.ST SKA-B.ST SKF-B.ST SCA-B.ST SHB-A.ST SWED-A.ST TEL2-B.ST TELIA.ST VOLV-B.ST",
    "Irlande (ISEQ 20)": "A5G.IR BIRG.IR C5H.IR EG7.IR GL9.IR GVR.IR GRP.L HMSO.L IRES.IR KMR.L KRZ.IR KRX.IR OIZ.IR PTSB.IR RYA.IR UPR.IR HSW.L",
    "Espagne (IBEX 35)": "SAN.MC IBE.MC BBVA.MC ITX.MC CABK.MC FER.MC AMS.MC AENA.MC ACS.MC IAG.MC TEF.MC CLNX.MC REP.MC SAB.MC ELE.MC BKT.MC ANA.MC RED.MC MAP.MC MRL.MC IDR.MC MT.AS UNI.MC NTGY.MC GRF.MC FDR.MC ENG.MC LOG.MC SCYR.MC ACX.MC PUIG.MC COL.MC ROVI.MC SLR.MC TRE.MC",
    "Danemark (OMXC25)": "MAERSK-B.CO ALSYDB.CO AMBU-B.CO CARL-B.CO COLO-B.CO DANSKE.CO DEMANT.CO DSV.CO FLS.CO GMAB.CO GN.CO ISS.CO JYSK.CO NKT.CO NOVO-B.CO NSIS-B.CO PNDORA.CO ROCK-B.CO RBREW.CO TRMD-A.CO TRYG.CO VWS.CO ZEAL.CO ORSTED.CO",
    "Finlande (Helsinki 25)": "BITTI.HE ELISA.HE FORTUM.HE HIAB.HE HUH1V.HE KEMIRA.HE KESKOB.HE LUMO.HE KNEBV.HE KCR.HE MANTA.HE METSO.HE NESTE.HE NOKIA.HE TYRES.HE NDA-FI.HE ORNBV.HE OUT1V.HE QTCOM.HE SAMPO.HE STERV.HE TIETO.HE UPM.HE VALMT.HE WRT1V.HE",
    "Allemagne (DAX)": "ADS.DE ALV.DE BAS.DE BAYN.DE BEI.DE BMW.DE BNR.DE CBK.DE CON.DE DTG.DE DBK.DE DB1.DE DHL.DE DTE.DE EOAN.DE FRE.DE FME.DE G1A.DE HNR1.DE HEI.DE HEN3.DE HOT.DE IFX.DE MBG.DE MRK.DE MTX.DE MUV2.DE QIA.DE RHM.DE RWE.DE SAP.DE G24.DE SIE.DE ENR.DE SHL.DE SY1.DE VOW3.DE VNA.DE ZAL.DE",
}

# Chaque code avec sa ou ses places (ex. "S&P 500 + Nasdaq" quand il est dans les deux)
ZONES = {}
for _zone, _liste in ACTIONS.items():
    for _code in _liste.split():
        ZONES[_code] = f"{ZONES[_code]} + {_zone}" if _code in ZONES else _zone
ZONES_SIM = dict(ZONES)      # liste du simulateur et des essais : ne pas y ajouter d'actions avant la revue du 30 juin 2027
for _zone, _liste in EUROPE.items():
    for _code in _liste.split():
        ZONES[_code] = f"{ZONES[_code]} + {_zone}" if _code in ZONES else _zone

# Étiquettes « Bourse Direct », « PEA » et « CTO » des actions (établi le 01/01/2027). Critères officiels (BOI-RPPM-RCM-40-50-20-20, § 260 à 295) : siège de la société dans
# l'Union européenne, en Norvège, en Islande ou au Liechtenstein, et impôt sur les sociétés normal. La Bourse de cotation ne compte pas.
# Foncières cotées (SIIC et équivalents européens) exclues. Une action absente des deux listes est marquée « CTO » : toute nouvelle action
# doit donc y être ajoutée à la main, après vérification de son siège.
PEA = set("""
AC.PA AI.PA AIR.PA ALO.PA MT.PA CS.PA BNP.PA EN.PA CAP.PA CA.PA ACA.PA BN.PA DSY.PA EDEN.PA ENGI.PA EL.PA ERF.PA RMS.PA KER.PA LR.PA OR.PA MC.PA ML.PA
ORA.PA RI.PA PUB.PA RNO.PA SAF.PA SGO.PA SAN.PA SU.PA GLE.PA STLAP.PA STMPA.PA HO.PA TTE.PA VIE.PA DG.PA BVI.PA ENX.PA FGR.PA ADP.PA AF.PA AKE.PA
AMUN.PA AYV.PA BIM.PA BOL.PA COFA.PA AM.PA DEC.PA DIM.PA ELIS.PA ERA.PA ETL.PA EXA.PA FDJU.PA FRVIA.PA GTT.PA IDL.PA IPN.PA IPS.PA MF.PA MMT.PA NEX.PA
NK.PA NXI.PA OVH.PA QDT.PA RCO.PA RUI.PA RXL.PA SCR.PA SK.PA SOI.PA SOP.PA SPIE.PA SW.PA TEP.PA TFI.PA TKO.PA TRI.PA UBI.PA VK.PA VRLA.PA WLN.PA
ATO.PA CLARI.PA BEN.PA VIRP.PA ASML AKRBP.OL AKER.OL BNOR.OL DNB.OL EQNR.OL GJF.OL KOG.OL KMAR.OL MOWI.OL NAS.OL NOD.OL NHY.OL ORK.OL SALM.OL STB.OL
SUBC.OL TEL.OL TGS.OL TOM.OL VAR.OL VEND.OL YAR.OL ARGX.BR UCB.BR KBC.BR ABI.BR AGS.BR ELI.BR ACKB.BR SYENS.BR GBLB.BR LOTB.BR UMI.BR DIE.BR SOF.BR
AZE.BR APAM.AS SOLB.BR MELE.BR EBS.VI VER.VI OMV.VI BG.VI ANDR.VI WIE.VI VOE.VI RBI.VI POS.VI CAI.VI EVN.VI ATS.VI POST.VI VIG.VI LNZ.VI UQA.VI MMK.VI
CPI.VI STR.VI DOC.VI ADYEN.AS AD.AS AKZA.AS MT.AS ASM.AS ASRNL.AS BESI.AS EXO.AS HEIA.AS IMCD.AS INGA.AS KPN.AS NN.AS PHIA.AS PRX.AS RAND.AS UMG.AS
WKL.AS SBMO.AS AALB.AS BCP.LS EDP.LS GALP.LS EDPR.LS SON.LS JMT.LS RENE.LS NOS.LS NVG.LS CTT.LS EGL.LS SEM.LS COR.LS ALTR.LS IBS.LS TDSA.LS ALPHA.AT
BELA.AT EUROB.AT ELLAKTOR.AT VIO.AT AEGN.AT EYDAP.AT OTOEL.AT TPEIR.AT FOYRK.AT GEKTERNA.AT ELHA.AT EXAE.AT ELPE.AT HTO.AT INTRK.AT AKTR.AT BYLOT.AT
AVAX.AT KRI.AT LAMDA.AT MOH.AT ETE.AT PPA.AT PPC.AT QUEST.AT SAR.AT OLTH.AT EYAPS.AT PLAT.AT CREDIA.AT EKTER.AT ALMY.AT YKNOT.AT PROF.AT LAVI.AT
CENER.AT ADMIE.AT PERF.AT TITC.AT INTEK.AT REALCONS.AT DIMAND.AT OPTIMA.AT AIA.AT BOCHGR.AT AEM.AT FAIS.AT QLCO.AT DCC.L IAG.MC A2A.MI AMP.MI AVIO.MI
AZM.MI BGN.MI BMED.MI BMPS.MI BAMI.MI BPE.MI BC.MI BZU.MI CPR.MI ENEL.MI ENI.MI RACE.MI FCT.MI FBK.MI G.MI HER.MI ISP.MI INW.MI IG.MI LDO.MI LTMC.MI
MB.MI MONC.MI NEXI.MI PIRC.MI PST.MI PRY.MI SPM.MI SRG.MI TPRO.MI TIT.MI TEN.MI TRN.MI UCG.MI UNI.MI ADDT-B.ST ALFA.ST ASSA-B.ST ATCO-A.ST BOL.ST
EPI-A.ST EQT.ST ERIC-B.ST ESSITY-B.ST EVO.ST HM-B.ST HEXA-B.ST LIFCO-B.ST NIBE-B.ST NDA-FI.HE SAAB-B.ST SAND.ST SEB-A.ST SKA-B.ST SKF-B.ST SCA-B.ST
SHB-A.ST SWED-A.ST TEL2-B.ST TELIA.ST VOLV-B.ST A5G.IR BIRG.IR C5H.IR EG7.IR GL9.IR GVR.IR KMR.L KRZ.IR KRX.IR OIZ.IR PTSB.IR RYA.IR UPR.IR SAN.MC
IBE.MC BBVA.MC ITX.MC CABK.MC FER.MC AMS.MC AENA.MC ACS.MC TEF.MC CLNX.MC REP.MC SAB.MC ELE.MC BKT.MC ANA.MC RED.MC MAP.MC IDR.MC UNI.MC NTGY.MC
GRF.MC FDR.MC ENG.MC LOG.MC SCYR.MC ACX.MC PUIG.MC ROVI.MC SLR.MC TRE.MC MAERSK-B.CO ALSYDB.CO AMBU-B.CO CARL-B.CO COLO-B.CO DANSKE.CO DEMANT.CO
DSV.CO FLS.CO GMAB.CO GN.CO ISS.CO JYSK.CO NKT.CO NOVO-B.CO NSIS-B.CO PNDORA.CO ROCK-B.CO RBREW.CO TRYG.CO VWS.CO ZEAL.CO ORSTED.CO BITTI.HE ELISA.HE
FORTUM.HE HIAB.HE HUH1V.HE KEMIRA.HE KESKOB.HE LUMO.HE KNEBV.HE KCR.HE MANTA.HE METSO.HE NESTE.HE NOKIA.HE TYRES.HE ORNBV.HE OUT1V.HE QTCOM.HE
SAMPO.HE STERV.HE TIETO.HE UPM.HE VALMT.HE WRT1V.HE ADS.DE ALV.DE BAS.DE BAYN.DE BEI.DE BMW.DE BNR.DE CBK.DE CON.DE DTG.DE DBK.DE DB1.DE DHL.DE DTE.DE
EOAN.DE FRE.DE FME.DE G1A.DE HNR1.DE HEI.DE HOT.DE IFX.DE MBG.DE MRK.DE MTX.DE MUV2.DE QIA.DE RHM.DE RWE.DE SAP.DE G24.DE SIE.DE ENR.DE SHL.DE SY1.DE
VNA.DE ZAL.DE
""".split())
# Siège dans la zone, mais un point reste à confirmer par le courtier : certificats au lieu d'actions (SESG.PA, ABN.AS), actions de préférence
# (VOW3.DE, HEN3.DE), régime fiscal particulier (FRO.OL, HAUTO.OL, INDU-C.ST, INVE-B.ST, GRP.L), sociétés irlandaises ou
# néerlandaises cotées seulement aux États-Unis (souvent refusées par les courtiers ; LIN et PNR paient leur impôt au Royaume-Uni).
PEA_A_VERIFIER = set("SESG.PA ACN ALLE AON CRH ETN JCI LIN LYB MDT NXPI PNR STX SW STE TEL TT WTW FRO.OL HAUTO.OL ABN.AS INDU-C.ST INVE-B.ST GRP.L HEN3.DE VOW3.DE".split())
# Actions éligibles marquées « Bourse Direct » : cotées sur les Bourses de sa grille de tarifs 2026 (Paris, Amsterdam, Bruxelles, Francfort,
# Madrid, Lisbonne). C'est probable, pas garanti action par action. Les autres actions éligibles gardent « PEA ».
BOURSE_DIRECT = {c for c in PEA if c.endswith((".PA", ".AS", ".BR", ".DE", ".MC", ".LS"))}

# Bourses : fin du code Yahoo -> (devise de cotation, fuseau horaire, heure de clôture officielle). "US" : codes sans suffixe.
MARCHES = {
    "PA": ("€", "Europe/Paris", (17, 35)), "US": ("$", "America/New_York", (16, 0)),
    "AS": ("€", "Europe/Amsterdam", (17, 35)), "BR": ("€", "Europe/Brussels", (17, 35)), "LS": ("€", "Europe/Lisbon", (16, 35)),
    "IR": ("€", "Europe/Dublin", (16, 35)), "MI": ("€", "Europe/Rome", (17, 35)), "MC": ("€", "Europe/Madrid", (17, 35)),
    "DE": ("€", "Europe/Berlin", (17, 35)), "VI": ("€", "Europe/Vienna", (17, 35)), "HE": ("€", "Europe/Helsinki", (18, 30)),
    "AT": ("€", "Europe/Athens", (17, 20)), "L": ("p", "Europe/London", (16, 35)), "SW": ("CHF", "Europe/Zurich", (17, 30)),
    "ST": ("SEK", "Europe/Stockholm", (17, 30)), "CO": ("DKK", "Europe/Copenhagen", (17, 0)), "OL": ("NOK", "Europe/Oslo", (16, 25)),
}
DEVISES_A_PART = {"CPG.L": "$", "IHG.L": "$", "GRP.L": "€"}      # cotées à Londres, mais pas en pence
# Taux de change : devise -> (code Yahoo, multiplicateur) pour obtenir le nombre d'unités dans 1 euro. « p » = pence (100 p = 1 livre).
CHANGES = {"$": ("EURUSD=X", 1), "p": ("EURGBP=X", 100), "CHF": ("EURCHF=X", 1), "SEK": ("EURSEK=X", 1), "DKK": ("EURDKK=X", 1), "NOK": ("EURNOK=X", 1)}
# Noms affichés dans le tableau de bord (si un code manque, le code lui-même est affiché)
NOMS = {
    "AC.PA": "Accor",
    "AI.PA": "Air Liquide",
    "AIR.PA": "Airbus",
    "ALO.PA": "Alstom",
    "MT.PA": "ArcelorMittal",
    "CS.PA": "AXA",
    "BNP.PA": "BNP Paribas",
    "EN.PA": "Bouygues",
    "CAP.PA": "Capgemini",
    "CA.PA": "Carrefour",
    "ACA.PA": "Crédit Agricole",
    "BN.PA": "Danone",
    "DSY.PA": "Dassault Systèmes",
    "EDEN.PA": "Edenred",
    "ENGI.PA": "Engie",
    "EL.PA": "EssilorLuxottica",
    "ERF.PA": "Eurofins Scientific",
    "RMS.PA": "Hermès",
    "KER.PA": "Kering",
    "LR.PA": "Legrand",
    "OR.PA": "L'Oréal",
    "MC.PA": "LVMH",
    "ML.PA": "Michelin",
    "ORA.PA": "Orange",
    "RI.PA": "Pernod Ricard",
    "PUB.PA": "Publicis",
    "RNO.PA": "Renault",
    "SAF.PA": "Safran",
    "SGO.PA": "Saint-Gobain",
    "SAN.PA": "Sanofi",
    "SU.PA": "Schneider Electric",
    "GLE.PA": "Société Générale",
    "STLAP.PA": "Stellantis",
    "STMPA.PA": "STMicroelectronics",
    "HO.PA": "Thales",
    "TTE.PA": "TotalEnergies",
    "URW.PA": "Unibail-Rodamco-Westfield",
    "VIE.PA": "Veolia",
    "DG.PA": "Vinci",
    "BVI.PA": "Bureau Veritas",
    "ENX.PA": "Euronext",
    "FGR.PA": "Eiffage",
    "ADP.PA": "Aéroports de Paris",
    "AF.PA": "Air France-KLM",
    "AKE.PA": "Arkema",
    "AMUN.PA": "Amundi",
    "AYV.PA": "Ayvens",
    "BIM.PA": "bioMérieux",
    "BOL.PA": "Bolloré",
    "COFA.PA": "Coface",
    "COV.PA": "Covivio",
    "AM.PA": "Dassault Aviation",
    "DEC.PA": "JCDecaux",
    "DIM.PA": "Sartorius Stedim Biotech",
    "ELIS.PA": "Elis",
    "ERA.PA": "Eramet",
    "ETL.PA": "Eutelsat",
    "EXA.PA": "Exail Technologies",
    "FDJU.PA": "FDJ United",
    "FRVIA.PA": "Forvia",
    "GFC.PA": "Gecina",
    "GTT.PA": "GTT",
    "ICAD.PA": "Icade",
    "IDL.PA": "ID Logistics",
    "IPN.PA": "Ipsen",
    "IPS.PA": "Ipsos",
    "LI.PA": "Klépierre",
    "MF.PA": "Wendel",
    "MMT.PA": "Métropole Télévision (M6)",
    "NEX.PA": "Nexans",
    "NK.PA": "Imerys",
    "NXI.PA": "Nexity",
    "OVH.PA": "OVHcloud",
    "QDT.PA": "Quadient",
    "RCO.PA": "Rémy Cointreau",
    "RUI.PA": "Rubis",
    "RXL.PA": "Rexel",
    "SCR.PA": "SCOR",
    "SESG.PA": "SES",
    "SK.PA": "SEB",
    "SOI.PA": "Soitec",
    "SOP.PA": "Sopra Steria",
    "SPIE.PA": "SPIE",
    "SW.PA": "Sodexo",
    "TEP.PA": "Teleperformance",
    "TFI.PA": "TF1",
    "TKO.PA": "Tikehau Capital",
    "TRI.PA": "Trigano",
    "UBI.PA": "Ubisoft",
    "VK.PA": "Vallourec",
    "VRLA.PA": "Verallia",
    "WLN.PA": "Worldline",
    "ATO.PA": "Atos",
    "CLARI.PA": "Clariane",
    "MERY.PA": "Mercialys",
    "BEN.PA": "Beneteau",
    "VIRP.PA": "Virbac",
    "ALTA.PA": "Altarea",
    "MMM": "3M",
    "AOS": "A. O. Smith",
    "ABT": "Abbott Laboratories",
    "ABBV": "AbbVie",
    "ACN": "Accenture",
    "ADBE": "Adobe Inc.",
    "AMD": "Advanced Micro Devices",
    "AFL": "Aflac",
    "A": "Agilent Technologies",
    "APD": "Air Products",
    "ABNB": "Airbnb",
    "AKAM": "Akamai Technologies",
    "ALB": "Albemarle Corporation",
    "ARE": "Alexandria Real Estate Equities",
    "ALGN": "Align Technology",
    "ALLE": "Allegion",
    "LNT": "Alliant Energy",
    "ALL": "Allstate",
    "GOOGL": "Alphabet Inc. (Class A)",
    "GOOG": "Alphabet Inc. (Class C)",
    "MO": "Altria",
    "AMZN": "Amazon",
    "AMCR": "Amcor",
    "AEE": "Ameren",
    "AEP": "American Electric Power",
    "AXP": "American Express",
    "AIG": "American International Group",
    "AMT": "American Tower",
    "AWK": "American Water Works",
    "AMP": "Ameriprise Financial",
    "AME": "Ametek",
    "AMGN": "Amgen",
    "APH": "Amphenol",
    "ADI": "Analog Devices",
    "AON": "Aon plc",
    "APA": "APA Corporation",
    "APO": "Apollo Global Management",
    "AAPL": "Apple Inc.",
    "AMAT": "Applied Materials",
    "APP": "AppLovin",
    "APTV": "Aptiv",
    "ACGL": "Arch Capital Group",
    "ADM": "Archer Daniels Midland",
    "ARES": "Ares Management",
    "ANET": "Arista Networks",
    "AJG": "Arthur J. Gallagher & Co.",
    "AIZ": "Assurant",
    "T": "AT&T",
    "ATO": "Atmos Energy",
    "ADSK": "Autodesk",
    "ADP": "Automatic Data Processing",
    "AZO": "AutoZone",
    "AVY": "Avery Dennison",
    "AXON": "Axon Enterprise",
    "BKR": "Baker Hughes",
    "BALL": "Ball Corporation",
    "BAC": "Bank of America",
    "BAX": "Baxter International",
    "BDX": "Becton Dickinson",
    "BRK-B": "Berkshire Hathaway",
    "BBY": "Best Buy",
    "BIIB": "Biogen",
    "BLK": "BlackRock",
    "BX": "Blackstone Inc.",
    "XYZ": "Block, Inc.",
    "BE": "Bloom Energy",
    "BNY": "BNY Mellon",
    "BA": "Boeing",
    "BKNG": "Booking Holdings",
    "BSX": "Boston Scientific",
    "BMY": "Bristol Myers Squibb",
    "AVGO": "Broadcom",
    "BR": "Broadridge Financial Solutions",
    "BRO": "Brown & Brown",
    "BF-B": "Brown–Forman",
    "BG": "Bunge Global",
    "BXP": "BXP, Inc.",
    "CHRW": "C.H. Robinson",
    "CDNS": "Cadence Design Systems",
    "CPT": "Camden Property Trust",
    "COF": "Capital One",
    "CAH": "Cardinal Health",
    "CCL": "Carnival Corporation",
    "CARR": "Carrier Global",
    "CVNA": "Carvana",
    "CASY": "Casey's",
    "CAT": "Caterpillar Inc.",
    "CBOE": "Cboe Global Markets",
    "CBRE": "CBRE Group",
    "CDW": "CDW Corporation",
    "COR": "Cencora",
    "CNC": "Centene Corporation",
    "CNP": "CenterPoint Energy",
    "CF": "CF Industries",
    "CRL": "Charles River Laboratories",
    "SCHW": "Charles Schwab Corporation",
    "CHTR": "Charter Communications",
    "CVX": "Chevron Corporation",
    "CMG": "Chipotle Mexican Grill",
    "CB": "Chubb Limited",
    "CHD": "Church & Dwight",
    "CIEN": "Ciena",
    "CI": "Cigna",
    "CINF": "Cincinnati Financial",
    "CTAS": "Cintas",
    "CSCO": "Cisco",
    "C": "Citigroup",
    "CFG": "Citizens Financial Group",
    "CLX": "Clorox",
    "CME": "CME Group",
    "CMS": "CMS Energy",
    "KO": "Coca-Cola Company (The)",
    "CTSH": "Cognizant",
    "COHR": "Coherent Corp.",
    "COIN": "Coinbase",
    "CL": "Colgate-Palmolive",
    "CMCSA": "Comcast",
    "FIX": "Comfort Systems USA",
    "COP": "ConocoPhillips",
    "ED": "Consolidated Edison",
    "STZ": "Constellation Brands",
    "CEG": "Constellation Energy",
    "COO": "Cooper Companies (The)",
    "CPRT": "Copart",
    "GLW": "Corning Inc.",
    "CPAY": "Corpay",
    "CSGP": "CoStar Group",
    "COST": "Costco",
    "CRH": "CRH plc",
    "CRWD": "CrowdStrike",
    "CCI": "Crown Castle",
    "CSX": "CSX Corporation",
    "CMI": "Cummins",
    "CVS": "CVS Health",
    "DHR": "Danaher Corporation",
    "DRI": "Darden Restaurants",
    "DDOG": "Datadog",
    "DVA": "DaVita",
    "DECK": "Deckers Brands",
    "DE": "Deere & Company",
    "DELL": "Dell Technologies",
    "DAL": "Delta Air Lines",
    "DVN": "Devon Energy",
    "DXCM": "Dexcom",
    "FANG": "Diamondback Energy",
    "DLR": "Digital Realty",
    "DG": "Dollar General",
    "DLTR": "Dollar Tree",
    "D": "Dominion Energy",
    "DPZ": "Domino's",
    "DASH": "DoorDash",
    "DOV": "Dover Corporation",
    "DOW": "Dow Inc.",
    "DHI": "D. R. Horton",
    "DTE": "DTE Energy",
    "DUK": "Duke Energy",
    "DD": "DuPont",
    "ETN": "Eaton Corporation",
    "EBAY": "eBay Inc.",
    "ECHO": "EchoStar",
    "ECL": "Ecolab",
    "EIX": "Edison International",
    "EW": "Edwards Lifesciences",
    "ELV": "Elevance Health",
    "EME": "Emcor",
    "EMR": "Emerson Electric",
    "ETR": "Entergy",
    "EOG": "EOG Resources",
    "EQT": "EQT Corporation",
    "EFX": "Equifax",
    "EQIX": "Equinix",
    "ERIE": "Erie Indemnity",
    "ESS": "Essex Property Trust",
    "EL": "Estée Lauder Companies (The)",
    "EG": "Everest Group",
    "EVRG": "Evergy",
    "P": "Everpure",
    "ES": "Eversource Energy",
    "EXC": "Exelon",
    "EXE": "Expand Energy",
    "EXPE": "Expedia Group",
    "EXPD": "Expeditors International",
    "EXR": "Extra Space Storage",
    "XOM": "ExxonMobil",
    "FFIV": "F5, Inc.",
    "FDS": "FactSet",
    "FICO": "Fair Isaac",
    "FAST": "Fastenal",
    "FRT": "Federal Realty Investment Trust",
    "FDX": "FedEx",
    "FDXF": "FedEx Freight",
    "FERG": "Ferguson Enterprises",
    "FIS": "Fidelity National Information Services",
    "FITB": "Fifth Third Bancorp",
    "FSLR": "First Solar",
    "FE": "FirstEnergy",
    "FISV": "Fiserv",
    "FLEX": "Flex Ltd.",
    "F": "Ford Motor Company",
    "FTNT": "Fortinet",
    "FTV": "Fortive",
    "FOXA": "Fox Corporation (Class A)",
    "FOX": "Fox Corporation (Class B)",
    "BEN": "Franklin Resources",
    "FCX": "Freeport-McMoRan",
    "GRMN": "Garmin",
    "IT": "Gartner",
    "GE": "GE Aerospace",
    "GEHC": "GE HealthCare",
    "GEV": "GE Vernova",
    "GEN": "Gen Digital",
    "GNRC": "Generac",
    "GD": "General Dynamics",
    "GIS": "General Mills",
    "GM": "General Motors",
    "GPC": "Genuine Parts Company",
    "GILD": "Gilead Sciences",
    "GPN": "Global Payments",
    "GL": "Globe Life",
    "GDDY": "GoDaddy",
    "GS": "Goldman Sachs",
    "HAL": "Halliburton",
    "HIG": "Hartford (The)",
    "HAS": "Hasbro",
    "HCA": "HCA Healthcare",
    "DOC": "Healthpeak Properties",
    "HSIC": "Henry Schein",
    "HSY": "Hershey Company (The)",
    "HPE": "Hewlett Packard Enterprise",
    "HLT": "Hilton Worldwide",
    "HD": "Home Depot (The)",
    "HONA": "Honeywell Aerospace",
    "HON": "Honeywell Technologies",
    "HRL": "Hormel Foods",
    "HST": "Host Hotels & Resorts",
    "HWM": "Howmet Aerospace",
    "HPQ": "HP Inc.",
    "HUBB": "Hubbell Incorporated",
    "HUM": "Humana",
    "HBAN": "Huntington Bancshares",
    "HII": "Huntington Ingalls Industries",
    "IBM": "IBM",
    "IEX": "IDEX Corporation",
    "IDXX": "Idexx Laboratories",
    "ITW": "Illinois Tool Works",
    "ILMN": "Illumina, Inc.",
    "INCY": "Incyte",
    "IR": "Ingersoll Rand",
    "PODD": "Insulet Corporation",
    "INTC": "Intel",
    "IBKR": "Interactive Brokers",
    "ICE": "Intercontinental Exchange",
    "IFF": "International Flavors & Fragrances",
    "IP": "International Paper",
    "INTU": "Intuit",
    "ISRG": "Intuitive Surgical",
    "IVZ": "Invesco",
    "INVH": "Invitation Homes",
    "IQV": "IQVIA",
    "IRM": "Iron Mountain",
    "JBHT": "J.B. Hunt",
    "JBL": "Jabil",
    "JKHY": "Jack Henry & Associates",
    "J": "Jacobs Solutions",
    "JNJ": "Johnson & Johnson",
    "JCI": "Johnson Controls",
    "JPM": "JPMorgan Chase",
    "KDP": "Keurig Dr Pepper",
    "KEY": "KeyCorp",
    "KEYS": "Keysight Technologies",
    "KMB": "Kimberly-Clark",
    "KIM": "Kimco Realty",
    "KMI": "Kinder Morgan",
    "KKR": "KKR & Co.",
    "KLAC": "KLA Corporation",
    "KHC": "Kraft Heinz",
    "KR": "Kroger",
    "LHX": "L3Harris",
    "LH": "Labcorp",
    "LRCX": "Lam Research",
    "LVS": "Las Vegas Sands",
    "LDOS": "Leidos",
    "LEN": "Lennar",
    "LII": "Lennox International",
    "LLY": "Lilly (Eli)",
    "LIN": "Linde plc",
    "LYV": "Live Nation Entertainment",
    "LMT": "Lockheed Martin",
    "L": "Loews Corporation",
    "LOW": "Lowe's",
    "LULU": "Lululemon Athletica",
    "LITE": "Lumentum",
    "LYB": "LyondellBasell",
    "MTB": "M&T Bank",
    "MPC": "Marathon Petroleum",
    "MAR": "Marriott International",
    "MRSH": "Marsh McLennan",
    "MLM": "Martin Marietta Materials",
    "MRVL": "Marvell Technology",
    "MAS": "Masco",
    "MA": "Mastercard",
    "MKC": "McCormick & Company",
    "MCD": "McDonald's",
    "MCK": "McKesson",
    "MDT": "Medtronic",
    "MRK": "Merck & Co.",
    "META": "Meta Platforms",
    "MET": "MetLife",
    "MTD": "Mettler Toledo",
    "MGM": "MGM Resorts",
    "MCHP": "Microchip Technology",
    "MU": "Micron Technology",
    "MSFT": "Microsoft",
    "MAA": "Mid-America Apartment Communities",
    "MRNA": "Moderna",
    "MDLZ": "Mondelez International",
    "MPWR": "Monolithic Power Systems",
    "MNST": "Monster Beverage",
    "MCO": "Moody's Corporation",
    "MS": "Morgan Stanley",
    "MOS": "Mosaic Company (The)",
    "MSI": "Motorola Solutions",
    "MSCI": "MSCI",
    "NDAQ": "Nasdaq, Inc.",
    "NTAP": "NetApp",
    "NFLX": "Netflix",
    "NEM": "Newmont",
    "NWSA": "News Corp (Class A)",
    "NWS": "News Corp (Class B)",
    "NEE": "NextEra Energy",
    "NKE": "Nike, Inc.",
    "NI": "NiSource",
    "NDSN": "Nordson Corporation",
    "NSC": "Norfolk Southern",
    "NTRS": "Northern Trust",
    "NOC": "Northrop Grumman",
    "NCLH": "Norwegian Cruise Line Holdings",
    "NRG": "NRG Energy",
    "NUE": "Nucor",
    "NVDA": "Nvidia",
    "NVR": "NVR, Inc.",
    "NXPI": "NXP Semiconductors",
    "ORLY": "O'Reilly Automotive",
    "OXY": "Occidental Petroleum",
    "OKTA": "Okta, Inc.",
    "ODFL": "Old Dominion",
    "OMC": "Omnicom Group",
    "ON": "ON Semiconductor",
    "OKE": "Oneok",
    "ORCL": "Oracle Corporation",
    "OTIS": "Otis Worldwide",
    "PCAR": "Paccar",
    "PKG": "Packaging Corporation of America",
    "PLTR": "Palantir Technologies",
    "PANW": "Palo Alto Networks",
    "PH": "Parker Hannifin",
    "PAYX": "Paychex",
    "PYPL": "PayPal",
    "PNR": "Pentair",
    "PEP": "PepsiCo",
    "PFE": "Pfizer",
    "PCG": "PG&E Corporation",
    "PM": "Philip Morris International",
    "PSX": "Phillips 66",
    "PNW": "Pinnacle West Capital",
    "PNC": "PNC Financial Services",
    "PPG": "PPG Industries",
    "PPL": "PPL Corporation",
    "PFG": "Principal Financial Group",
    "PG": "Procter & Gamble",
    "PGR": "Progressive Corporation",
    "PLD": "Prologis",
    "PRU": "Prudential Financial",
    "PTC": "PTC Inc.",
    "PEG": "Public Service Enterprise Group",
    "PSA": "Public Storage",
    "PHM": "PulteGroup",
    "Q": "Qnity Electronics",
    "QCOM": "Qualcomm",
    "PWR": "Quanta Services",
    "DGX": "Quest Diagnostics",
    "RL": "Ralph Lauren Corporation",
    "RJF": "Raymond James Financial",
    "RDDT": "Reddit",
    "O": "Realty Income",
    "REG": "Regency Centers",
    "REGN": "Regeneron Pharmaceuticals",
    "RF": "Regions Financial Corporation",
    "RSG": "Republic Services",
    "RMD": "ResMed",
    "RVTY": "Revvity",
    "HOOD": "Robinhood Markets",
    "RKT": "Rocket Companies",
    "ROK": "Rockwell Automation",
    "ROL": "Rollins, Inc.",
    "ROP": "Roper Technologies",
    "ROST": "Ross Stores",
    "RCL": "Royal Caribbean Group",
    "RTX": "RTX Corporation",
    "SPGI": "S&P Global",
    "CRM": "Salesforce",
    "SNDK": "Sandisk",
    "SBAC": "SBA Communications",
    "SLB": "Schlumberger",
    "STX": "Seagate Technology",
    "SRE": "Sempra",
    "NOW": "ServiceNow",
    "SN": "SharkNinja",
    "SHW": "Sherwin-Williams",
    "SPG": "Simon Property Group",
    "SKYD": "Skydance",
    "SWKS": "Skyworks Solutions",
    "SJM": "J.M. Smucker Company (The)",
    "SW": "Smurfit Westrock",
    "SNA": "Snap-on",
    "SOLV": "Solventum",
    "SO": "Southern Company",
    "LUV": "Southwest Airlines",
    "SWK": "Stanley Black & Decker",
    "SBUX": "Starbucks",
    "STT": "State Street Corporation",
    "STLD": "Steel Dynamics",
    "STE": "Steris",
    "SYK": "Stryker Corporation",
    "SMCI": "Supermicro",
    "SYF": "Synchrony Financial",
    "SNPS": "Synopsys",
    "SYY": "Sysco",
    "TMUS": "T-Mobile US",
    "TROW": "T. Rowe Price",
    "TTWO": "Take-Two Interactive",
    "TPR": "Tapestry, Inc.",
    "TRGP": "Targa Resources",
    "TGT": "Target Corporation",
    "TEL": "TE Connectivity",
    "TDY": "Teledyne Technologies",
    "TER": "Teradyne",
    "TSLA": "Tesla, Inc.",
    "TXN": "Texas Instruments",
    "TPL": "Texas Pacific Land Corporation",
    "TXT": "Textron",
    "TMO": "Thermo Fisher Scientific",
    "TJX": "TJX Companies",
    "TKO": "TKO Group Holdings",
    "TSCO": "Tractor Supply",
    "TT": "Trane Technologies",
    "TDG": "TransDigm Group",
    "TRV": "Travelers Companies (The)",
    "TRMB": "Trimble Inc.",
    "TFC": "Truist Financial",
    "TWLO": "Twilio",
    "TYL": "Tyler Technologies",
    "TSN": "Tyson Foods",
    "USB": "U.S. Bancorp",
    "UBER": "Uber",
    "UDR": "UDR, Inc.",
    "ULTA": "Ulta Beauty",
    "UNP": "Union Pacific Corporation",
    "UAL": "United Airlines Holdings",
    "UPS": "United Parcel Service",
    "URI": "United Rentals",
    "UNH": "UnitedHealth Group",
    "UHS": "Universal Health Services",
    "VLO": "Valero Energy",
    "VEEV": "Veeva Systems",
    "VTR": "Ventas",
    "VLTO": "Veralto",
    "VRSN": "Verisign",
    "VRSK": "Verisk Analytics",
    "VZ": "Verizon",
    "VRTX": "Vertex Pharmaceuticals",
    "VRT": "Vertiv",
    "VTRS": "Viatris",
    "VICI": "Vici Properties",
    "V": "Visa Inc.",
    "VST": "Vistra Corp.",
    "VMRK": "Vivmark Residential",
    "VMC": "Vulcan Materials Company",
    "VYLR": "Vylor",
    "WRB": "W. R. Berkley Corporation",
    "GWW": "W. W. Grainger",
    "WAB": "Wabtec",
    "WMT": "Walmart",
    "DIS": "Walt Disney Company (The)",
    "WM": "Waste Management",
    "WAT": "Waters Corporation",
    "WEC": "WEC Energy Group",
    "WFC": "Wells Fargo",
    "WELL": "Welltower",
    "WST": "West Pharmaceutical Services",
    "WDC": "Western Digital",
    "WY": "Weyerhaeuser",
    "WSM": "Williams-Sonoma, Inc.",
    "WMB": "Williams Companies",
    "WTW": "Willis Towers Watson",
    "WDAY": "Workday, Inc.",
    "WYNN": "Wynn Resorts",
    "XEL": "Xcel Energy",
    "XYL": "Xylem Inc.",
    "YUM": "Yum! Brands",
    "ZBRA": "Zebra Technologies",
    "ZBH": "Zimmer Biomet",
    "ZTS": "Zoetis",
    "ASML": "ASML Holding",
    "AZN": "AstraZeneca",
    "PDD": "PDD Holdings",
    "MELI": "MercadoLibre",
    "TTD": "The Trade Desk",
    "EA": "Electronic Arts",
    "CCEP": "Coca-Cola Europacific Partners",
    "TEAM": "Atlassian",
    "GFS": "GlobalFoundries",
    "ZS": "Zscaler",
    "MDB": "MongoDB",
    "ARM": "Arm Holdings",
    "MSTR": "Strategy (MicroStrategy)",
    "SHOP": "Shopify",
    # autres indices européens
    "AKRBP.OL": "Aker BP",
    "AKER.OL": "Aker",
    "BNOR.OL": "BlueNord",
    "BWLPG.OL": "BW LPG",
    "DNB.OL": "DNB Bank",
    "EQNR.OL": "Equinor",
    "FRO.OL": "Frontline",
    "GJF.OL": "Gjensidige Forsikring",
    "HAUTO.OL": "Höegh Autoliners",
    "KOG.OL": "Kongsberg Gruppen",
    "KMAR.OL": "Kongsberg Maritime",
    "MOWI.OL": "Mowi",
    "NAS.OL": "Norwegian Air Shuttle",
    "NOD.OL": "Nordic Semiconductor",
    "NHY.OL": "Norsk Hydro",
    "ORK.OL": "Orkla",
    "SALM.OL": "SalMar",
    "STB.OL": "Storebrand",
    "SUBC.OL": "Subsea 7",
    "TEL.OL": "Telenor",
    "TGS.OL": "TGS",
    "TOM.OL": "Tomra Systems",
    "VAR.OL": "Vår Energi",
    "VEND.OL": "Vend Marketplaces",
    "YAR.OL": "Yara International",
    "ARGX.BR": "Argenx",
    "UCB.BR": "UCB",
    "KBC.BR": "KBC",
    "ABI.BR": "AB InBev",
    "AGS.BR": "Ageas",
    "AED.BR": "Aedifica",
    "ELI.BR": "Elia Group",
    "ACKB.BR": "Ackermans & Van Haaren",
    "SYENS.BR": "Syensqo",
    "GBLB.BR": "Groupe Bruxelles Lambert",
    "LOTB.BR": "Lotus Bakeries",
    "UMI.BR": "Umicore",
    "DIE.BR": "D'Ieteren",
    "WDP.BR": "WDP (Warehouses De Pauw)",
    "SOF.BR": "Sofina",
    "AZE.BR": "Azelis",
    "APAM.AS": "Aperam",
    "SOLB.BR": "Solvay",
    "MELE.BR": "Melexis",
    "MONT.BR": "Montea",
    "EBS.VI": "Erste Group Bank",
    "VER.VI": "Verbund",
    "OMV.VI": "OMV",
    "BG.VI": "BAWAG Group",
    "ANDR.VI": "Andritz",
    "WIE.VI": "Wienerberger",
    "VOE.VI": "Voestalpine",
    "RBI.VI": "Raiffeisen Bank International",
    "POS.VI": "Porr",
    "CAI.VI": "CA Immo",
    "EVN.VI": "EVN",
    "ATS.VI": "AT&S",
    "POST.VI": "Österreichische Post",
    "VIG.VI": "Vienna Insurance Group",
    "LNZ.VI": "Lenzing",
    "UQA.VI": "UNIQA Insurance",
    "MMK.VI": "Mayr-Melnhof Karton",
    "CPI.VI": "CPI Europe (ex-Immofinanz)",
    "STR.VI": "Strabag",
    "DOC.VI": "DO & CO",
    "ABN.AS": "ABN AMRO",
    "ADYEN.AS": "Adyen",
    "AGN.AS": "Aegon",
    "AD.AS": "Ahold Delhaize",
    "AKZA.AS": "AkzoNobel",
    "MT.AS": "ArcelorMittal (Amsterdam)",
    "ASM.AS": "ASM International",
    "ASRNL.AS": "ASR Nederland",
    "BESI.AS": "BE Semiconductor Industries",
    "CVC.AS": "CVC Capital Partners",
    "DSFIR.AS": "DSM-Firmenich",
    "EXO.AS": "Exor",
    "HEIA.AS": "Heineken",
    "IMCD.AS": "IMCD",
    "INGA.AS": "ING",
    "KPN.AS": "KPN",
    "NN.AS": "NN Group",
    "PHIA.AS": "Philips",
    "PRX.AS": "Prosus",
    "RAND.AS": "Randstad",
    "REN.AS": "RELX",
    "SHELL.AS": "Shell",
    "UMG.AS": "Universal Music Group",
    "UNA.AS": "Unilever",
    "WKL.AS": "Wolters Kluwer",
    "SBMO.AS": "SBM Offshore",
    "AALB.AS": "Aalberts",
    "BCP.LS": "Banco Comercial Português",
    "EDP.LS": "EDP",
    "GALP.LS": "Galp Energia",
    "EDPR.LS": "EDP Renewables",
    "SON.LS": "Sonae",
    "JMT.LS": "Jerónimo Martins",
    "RENE.LS": "REN",
    "NOS.LS": "NOS",
    "NVG.LS": "Navigator",
    "CTT.LS": "CTT (poste portugaise)",
    "EGL.LS": "Mota-Engil",
    "SEM.LS": "Semapa",
    "COR.LS": "Corticeira Amorim",
    "ALTR.LS": "Altri",
    "IBS.LS": "Ibersol",
    "TDSA.LS": "Teixeira Duarte",
    "ALPHA.AT": "Alpha Bank",
    "BELA.AT": "Jumbo",
    "EUROB.AT": "Eurobank",
    "ELLAKTOR.AT": "Ellaktor",
    "MTLN.AT": "Metlen Energy & Metals",
    "ALWN.AT": "Allwyn",
    "VIO.AT": "Viohalco",
    "AEGN.AT": "Aegean Airlines",
    "EYDAP.AT": "EYDAP (eaux d'Athènes)",
    "OTOEL.AT": "Autohellas",
    "TPEIR.AT": "Piraeus Bank",
    "CCH.L": "Coca-Cola HBC",
    "FOYRK.AT": "Fourlis",
    "GEKTERNA.AT": "GEK Terna",
    "ELHA.AT": "ElvalHalcor",
    "EXAE.AT": "Euronext Athens",
    "ELPE.AT": "Helleniq Energy",
    "HTO.AT": "OTE (télécoms grecs)",
    "INTRK.AT": "Intracom",
    "AKTR.AT": "Aktor",
    "BYLOT.AT": "Bally's Intralot",
    "AVAX.AT": "Avax",
    "KRI.AT": "Kri-Kri",
    "LAMDA.AT": "Lamda Development",
    "MOH.AT": "Motor Oil Hellas",
    "ETE.AT": "National Bank of Greece",
    "PPA.AT": "Port du Pirée",
    "PPC.AT": "PPC (électricité grecque)",
    "QUEST.AT": "Quest Holdings",
    "SAR.AT": "Sarantis",
    "OLTH.AT": "Port de Thessalonique",
    "EYAPS.AT": "EYATH (eaux de Thessalonique)",
    "PLAT.AT": "Thrace Plastics",
    "TRASTOR.AT": "Trastor",
    "CREDIA.AT": "CrediaBank",
    "EKTER.AT": "Ekter",
    "ALMY.AT": "Alumil",
    "YKNOT.AT": "Y/Knot Invest",
    "PROF.AT": "Profile Systems & Software",
    "PRODEA.AT": "Prodea",
    "LAVI.AT": "Lavipharm",
    "PREMIA.AT": "Premia Properties",
    "CENER.AT": "Cenergy Holdings",
    "ADMIE.AT": "ADMIE Holding",
    "PERF.AT": "Performance Technologies",
    "TITC.AT": "Titan Cement",
    "INTEK.AT": "Ideal Holdings",
    "REALCONS.AT": "Real Consulting",
    "DIMAND.AT": "Dimand",
    "OPTIMA.AT": "Optima Bank",
    "TRESTATES.AT": "Trade Estates",
    "AIA.AT": "Aéroport d'Athènes",
    "BOCHGR.AT": "Bank of Cyprus",
    "AEM.AT": "Alter Ego Media",
    "NOVAL.AT": "Noval Property",
    "FAIS.AT": "Fais Holding",
    "QLCO.AT": "Qualco Group",
    "SB.AT": "Safe Bulkers",
    "SBLK.AT": "Star Bulk Carriers",
    "III.L": "3i Group",
    "ABDN.L": "Aberdeen Group",
    "ADM.L": "Admiral Group",
    "AAF.L": "Airtel Africa",
    "AMC.L": "Airtel Mobile Commerce",
    "ALW.L": "Alliance Witan Trust",
    "AAL.L": "Anglo American",
    "ANTO.L": "Antofagasta",
    "ABF.L": "Associated British Foods",
    "AUTO.L": "Autotrader Group",
    "AV.L": "Aviva",
    "BAB.L": "Babcock International",
    "BA.L": "BAE Systems",
    "BBY.L": "Balfour Beatty",
    "BARC.L": "Barclays",
    "BTRW.L": "Barratt Redrow",
    "BP.L": "BP",
    "BATS.L": "British American Tobacco",
    "BLND.L": "British Land",
    "BT-A.L": "BT Group",
    "BNZL.L": "Bunzl",
    "BRBY.L": "Burberry",
    "CNA.L": "Centrica",
    "CPG.L": "Compass Group",
    "CCC.L": "Computacenter",
    "CTEC.L": "Convatec",
    "CRDA.L": "Croda International",
    "DCC.L": "DCC Energy",
    "DGE.L": "Diageo",
    "DPLM.L": "Diploma",
    "EZJ.L": "easyJet",
    "EDV.L": "Endeavour Mining",
    "EXPN.L": "Experian",
    "FCIT.L": "F&C Investment Trust",
    "FRES.L": "Fresnillo",
    "GAW.L": "Games Workshop",
    "GLEN.L": "Glencore",
    "GSK.L": "GSK",
    "HLN.L": "Haleon",
    "HLMA.L": "Halma",
    "HSX.L": "Hiscox",
    "HWDN.L": "Howden Joinery",
    "HSBA.L": "HSBC",
    "ICG.L": "ICG",
    "IHG.L": "IHG (InterContinental Hotels)",
    "IMI.L": "IMI",
    "IMB.L": "Imperial Brands",
    "INF.L": "Informa",
    "IAG.MC": "IAG (British Airways, Iberia)",
    "ITRK.L": "Intertek",
    "INVP.L": "Investec",
    "ITH.L": "Ithaca Energy",
    "JD.L": "JD Sports Fashion",
    "BGEO.L": "Lion Finance Group",
    "KGF.L": "Kingfisher",
    "LAND.L": "Land Securities",
    "LGEN.L": "Legal & General",
    "LLOY.L": "Lloyds Banking Group",
    "LMP.L": "LondonMetric Property",
    "LSEG.L": "London Stock Exchange Group",
    "MNG.L": "M&G",
    "MKS.L": "Marks & Spencer",
    "MRO.L": "Melrose Industries",
    "NG.L": "National Grid",
    "NWG.L": "NatWest Group",
    "NXT.L": "Next",
    "PSON.L": "Pearson",
    "PSH.L": "Pershing Square Holdings",
    "PCT.L": "Polar Capital Technology Trust",
    "PRU.L": "Prudential plc (Royaume-Uni)",
    "RKT.L": "Reckitt",
    "RTO.L": "Rentokil Initial",
    "RIO.L": "Rio Tinto",
    "RR.L": "Rolls-Royce",
    "SGE.L": "Sage Group",
    "SBRY.L": "Sainsbury's",
    "SMT.L": "Scottish Mortgage Trust",
    "SGRO.L": "SEGRO",
    "SVT.L": "Severn Trent",
    "SMIN.L": "Smiths Group",
    "SN.L": "Smith & Nephew",
    "SPX.L": "Spirax Group",
    "SSE.L": "SSE",
    "STAN.L": "Standard Chartered",
    "SDLF.L": "Standard Life",
    "STJ.L": "St. James's Place",
    "TSCO.L": "Tesco",
    "BBOX.L": "Tritax Big Box",
    "UU.L": "United Utilities",
    "VOD.L": "Vodafone",
    "WEIR.L": "Weir Group",
    "WTB.L": "Whitbread",
    "WPP.L": "WPP",
    "A2A.MI": "A2A",
    "AMP.MI": "Amplifon",
    "AVIO.MI": "Avio",
    "AZM.MI": "Azimut",
    "BGN.MI": "Banca Generali",
    "BMED.MI": "Banca Mediolanum",
    "BMPS.MI": "Banca Monte dei Paschi di Siena",
    "BAMI.MI": "Banco BPM",
    "BPE.MI": "BPER Banca",
    "BC.MI": "Brunello Cucinelli",
    "BZU.MI": "Buzzi",
    "CPR.MI": "Campari",
    "ENEL.MI": "Enel",
    "ENI.MI": "Eni",
    "RACE.MI": "Ferrari",
    "FCT.MI": "Fincantieri",
    "FBK.MI": "FinecoBank",
    "G.MI": "Generali",
    "HER.MI": "Hera",
    "ISP.MI": "Intesa Sanpaolo",
    "INW.MI": "INWIT",
    "IG.MI": "Italgas",
    "LDO.MI": "Leonardo",
    "LTMC.MI": "Lottomatica",
    "MB.MI": "Mediobanca",
    "MONC.MI": "Moncler",
    "NEXI.MI": "Nexi",
    "PIRC.MI": "Pirelli & C.",
    "PST.MI": "Poste Italiane",
    "PRY.MI": "Prysmian",
    "SPM.MI": "Saipem",
    "SRG.MI": "Snam",
    "TPRO.MI": "Technoprobe",
    "TIT.MI": "Telecom Italia",
    "TEN.MI": "Tenaris",
    "TRN.MI": "Terna",
    "UCG.MI": "UniCredit",
    "UNI.MI": "Unipol",
    "NOVN.SW": "Novartis",
    "ROP.SW": "Roche",
    "NESN.SW": "Nestlé",
    "ABBN.SW": "ABB",
    "UBSG.SW": "UBS",
    "CFR.SW": "Richemont",
    "ZURN.SW": "Zurich Insurance",
    "HOLN.SW": "Holcim",
    "SREN.SW": "Swiss Re",
    "LONN.SW": "Lonza Group",
    "GIVN.SW": "Givaudan",
    "ALC.SW": "Alcon",
    "SIKA.SW": "Sika",
    "AMRZ.SW": "Amrize",
    "SLHN.SW": "Swiss Life",
    "GEBN.SW": "Geberit",
    "PGHN.SW": "Partners Group",
    "LOGN.SW": "Logitech",
    "GALD.SW": "Galderma",
    "SDZ.SW": "Sandoz",
    "ADDT-B.ST": "Addtech",
    "ALFA.ST": "Alfa Laval",
    "ASSA-B.ST": "Assa Abloy",
    "ATCO-A.ST": "Atlas Copco",
    "BOL.ST": "Boliden",
    "EPI-A.ST": "Epiroc",
    "EQT.ST": "EQT",
    "ERIC-B.ST": "Ericsson",
    "ESSITY-B.ST": "Essity",
    "EVO.ST": "Evolution",
    "HM-B.ST": "H&M",
    "HEXA-B.ST": "Hexagon",
    "INDU-C.ST": "Industrivärden",
    "INVE-B.ST": "Investor",
    "LIFCO-B.ST": "Lifco",
    "NIBE-B.ST": "Nibe",
    "NDA-FI.HE": "Nordea",
    "SAAB-B.ST": "Saab",
    "SAND.ST": "Sandvik",
    "SEB-A.ST": "SEB (banque suédoise)",
    "SKA-B.ST": "Skanska",
    "SKF-B.ST": "SKF",
    "SCA-B.ST": "SCA",
    "SHB-A.ST": "Svenska Handelsbanken",
    "SWED-A.ST": "Swedbank",
    "TEL2-B.ST": "Tele2",
    "TELIA.ST": "Telia",
    "VOLV-B.ST": "Volvo",
    "A5G.IR": "AIB Group",
    "BIRG.IR": "Bank of Ireland",
    "C5H.IR": "Cairn Homes",
    "EG7.IR": "FBD Holdings",
    "GL9.IR": "Glanbia",
    "GVR.IR": "Glenveagh Properties",
    "GRP.L": "Greencoat Renewables",
    "HMSO.L": "Hammerson",
    "IRES.IR": "Irish Residential Properties",
    "KMR.L": "Kenmare Resources",
    "KRZ.IR": "Kerry Group",
    "KRX.IR": "Kingspan",
    "OIZ.IR": "Origin Enterprises",
    "PTSB.IR": "Permanent TSB",
    "RYA.IR": "Ryanair",
    "UPR.IR": "Uniphar",
    "HSW.L": "Hostelworld",
    "SAN.MC": "Banco Santander",
    "IBE.MC": "Iberdrola",
    "BBVA.MC": "BBVA",
    "ITX.MC": "Inditex",
    "CABK.MC": "CaixaBank",
    "FER.MC": "Ferrovial",
    "AMS.MC": "Amadeus",
    "AENA.MC": "Aena",
    "ACS.MC": "ACS",
    "TEF.MC": "Telefónica",
    "CLNX.MC": "Cellnex",
    "REP.MC": "Repsol",
    "SAB.MC": "Banco Sabadell",
    "ELE.MC": "Endesa",
    "BKT.MC": "Bankinter",
    "ANA.MC": "Acciona",
    "RED.MC": "Redeia",
    "MAP.MC": "Mapfre",
    "MRL.MC": "Merlin Properties",
    "IDR.MC": "Indra",
    "UNI.MC": "Unicaja",
    "NTGY.MC": "Naturgy",
    "GRF.MC": "Grifols",
    "FDR.MC": "Fluidra",
    "ENG.MC": "Enagás",
    "LOG.MC": "Logista",
    "SCYR.MC": "Sacyr",
    "ACX.MC": "Acerinox",
    "PUIG.MC": "Puig Brands",
    "COL.MC": "Colonial SFL",
    "ROVI.MC": "Rovi",
    "SLR.MC": "Solaria",
    "TRE.MC": "Técnicas Reunidas",
    "MAERSK-B.CO": "Maersk",
    "ALSYDB.CO": "AL Sydbank",
    "AMBU-B.CO": "Ambu",
    "CARL-B.CO": "Carlsberg",
    "COLO-B.CO": "Coloplast",
    "DANSKE.CO": "Danske Bank",
    "DEMANT.CO": "Demant",
    "DSV.CO": "DSV",
    "FLS.CO": "FLSmidth",
    "GMAB.CO": "Genmab",
    "GN.CO": "GN Store Nord",
    "ISS.CO": "ISS",
    "JYSK.CO": "Jyske Bank",
    "NKT.CO": "NKT",
    "NOVO-B.CO": "Novo Nordisk",
    "NSIS-B.CO": "Novonesis",
    "PNDORA.CO": "Pandora",
    "ROCK-B.CO": "Rockwool",
    "RBREW.CO": "Royal Unibrew",
    "TRMD-A.CO": "Torm",
    "TRYG.CO": "Tryg",
    "VWS.CO": "Vestas",
    "ZEAL.CO": "Zealand Pharma",
    "ORSTED.CO": "Ørsted",
    "BITTI.HE": "Bittium",
    "ELISA.HE": "Elisa",
    "FORTUM.HE": "Fortum",
    "HIAB.HE": "Hiab",
    "HUH1V.HE": "Huhtamäki",
    "KEMIRA.HE": "Kemira",
    "KESKOB.HE": "Kesko",
    "LUMO.HE": "Lumo Kodit (ex-Kojamo)",
    "KNEBV.HE": "Kone",
    "KCR.HE": "Konecranes",
    "MANTA.HE": "Mandatum",
    "METSO.HE": "Metso",
    "NESTE.HE": "Neste",
    "NOKIA.HE": "Nokia",
    "TYRES.HE": "Nokian Tyres",
    "ORNBV.HE": "Orion",
    "OUT1V.HE": "Outokumpu",
    "QTCOM.HE": "Qt Group",
    "SAMPO.HE": "Sampo",
    "STERV.HE": "Stora Enso",
    "TIETO.HE": "Tieto",
    "UPM.HE": "UPM-Kymmene",
    "VALMT.HE": "Valmet",
    "WRT1V.HE": "Wärtsilä",
    "ADS.DE": "Adidas",
    "ALV.DE": "Allianz",
    "BAS.DE": "BASF",
    "BAYN.DE": "Bayer",
    "BEI.DE": "Beiersdorf",
    "BMW.DE": "BMW",
    "BNR.DE": "Brenntag",
    "CBK.DE": "Commerzbank",
    "CON.DE": "Continental",
    "DTG.DE": "Daimler Truck",
    "DBK.DE": "Deutsche Bank",
    "DB1.DE": "Deutsche Börse",
    "DHL.DE": "DHL",
    "DTE.DE": "Deutsche Telekom",
    "EOAN.DE": "E.ON",
    "FRE.DE": "Fresenius",
    "FME.DE": "Fresenius Medical Care",
    "G1A.DE": "GEA Group",
    "HNR1.DE": "Hannover Rück",
    "HEI.DE": "Heidelberg Materials",
    "HEN3.DE": "Henkel",
    "HOT.DE": "Hochtief",
    "IFX.DE": "Infineon",
    "MBG.DE": "Mercedes-Benz Group",
    "MRK.DE": "Merck KGaA",
    "MTX.DE": "MTU Aero Engines",
    "MUV2.DE": "Munich Re",
    "QIA.DE": "Qiagen",
    "RHM.DE": "Rheinmetall",
    "RWE.DE": "RWE",
    "SAP.DE": "SAP",
    "G24.DE": "Scout24",
    "SIE.DE": "Siemens",
    "ENR.DE": "Siemens Energy",
    "SHL.DE": "Siemens Healthineers",
    "SY1.DE": "Symrise",
    "VOW3.DE": "Volkswagen",
    "VNA.DE": "Vonovia",
    "ZAL.DE": "Zalando",
}
# --------------------------------------------------------


def heikin_ashi(df):
    """Calcule les bougies Heikin Ashi à partir des cours Open/High/Low/Close."""
    close = (df.Open + df.High + df.Low + df.Close) / 4
    ouv = np.empty(len(df))
    ouv[0] = (df.Open.iloc[0] + df.Close.iloc[0]) / 2
    for i in range(1, len(df)):
        ouv[i] = (ouv[i - 1] + close.iloc[i - 1]) / 2
    ha = pd.DataFrame({"o": ouv, "c": close.values}, index=df.index)
    ha["h"] = np.maximum.reduce([df.High.values, ha.o.values, ha.c.values])
    ha["l"] = np.minimum.reduce([df.Low.values, ha.o.values, ha.c.values])
    return ha


def tendance_6_mois(df, mm50):
    """Filtre des règles officielles 2027 : MM50 plus haute qu'il y a 6 mois et cours au-dessus de la MM50 au moins 70 % du temps."""
    part = (df.Close > mm50).astype(float).rolling(TENDANCE_LONGUE_SEANCES).mean()
    return (part >= TENDANCE_LONGUE_PART) & (mm50 > mm50.shift(TENDANCE_LONGUE_SEANCES))


def analyser(df):
    """Ajoute à chaque séance les conditions de la stratégie :
    1) tendance haussière pendant plusieurs semaines (cours au-dessus de la MM50, MM50 qui monte) ;
    2) puis le cours repasse sous la MM50 (repli) ;
    3) signal = bougie Heikin Ashi doji pendant ce repli ;
    4) alerte = signal + tendance haussière sur 6 mois : conditions d'achat des règles officielles 2027 (alertes, page, simulateur)."""
    n_tend = SEMAINES_TENDANCE * 5
    ha = heikin_ashi(df)
    amplitude = ha.h - ha.l
    doji = (amplitude > 0) & ((ha.c - ha.o).abs() <= SEUIL_DOJI * amplitude)

    mm50 = df.Close.rolling(50).mean()
    au_dessus = df.Close > mm50
    sous = (df.Close < mm50) & mm50.notna()
    # tendance haussière : cours surtout au-dessus de la MM50 et MM50 plus haute qu'il y a n séances
    tendance = (au_dessus.rolling(n_tend).mean() >= PART_AU_DESSUS) & (mm50 > mm50.shift(n_tend))
    # nombre de séances consécutives sous la MM50
    jours = sous.astype(int).groupby((~sous).cumsum()).cumsum().values
    # la tendance doit être vraie la veille de la sortie sous la MM50
    avant = np.arange(len(df)) - jours
    ok = (jours > 0) & (avant >= 0)
    av = np.clip(avant, 0, None)
    tendance_avant = np.where(ok, tendance.values[av], False)
    c0 = df.Close.shift(n_tend).values[av]
    hausse = np.where(ok & (c0 > 0), (df.Close.values[av] / c0 - 1) * 100, np.nan)

    ha["mm50"] = mm50
    ha["doji"] = doji
    ha["jours_sous"] = jours
    ha["ecart"] = (df.Close / mm50 - 1) * 100
    ha["hausse_avant"] = hausse
    ha["repli"] = sous & (jours <= DUREE_MAX_REPLI) & tendance_avant
    ha["signal"] = ha.repli & ha.doji
    ha["alerte"] = ha.signal & tendance_6_mois(df, mm50)
    rouge = ha.c < ha.o
    ha["vente"] = rouge & (ha.doji & rouge).shift(1, fill_value=False)    # doji rouge puis bougie rouge
    return ha


def vente_officielle(a, achat):
    """Vente selon les règles officielles 2027, pour une action achetée le jour `achat` (hors stop) : (motif, séance du signal,
    nombre de séances détenues), ou None. « signal » : doji rouge, le jour de l'achat ou après, puis bougie rouge : vente à
    l'ouverture suivante. « durée » : la prochaine séance est la dernière permise, vente à sa clôture."""
    b = a[a.index >= pd.Timestamp(achat)]
    n, limite = len(b), REGLES_OFFICIELLES["duree_max"] - 1
    v = np.flatnonzero(b.vente.values[1:limite]) + 1          # la première séance ne compte pas : son doji précède l'achat
    if len(v):
        return "signal", b.index[v[0]], n
    if n >= limite:
        return "durée", b.index[limite - 1], n
    return None


def niveaux(cours, plus_bas, mm50):
    """Stop sous le plus bas du doji, objectif = retour sur la MM50, rapport gain/risque.
    Les niveaux se calculent sur la clôture du signal ; l'achat réel se fera à un prix un peu différent."""
    stop = plus_bas * (1 - STOP_MARGE)
    risque, gain = cours - stop, mm50 - cours
    ratio = gain / risque if risque > 0 else float("nan")
    verdict = ("favorable" if ratio >= 2 else "moyen" if ratio >= 1 else "défavorable") if ratio == ratio else "?"
    # prix d'ouverture accepté par les règles officielles : stop à 2 % au moins sous le prix d'achat, et ouverture sous la MM50
    return {"stop": stop, "ouv_min": stop / (1 - REGLES_OFFICIELLES["stop_min"]), "objectif": mm50, "risque_pct": risque / cours * 100,
            "gain_pct": gain / cours * 100, "ratio": ratio, "verdict": verdict}


def marche(code):
    """Bourse d'une action, d'après la fin de son code Yahoo (« PA » pour Paris, « US » pour les actions américaines)."""
    fin = code.rpartition(".")[2] if "." in code else ""
    return fin if fin in MARCHES else "US"


def devise(code):
    """Devise de cotation affichée par Yahoo : € pour Paris, $ pour les actions américaines, p (pence) pour Londres, etc."""
    return DEVISES_A_PART.get(code) or MARCHES[marche(code)][0]


def decimales(cours):
    """Nombre de décimales à afficher : 3 sous 5, sinon le stop serait arrondi trop fort."""
    return 3 if abs(cours) < 5 else 2


def taux_eurusd(demo=False):
    """Dollars pour 1 euro (dernière clôture Yahoo), ou None si indisponible. Sert aux équivalents en euros."""
    if demo:
        return 1.10
    try:
        import yfinance as yf
        h = yf.download("EURUSD=X", period="5d", interval="1d", progress=False, auto_adjust=True)
        v = float(np.ravel(h["Close"].dropna().values)[-1])
        return v if 0.5 < v < 2 else None
    except Exception:
        return None


def taux_changes(demo=False, usd=None):
    """Unités de chaque devise dans 1 euro (dernière clôture Yahoo). Une devise indisponible est absente du résultat."""
    if demo:
        return {"$": 1.10, "p": 85.0, "CHF": 0.95, "SEK": 11.2, "DKK": 7.46, "NOK": 11.5}
    sortie = {"$": usd} if usd else {}
    try:
        import yfinance as yf
        h = yf.download([c for c, _ in CHANGES.values()], period="5d", interval="1d", group_by="ticker", progress=False, auto_adjust=True)
    except Exception:
        return sortie
    for dv, (code, mult) in CHANGES.items():
        try:
            v = float(h[code]["Close"].dropna().iloc[-1])
            if v > 0 and dv not in sortie:
                sortie[dv] = v * mult
        except Exception:
            continue
    return sortie


def donnees_demo(codes):
    rng = np.random.default_rng(1)
    dates = pd.bdate_range(end=dt.date.today() - dt.timedelta(days=1), periods=750)
    donnees = {}
    for code in codes:
        c = 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.018, len(dates))))
        o = np.r_[c[0], c[:-1]] * (1 + rng.normal(0, 0.004, len(dates)))
        h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.007, len(dates))))
        l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.007, len(dates))))
        donnees[code] = pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c}, index=dates)
    return donnees


def classement_hausses(donnees, zones):
    """Plus fortes hausses de la dernière séance terminée (la « veille »), toutes actions confondues."""
    lignes = []
    for code, df in donnees.items():
        if len(df) < 2 or df.Close.iloc[-2] <= 0:
            continue
        lignes.append((code, zones[code], df.Close.iloc[-1], (df.Close.iloc[-1] / df.Close.iloc[-2] - 1) * 100,
                       df.index[-1].date()))
    if not lignes:
        return []
    recent = max(l[4] for l in lignes) - dt.timedelta(days=3)    # écarte les valeurs sans cotation récente
    lignes = [l for l in lignes if l[4] >= recent]
    return sorted(lignes, key=lambda l: -l[3])[:NB_TOP]


def ticker_prt(code):
    """Ticker à coller dans la recherche de ProRealTime (la fin du code Yahoo, .PA par exemple, est retirée)."""
    return code if marche(code) == "US" else code.rpartition(".")[0]


CSS = r""":root{color-scheme:dark;
--page:#080d18;--barre:#0c1322;--surface:#101828;--tuile:#152036;--ink:#f1f5fb;--ink2:#98a6bd;--line:#24314a;--chip:#1c2942;
--accent:#f7a325;--accent-ink:#1a1204;--accent-soft:#2b2415;--lien:#5ccbe6;
--gain:#3ed598;--gain-fill:#22b783;--gain-bg:#0f3a30;--loss:#ff7389;--loss-fill:#ef4463;--loss-bg:#a81c40;--loss-soft:#331628;--doji:#fbb64f;--doji-fill:#f7a325;--doji-bg:#4a2f10;
--courbe:#27b3d1;--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--s5:#e24d8b;--test-b:#e24d8b;--test-c:#a48bff;--test-d:#2f9e44;--test-e:#e3dc55;--other:#5f6b7a;
--er-bg:#1d2c5c;--er-ink:#b3c5ff;--er-solid:#3d55c4;--er-on:#fff;--ed-bg:#12392f;--ed-ink:#7fdcb9;--ed-solid:#0f7a5b;--ed-on:#fff}
:root[data-theme="light"]{color-scheme:light;
--page:#e9edf4;--surface:#fff;--tuile:#f7f9fc;--ink:#111a2c;--ink2:#536079;--line:#d3dae6;--chip:#e8edf5;
--accent-soft:#fdf1dc;--lien:#0a6884;
--gain:#04704a;--gain-fill:#1ba673;--gain-bg:#d9f3e8;--loss:#bb1f42;--loss-fill:#dc3c57;--loss-bg:#bb1f42;--loss-soft:#fce9ed;--doji:#8a5300;--doji-fill:#e8930c;--doji-bg:#fdecd0;
--courbe:#0e8fae;--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--s5:#ee7fac;--test-b:#c2408a;--test-c:#6a4bd6;--test-d:#1f7a3a;--test-e:#7d6b00;--other:#9aa3b0;
--er-bg:#e4eafd;--er-ink:#2f449e;--er-solid:#3d55c4;--ed-bg:#dff3ea;--ed-ink:#0a6a4d;--ed-solid:#0b7a55}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;background:var(--page)}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.45 Archivo,-apple-system,system-ui,"Segoe UI",Roboto,sans-serif;font-variant-numeric:tabular-nums}
a{color:inherit;text-decoration:none}
button,input,select,textarea{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--lien);outline-offset:2px;border-radius:4px}
[hidden]{display:none!important}
/* barre du haut : bleu nuit dans les deux thèmes */
.haut{position:sticky;top:0;z-index:20;background:#0c1322;color:#f1f5fb;border-bottom:1px solid #24314a;padding:env(safe-area-inset-top) 14px 0;display:flex;align-items:center;gap:12px;min-height:calc(52px + env(safe-area-inset-top))}
.brand{display:flex;align-items:center;gap:9px;font-weight:700;font-size:16px;letter-spacing:-.01em;white-space:nowrap}
.brand svg{width:26px;height:26px;flex:none}
.haut nav{display:none}
.direct{margin-left:auto;display:inline-flex;align-items:center;gap:8px;border:1px solid #33425f;border-radius:999px;background:#152036;padding:4px 12px;font-size:12.5px;font-weight:600;white-space:nowrap}
.direct i{width:8px;height:8px;border-radius:50%;background:#98a6bd;flex:none}
.direct.vif i{background:#3ed598}
.main{width:100%;max-width:1240px;margin:0 auto;padding:14px 10px 8px}
.tabbar{position:fixed;left:0;right:0;bottom:0;z-index:20;display:grid;grid-template-columns:repeat(5,1fr);background:#0c1322;border-top:1px solid #24314a;padding:0 4px calc(6px + env(safe-area-inset-bottom))}
.tabbar button{background:none;border:0;border-top:3px solid transparent;display:flex;flex-direction:column;align-items:center;gap:2px;padding:7px 2px 6px;font-size:11px;color:#98a6bd;cursor:pointer}
.tabbar button[aria-current="page"]{color:#f7a325;border-top-color:#f7a325;font-weight:650}
svg.ic{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.bas{max-width:1240px;margin:0 auto;padding:14px 14px calc(92px + env(safe-area-inset-bottom));font-size:13px;color:var(--ink2);display:flex;flex-wrap:wrap;gap:6px 22px;align-items:center}
@media (min-width:980px){
.haut{padding:0 24px;gap:36px;min-height:60px}
.haut nav{display:flex;align-self:stretch;gap:4px}
.haut nav button{background:none;border:0;border-bottom:3px solid transparent;border-top:3px solid transparent;padding:0 14px;color:#b3bfd3;cursor:pointer;font-size:15px}
.haut nav button svg{display:none}
.haut nav button:hover{color:#fff}
.haut nav button[aria-current="page"]{color:#f7a325;border-bottom-color:#f7a325;font-weight:650}
.tabbar{display:none}
.main{padding:24px 24px 8px}
.bas{padding:14px 24px 36px}
}
.lien{background:none;border:0;padding:0;color:var(--lien);cursor:pointer;font:inherit;text-align:left;text-decoration:underline;text-underline-offset:2px}
/* titres */
.tete{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:0 4px 14px}
h1{font-size:26px;line-height:1.15;margin:0;letter-spacing:-.02em;font-weight:700}
.sous{color:var(--ink2);font-size:13.5px;margin-top:4px;max-width:80ch}
h2{font-size:17px;line-height:1.25;margin:0 0 12px;letter-spacing:-.005em;font-weight:700;display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}
h3{font-size:14px;margin:20px 0 8px;font-weight:650;color:var(--ink2);display:flex;align-items:baseline;gap:8px}
.n{font-size:13px;font-weight:600;color:var(--ink2)}
.aide{color:var(--ink2);font-size:13.5px;margin:0 0 12px;max-width:76ch}
.demo{background:var(--doji-bg);color:var(--doji);border:1px solid var(--doji-fill);padding:8px 12px;border-radius:4px;margin-bottom:14px;font-weight:600;font-size:13.5px}
/* panneaux : chaque section est un panneau, son contenu n'a plus de cadre à lui */
section,.regles{margin-top:14px;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:16px 14px;min-width:0}
section.duo{background:none;border:0;padding:0;display:grid;gap:14px;grid-template-columns:minmax(0,1fr)}
section.duo>div{background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:16px 14px;min-width:0}
@media (min-width:980px){section,.regles,section.duo>div{padding:18px}section.duo{grid-template-columns:minmax(0,5fr) minmax(0,6fr)}}
/* bandeau de chiffres */
.kpis{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));background:linear-gradient(100deg,var(--tuile),var(--surface));border:1px solid var(--line);border-left:5px solid var(--accent);border-radius:4px;padding:4px 0}
.kpis+.kpis,section .kpis{border-left-width:1px;border-left-color:var(--line)}
.tuile{padding:12px 14px;min-width:0}
.tuile .l{font-size:13px;color:var(--ink2)}
.tuile .v{font-size:21px;line-height:1.2;font-weight:700;letter-spacing:-.02em;margin:4px 0 3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tuile .d{font-size:13px;line-height:1.35;color:var(--ink2)}
.tuile:first-child .l{color:var(--doji);font-weight:600}
@media (max-width:759px){.tuile:nth-child(even){border-left:1px solid var(--line)}.tuile:nth-child(n+3){border-top:1px solid var(--line)}.tuile:last-child:nth-child(odd){grid-column:1/-1}}
@media (min-width:760px){
.kpis{grid-template-columns:none;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);padding:14px 0}
.tuile{padding:4px 20px}.tuile+.tuile{border-left:1px solid var(--line)}
.tuile .v{font-size:25px}
.main>.kpis:not(.kpis+.kpis){grid-auto-columns:auto;grid-template-columns:minmax(0,1.35fr);grid-auto-columns:minmax(0,1fr)}
.main>.kpis:not(.kpis+.kpis) .tuile:first-child .v{font-size:34px;line-height:1.1}
}
.gain{color:var(--gain)}.perte{color:var(--loss)}
.carte{min-width:0}
.grille{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(min(100%,380px),1fr))}
/* boutons */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;background:var(--chip);border:1px solid var(--line);border-radius:4px;padding:8px 14px;font-size:14px;font-weight:550;cursor:pointer;min-height:40px}
.btn:hover{border-color:var(--ink2)}
.btn.pri{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:650}
.btn.pri:hover{filter:brightness(1.08)}
.btn.sec{color:var(--lien)}
.btn.danger{color:var(--loss)}
.btn.petit{padding:5px 11px;min-height:34px;font-size:13px}
.btn[disabled]{opacity:.6;cursor:progress}
.actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
/* filtres */
.outils{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:12px}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:4px;background:var(--surface);max-width:100%;overflow-x:auto}
.seg button{background:none;border:0;border-right:1px solid var(--line);padding:8px 13px;font-size:14px;color:var(--ink2);cursor:pointer;white-space:nowrap}
.seg button:last-child{border-right:0}
.seg button:focus-visible{outline-offset:-3px}
.seg button[aria-pressed="true"]{background:var(--chip);color:var(--ink);font-weight:650;box-shadow:inset 0 -3px var(--accent)}
.recherche{flex:1;min-width:180px;max-width:360px;padding:8px 12px;border:1px solid var(--line);border-radius:4px;background:var(--surface);min-height:40px;font-size:16px}
section .recherche{background:var(--tuile)}
.reglage{display:inline-flex;align-items:center;gap:8px;font-size:13.5px;color:var(--ink2);flex-wrap:wrap}
.reglage input{width:90px;padding:7px 10px;border:1px solid var(--line);border-radius:4px;background:var(--surface);min-height:38px;font-size:16px}
/* signaux et positions : le contour dit l'état (vert, orange, rouge) */
.pos{--etat:var(--line);background:linear-gradient(160deg,color-mix(in srgb,var(--etat) 13%,var(--tuile)),var(--tuile) 55%);border:1px solid var(--etat);border-radius:4px;padding:14px;display:flex;flex-direction:column;gap:11px;min-width:0}
.pos.t-ok{--etat:var(--gain-fill)}.pos.t-mid{--etat:var(--doji-fill)}.pos.t-ko{--etat:var(--loss-fill)}
.pos header{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}
.pos>.actions{margin-top:auto!important;padding-top:3px}
.id{min-width:0;display:flex;flex-wrap:wrap;align-items:center;gap:2px 8px}
.nom{font-weight:650;font-size:16px;letter-spacing:-.005em}
a.nom:hover{color:var(--lien)}
.tick{font-size:12.5px;font-weight:550;color:var(--ink2)}
.tag{font-size:12px;color:var(--ink2);background:var(--chip);border-radius:999px;padding:1px 9px}
.tag.new{background:var(--er-solid);color:var(--er-on);font-weight:600}
.tag.pea{background:none;color:var(--lien);box-shadow:inset 0 0 0 1px var(--lien);font-weight:600}
.tag.bd{background:var(--lien);color:var(--page)}
.tag.tk-nom{color:var(--ink);font-weight:650}
.infos{display:inline-flex;gap:6px;vertical-align:middle;white-space:nowrap}
.px{text-align:right;white-space:nowrap}
.px b{display:block;font-size:20px;line-height:1.2;letter-spacing:-.015em}
.px small{display:block;color:var(--ink2);font-size:13px}
.px .gain{color:var(--gain)}.px .perte{color:var(--loss)}
.pill{display:inline-block;font-size:13px;font-weight:600;color:var(--ink2)}
.pill.g{color:var(--gain)}.pill.p{color:var(--loss)}
.faits{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 14px;margin:0}
.faits div{min-width:0}
.faits dt{font-size:13px;color:var(--ink2)}
.faits dd{margin:1px 0 0;font-weight:650}
.faits dd small{display:block;font-weight:400;font-size:13px;color:var(--ink2)}
.faits .large{grid-column:1/-1}
.rr{display:inline-flex;align-items:center;gap:5px;font-weight:650;font-size:13.5px}
.rr svg{width:14px;height:14px;fill:none;stroke:currentColor;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}
.rr.ok{color:var(--gain)}.rr.ko{color:var(--loss)}.rr.mid{color:var(--doji)}
.etat{display:inline-flex;align-items:center;gap:6px;font-weight:650;font-size:12.5px;border-radius:999px;padding:3px 11px}
.etat svg{width:14px;height:14px;fill:none;stroke:currentColor;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}
.etat.ko{background:var(--loss-bg);color:#fff}
.etat.ok{background:var(--gain-bg);color:var(--gain)}
/* jauge : une bougie couchée. Mèche = du stop à l'objectif ; corps = de l'achat au cours ; sans achat, un doji posé sur le cours. */
.jauge{position:relative;height:60px}
.jauge .meche{position:absolute;top:29px;height:2px;background:var(--ink2);opacity:.6}
.jauge .corps{position:absolute;top:21px;height:18px;border-radius:1px;min-width:2px}
.jauge .corps.gn{background:var(--gain-fill)}.jauge .corps.rk{background:var(--loss-fill)}
.jauge .tk{position:absolute;top:23px;width:3px;height:14px;transform:translateX(-1.5px)}
.jauge .tk.s{background:var(--loss-fill)}.jauge .tk.o{background:var(--gain-fill)}
.jauge .mk{position:absolute;top:17px;width:3px;height:26px;transform:translateX(-1.5px);background:var(--ink)}
.jauge .mk.dj{width:5px;transform:translateX(-2.5px);background:var(--doji-fill)}
.jauge .lb{position:absolute;top:44px;font-size:12.5px;line-height:16px;color:var(--ink2);white-space:nowrap}
.jauge .lb.l{left:0}.jauge .lb.r{right:0}
.jauge .lb.h{top:0}
.jauge.mini{height:18px;margin-top:6px;max-width:320px}
.jauge.mini .meche{top:8px}.jauge.mini .tk{top:4px;height:10px}.jauge.mini .mk{top:1px;height:16px}.jauge.mini .lb{display:none}
/* listes */
.liste{list-style:none;margin:0;padding:0}
.li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 12px;align-items:center;padding:10px 0;border-top:1px solid var(--line)}
.li:first-child{border-top:0;padding-top:2px}.li:last-child{padding-bottom:0}
.li .meta{font-size:13px;color:var(--ink2)}
.li .dr{text-align:right;white-space:nowrap}
.li .dr b{font-weight:650}
.li .evts{margin-top:4px}
.rang{display:inline-block;min-width:20px;color:var(--ink2);font-size:13px}
.barre-p{height:6px;background:var(--gain-fill);margin-top:6px}
/* graphiques */
.graph{position:relative;touch-action:pan-y}
.graph svg{display:block;width:100%;height:auto;overflow:visible}
.graph .grid{stroke:var(--line);stroke-width:1}
.graph .base{stroke:var(--ink2);stroke-opacity:.6;stroke-width:1}
.graph text{fill:var(--ink2);font-size:12px}
.graph path{stroke-linejoin:round;stroke-linecap:round}
.graph .ligne-g{fill:none;stroke:var(--courbe);stroke-width:2.5}
.graph .aire{stroke:none}
.graph .bg{fill:var(--gain-fill)}.graph .bp{fill:var(--loss-fill)}
.graph .xh{stroke:var(--ink2);stroke-opacity:.6;stroke-dasharray:3 3}
.graph .pt{fill:var(--courbe);stroke:var(--surface);stroke-width:2}
.graph .ligne-c{fill:none;stroke:var(--ink2);stroke-width:1.6;stroke-dasharray:5 4}
.graph .pt-c{fill:var(--ink2);stroke:var(--surface);stroke-width:1.5}
.graph .pt-c[r="9"]{fill:transparent;stroke:none}      /* zones de toucher, invisibles */
.graph .fin{fill:var(--ink);font-weight:650;font-size:13px;paint-order:stroke;stroke:var(--surface);stroke-width:5px;stroke-linejoin:round}
.graph .ligne-i{fill:none;stroke:var(--doji-fill);stroke-width:2}
.graph .pt-i{fill:var(--doji-fill);stroke:var(--surface);stroke-width:1.5}
.graph .ligne-b{fill:none;stroke:var(--test-b);stroke-width:2}
.graph .ligne-tc{fill:none;stroke:var(--test-c);stroke-width:2}
.graph .ligne-td{fill:none;stroke:var(--test-d);stroke-width:2;stroke-dasharray:6 3}
.graph .ligne-te{fill:none;stroke:var(--test-e);stroke-width:2.5;stroke-dasharray:2 4}
.graph .pt-te{fill:var(--test-e);stroke:var(--surface);stroke-width:1.5}
.graph .pt-td{fill:var(--test-d);stroke:var(--surface);stroke-width:1.5}
.graph .pt-tc{fill:var(--test-c);stroke:var(--surface);stroke-width:1.5}
.graph .pt-b{fill:var(--test-b);stroke:var(--surface);stroke-width:1.5}
.tip{position:fixed;z-index:50;background:var(--ink);color:var(--page);padding:6px 10px;border-radius:4px;font-size:13px;pointer-events:none;max-width:240px;box-shadow:0 4px 14px rgba(0,0,0,.3)}
.alloc{display:flex;gap:2px;height:20px;margin:2px 0 12px}
.alloc i{display:block;min-width:3px}
.legende{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13.5px;color:var(--ink2)}
.legende span{display:inline-flex;align-items:center;gap:7px}
.legende b{color:var(--ink);font-weight:650}
.legende i{width:10px;height:10px;display:inline-block}
.legende-o{display:flex;gap:6px 18px;flex-wrap:wrap;font-size:13px;color:var(--ink2);margin-top:10px}
.legende-o i{display:inline-block;width:18px;height:0;border-top:3px solid var(--courbe);vertical-align:middle;margin-right:7px}
.legende-o i.l-c{border-top:2px dashed var(--ink2)}
.legende-o i.l-i{border-top-color:var(--doji-fill)}
.legende-o i.l-b{border-top-color:var(--test-b)}.legende-o i.l-tc{border-top-color:var(--test-c)}.legende-o i.l-td{border-top-color:var(--test-d);border-top-style:dashed}.legende-o i.l-te{border-top-color:var(--test-e);border-top-style:dotted}
.verdict-i{margin:12px 0 0;font-size:14.5px;line-height:1.5}
/* tableaux */
.tw{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{padding:10px 12px;text-align:right;white-space:nowrap;border-top:1px solid var(--line)}
th{font-weight:600;color:var(--ink2);font-size:13px;border-top:0;background:var(--chip)}
th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){text-align:left}
.stat th:nth-child(2),.stat td:nth-child(2){text-align:right}
.tw td small{color:var(--ink2)}
/* vide */
.vide{background:var(--tuile);border-left:3px solid var(--line);padding:16px 18px;color:var(--ink2);max-width:76ch}
.vide b{display:block;color:var(--ink);font-size:16px;margin-bottom:4px}
.vide .btn{margin-top:14px}
section>.vide:only-child{background:none;border:0;padding:0}
.main>.vide{margin-top:14px;max-width:none;background:var(--surface)}
/* fenêtres */
dialog{border:1px solid var(--line);padding:0;border-radius:6px;max-width:min(520px,calc(100vw - 24px));width:100%;background:var(--surface);color:var(--ink);box-shadow:0 20px 60px rgba(0,0,0,.5)}
dialog::backdrop{background:rgba(4,8,16,.7)}
.dlg{padding:20px 20px 16px;max-height:calc(100vh - 40px);overflow:auto}
.dlg h2{font-size:20px;margin-bottom:4px}
.champs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:14px 0}
.champs .large{grid-column:1/-1}
.champ{display:flex;flex-direction:column;gap:4px;min-width:0}
.champ label,.champ .lbl{font-size:13.5px;color:var(--ink2)}
.champ input,.champ select,.champ textarea{width:100%;padding:9px 11px;border:1px solid var(--line);border-radius:4px;background:var(--tuile);min-height:42px;font-size:16px}
.champ textarea{min-height:140px;font-family:ui-monospace,Menlo,monospace;font-size:12px}
.champ textarea.com-t{min-height:88px;font:inherit;font-size:16px;line-height:1.45;resize:vertical}
.champ small{color:var(--ink2);font-size:12.5px}
.com{border-left:3px solid var(--line);padding:1px 0 1px 10px;font-size:14px;line-height:1.45;white-space:pre-wrap;overflow-wrap:anywhere}
.com b{display:block;font-size:13px;font-weight:600;color:var(--ink2)}
.com.vide-c{color:var(--ink2)}
.recap{background:var(--chip);border-radius:4px;padding:10px 12px;font-size:14px;margin:4px 0 12px;line-height:1.55}
.recap b{font-weight:650}
.erreur{color:var(--loss);font-size:13.5px;min-height:18px;margin:0 0 8px}
.pied{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap}
@media (max-width:420px){.champs{grid-template-columns:minmax(0,1fr)}}
.note{font-size:13px;color:var(--ink2);margin:22px 4px 0;max-width:86ch}
@media (prefers-reduced-motion:no-preference){.btn{transition:border-color .12s}}
/* annonces */
.evts{display:flex;flex-wrap:wrap;gap:6px}
.evt{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;font-weight:600;border-radius:999px;padding:2px 10px}
.evt svg{width:13px;height:13px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex:none}
.evt.r{background:var(--er-bg);color:var(--er-ink)}
.evt.d{background:var(--ed-bg);color:var(--ed-ink)}
.evt.r.proche{background:var(--er-solid);color:var(--er-on)}
.evt.d.proche{background:var(--ed-solid);color:var(--ed-on)}
/* messages */
#maj-bandeau{position:fixed;left:12px;right:12px;top:calc(62px + env(safe-area-inset-top));z-index:40;display:flex;align-items:center;justify-content:space-between;gap:10px;background:var(--surface);border:1px solid var(--accent);border-radius:4px;padding:8px 10px 8px 14px;font-size:14px;box-shadow:0 6px 20px rgba(0,0,0,.35)}
.alerte-s{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap;background:var(--accent-soft);border:1px solid var(--line);border-radius:4px;padding:10px 14px;margin:0 0 14px;font-size:14px}
.alerte-s span{flex:1 1 260px;min-width:0}
.alerte-stop{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap;background:var(--loss-soft);border:1px solid var(--loss-fill);border-left-width:5px;border-radius:4px;padding:12px 14px;margin:0 0 14px;font-size:14.5px}
.alerte-stop>div{flex:1 1 260px;min-width:0}.alerte-stop b{color:var(--loss)}.alerte-stop ul{margin:4px 0 0;padding-left:18px}
section+.demo{margin-top:14px}
.alerte-stop+.tete{margin-top:24px}
/* objectif annuel */
.intro-o p{margin:0 0 10px;max-width:68ch;line-height:1.55}
.om{display:grid;grid-template-columns:120px minmax(110px,1fr) 330px 180px;gap:6px 14px;align-items:center;border-top:1px solid var(--line);padding:12px 0}
.om:first-child{border-top:0}
.om.cur{background:var(--tuile);box-shadow:inset 3px 0 var(--accent);padding-left:14px;padding-right:10px}
.om-t{display:flex;flex-direction:column;gap:4px;align-items:flex-start}
.badge-o{white-space:nowrap;font-size:12.5px;font-weight:600;padding:2px 10px;border-radius:999px;background:var(--chip);color:var(--ink2)}
.badge-o.atteint{background:var(--gain-bg);color:var(--gain)}
.badge-o.manque,.badge-o.arenseigner{background:var(--loss-bg);color:#fff}
.badge-o.encours{background:var(--er-solid);color:var(--er-on)}
.om-g{min-width:0}
.barre-o{height:10px;background:var(--chip);overflow:hidden}
.barre-o i{display:block;height:100%;background:var(--courbe)}
.om.atteint .barre-o i{background:var(--gain-fill)}
.om.manque .barre-o i{background:var(--doji-fill)}
.om-v{font-size:13.5px;margin-top:4px;font-weight:650}
.om-v small{font-weight:400;color:var(--ink2)}
.om-d{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px 12px;font-size:14px}
.om-d>div{display:flex;flex-direction:column;min-width:0}
.om-d span{color:var(--ink2);font-size:12.5px}
.om-d small{font-size:12.5px}
.om-a{display:flex;flex-direction:column;gap:4px;align-items:flex-end}
.om-a small{color:var(--ink2);font-size:12.5px;text-align:right;max-width:190px}
.barre-an{position:relative;height:20px;background:var(--chip)}
.barre-an i{position:absolute;left:0;top:0;bottom:0;background:var(--courbe)}
.barre-an u{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--ink2);opacity:.45;text-decoration:none}
.barre-an-l{display:flex;justify-content:space-between;gap:10px;font-size:13.5px;color:var(--ink2);margin-top:8px;flex-wrap:wrap}
.om.avenir{grid-template-columns:230px minmax(0,1fr)}
.om.avenir .om-t{flex-direction:row;align-items:center;gap:8px}
.om.avenir .om-d{grid-template-columns:repeat(2,minmax(0,200px))}
@media (max-width:1100px){
  .om.avenir{grid-template-columns:minmax(0,1fr)}
  .om.avenir .om-d{grid-column:1 / -1;grid-row:auto;grid-template-columns:repeat(2,minmax(0,1fr))}
  .om{grid-template-columns:minmax(0,1fr) auto}
  .om-t{grid-column:1;flex-direction:row;align-items:center;gap:8px}
  .om-a{grid-column:2;grid-row:1;align-items:flex-end}
  .om-a small{display:none}
  .om-g,.om-d{grid-column:1 / -1}
}
/* simulateur */
.ms{border-top:1px solid var(--line);padding:16px 0}
.ms:last-child{padding-bottom:0}
.ms-t{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:10px}
.ms-t b{font-size:16px}
.ms-c{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.ms-un{grid-template-columns:1fr}
.ms-col{background:var(--tuile);border:1px solid var(--line);border-radius:4px;padding:10px 12px;min-width:0}
.ms-col .ms-l{display:block;font-size:13px;color:var(--ink2)}
.ms-col b{display:block;font-size:22px;letter-spacing:-.02em;margin:2px 0}
.ms-col small{display:block;font-size:13px;color:var(--ink2);line-height:1.35}
.verdict-s{margin:12px 0 4px;line-height:1.45;max-width:80ch}
.ms-l2{margin-top:8px;font-size:13.5px;color:var(--ink2);line-height:1.9}
.ms-l2>span:first-child{margin-right:6px}
.chip-s{display:inline-block;background:var(--chip);color:var(--ink);border-radius:999px;padding:0 10px;margin:0 4px 0 0;font-size:13px}
.ms-tw{margin-top:12px}
.stat{margin-bottom:22px}.stat:last-child{margin-bottom:0}
.stat h3{margin:0 0 8px;font-size:15px;color:var(--ink)}
.regles summary{cursor:pointer;font-weight:650}
.regles ul{margin:12px 0 0;padding-left:18px;color:var(--ink2);line-height:1.5;max-width:86ch}
.regles li{margin-bottom:6px}
@media (max-width:420px){.ms-col b{font-size:19px}.ms-c{gap:8px}}
"""

JS = r"""(function(){
"use strict";
var D=window.DATA, KEY="portefeuille_ha_v1", THEME="theme_ha2";
var $=function(s,e){return (e||document).querySelector(s)};
var $$=function(s,e){return Array.prototype.slice.call((e||document).querySelectorAll(s))};
var esc=function(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})};
var nf=function(v,d){d=d==null?2:d;return Number(v+0).toLocaleString("fr-FR",{minimumFractionDigits:d,maximumFractionDigits:d})};
var rd=function(v,d){var k=Math.pow(10,d);return Math.round(v*k)/k};
var sg=function(v){return v>0?"+":(v<0?"−":"")};
/* cours en monnaie de cotation : 3 décimales sous 5, sinon le stop serait arrondi trop fort */
var np=function(v){return nf(v,Math.abs(v)<5?3:2)};
var eur=function(v,d){return nf(v,d)+"\u00a0€"};
var eurS=function(v,d){d=d==null?2:d;return sg(rd(v,d))+nf(Math.abs(v),d)+"\u00a0€"};
var pc=function(v,d){d=d==null?1:d;return sg(rd(v,d))+nf(Math.abs(v),d)+"\u00a0%"};
var sum=function(a){return a.reduce(function(x,y){return x+y},0)};
var dev=function(c){return (D.dv||{})[c]||(/\.PA$/.test(c)?"€":"$")};
/* unités de la devise d dans 1 euro (1 pour l'euro, null si inconnu) ; Bourse d'une action, d'après la fin de son code */
var txDe=function(d){return d==="€"?1:(d==="$"?D.taux:(D.tx||{})[d])||null};
var place=function(c){var m=/\.([A-Z]+)$/.exec(c);return m?m[1]:"US"};
var DEVN={"€":"euros","$":"dollars","p":"pence, 100 p = 1 livre","CHF":"francs suisses","SEK":"couronnes suédoises","DKK":"couronnes danoises","NOK":"couronnes norvégiennes"};
var optDev=function(d){return '<option value="'+d+'">'+d+' ('+DEVN[d]+')</option>'};
var fd=function(s){return s?s.slice(8,10)+"/"+s.slice(5,7)+"/"+s.slice(0,4):""};
var today=function(){var d=new Date();return d.getFullYear()+"-"+("0"+(d.getMonth()+1)).slice(-2)+"-"+("0"+d.getDate()).slice(-2)};
var cl=function(v){return v>0?"gain":(v<0?"perte":"")};
var pill=function(v,txt){return '<span class="pill '+(v>0?"g":(v<0?"p":""))+'">'+txt+'</span>'};

var NOM=function(c){return D.noms[c]||c};
var TICK=function(c){return D.ticks[c]||c.replace(/\.PA$/,"")};
/* étiquette d'une action : 3 = éligible PEA et sans doute chez Bourse Direct, 1 = éligible PEA, 2 = à vérifier, sinon CTO (rien si l'action n'est pas suivie) */
var PEA=function(c){var e=(D.pea||{})[c];return e===3?'<span class="tag pea bd">Bourse Direct</span>':(e===1?'<span class="tag pea">PEA</span>':(e===2?'<span class="tag">PEA à vérifier</span>':(D.ticks[c]?'<span class="tag">CTO</span>':"")))};
/* Aperçu : ticker en étiquette, puis l'étiquette de l'action */
var FICHE=function(c){return ' <span class="infos"><span class="tag tk-nom">'+esc(TICK(c))+'</span>'+PEA(c)+'</span>'};
var AUTRES="Autre Europe";
var ZONE=function(c){return D.zones[c]||""};
var ORDRE=D.ordre;
var indice=function(z){return z.split(" + ")[0]};
function groupes(liste,get){var o=[];ORDRE.forEach(function(n){var g=liste.filter(function(x){return indice(ZONE(get(x)))===n});if(g.length)o.push([n,g])});return o}
var yahoo=function(c){return "https://fr.finance.yahoo.com/quote/"+encodeURIComponent(c)};
var RK="reglages_ha_v1";
var R=(function(){try{var o=JSON.parse(localStorage.getItem(RK));if(o&&o.risque>0)return o}catch(e){}return {risque:50}})();
function sauverR(){try{localStorage.setItem(RK,JSON.stringify(R))}catch(e){}}
var ICAL='<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="5.5" width="16" height="14.5" rx="2.5"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/></svg>';
var ICOIN='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8"/><path d="M14.8 9.4a3.2 3.2 0 1 0 0 5.2M8.5 11h5M8.5 13h5"/></svg>';
function evtChips(c){
  var e=D.evt&&D.evt[c];if(!e)return "";
  var t0=new Date(today()+"T00:00:00"),o="";
  function un(iso,ic,lab,tit,k){
    if(!iso)return;var dd=Math.round((new Date(iso+"T00:00:00")-t0)/864e5);if(dd<0||dd>45)return;
    o+='<span class="evt '+k+(dd<=7?" proche":"")+'" title="'+esc(tit)+'">'+ic+lab+" "+(dd===0?"aujourd'hui":dd===1?"demain":"dans "+dd+" j")+" ("+iso.slice(8,10)+"/"+iso.slice(5,7)+")</span>"}
  un(e.res,ICAL,"Résultats","Publication des résultats : le cours peut bouger fortement ce jour-là","r");
  un(e.div,ICOIN,"Dividende","Date de détachement du dividende : acheter à partir de cette date ne donne plus droit au dividende, et le cours baisse en général du montant versé","d");
  return o?'<div class="evts">'+o+'</div>':"";
}
function taille(s,prix,d){
  var fx=txDe(d);
  if(!fx||!(R.risque>0)||prix==null||!(prix>s.stop))return "";
  var perte=(prix-s.stop)/fx,n=Math.floor(R.risque/perte),cout=n*prix/fx;
  var v=n>=1?n+" action"+(n>1?"s":"")+'<small>≈ '+eur(cout,0)+' investis</small>':'Moins d\'une action<small>le stop est trop large pour ce montant</small>';
  return '<div class="large"><dt>Pour risquer '+eur(R.risque,0)+' au stop</dt><dd>'+v+'</dd></div>';
}

/* icônes */
var IC={
apercu:'<svg class="ic" viewBox="0 0 24 24"><rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/></svg>',
signaux:'<svg class="ic" viewBox="0 0 24 24"><path d="M3 12h4l3-8 4 16 3-8h4"/></svg>',
portefeuille:'<svg class="ic" viewBox="0 0 24 24"><rect x="3" y="7" width="18" height="13" rx="2.5"/><path d="M8 7V5.5A1.5 1.5 0 0 1 9.5 4h5A1.5 1.5 0 0 1 16 5.5V7M3 13h18"/></svg>',
performance:'<svg class="ic" viewBox="0 0 24 24"><path d="M4 19V5M4 19h16M8 15l3-4 3 2 5-6"/></svg>',
simulateur:'<svg class="ic" viewBox="0 0 24 24"><path d="M4 19V5M4 19h16"/><path d="M7 16l4-6 3 3 5-7"/><path d="M7 12l4 1 3 3 5-3" stroke-dasharray="2.5 2.5"/></svg>'};
var ICS={ok:'<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',ko:'<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>',mid:'<svg viewBox="0 0 24 24"><path d="M12 7v6M12 17h.01"/></svg>'};
var MARQUE='<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="1" y="1" width="30" height="30" rx="4" fill="none" stroke="#f7a325" stroke-width="2"/><path d="M16 6v20" stroke="#f7a325" stroke-width="2.2" stroke-linecap="round"/><path d="M10 16h12" stroke="#f7a325" stroke-width="3.4" stroke-linecap="round"/></svg>';
var TABS=[["apercu","Aperçu"],["signaux","Signaux"],["portefeuille","Portefeuille"],["performance","Performance"],["simulateur","Simulateur"]];

/* portefeuille : stocké uniquement dans ce navigateur */
var P=charger();
function charger(){try{var o=JSON.parse(localStorage.getItem(KEY));if(o&&Array.isArray(o.positions)&&Array.isArray(o.trades))return o}catch(e){}return {positions:[],trades:[]}}
function sauver(){try{localStorage.setItem(KEY,JSON.stringify(P));planifierEnvoi();return true}catch(e){return false}}
var uid=function(){return Date.now().toString(36)+Math.random().toString(36).slice(2,6)};

/* calculs */
var cours=function(c){return D.cours[c]||null};
/* cours en direct : lus dans prix.json à chaque ouverture ou rechargement de la page, fichier publié régulièrement par GitHub (aucune donnée du portefeuille n'en sort) */
var DEPOT="CLCP84/bourse";
var LIVE={px:{},t:null,gen:null,ok:0,n:0,err:null,busy:false,fx:false};
function hParis(ts){try{return new Intl.DateTimeFormat("fr-FR",{timeZone:"Europe/Paris",day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"}).format(new Date(ts*1000)).replace(",","")}catch(e){return ""}}
function hm(ts){try{return new Intl.DateTimeFormat("fr-FR",{timeZone:"Europe/Paris",hour:"2-digit",minute:"2-digit"}).format(new Date(ts*1000))}catch(e){return ""}}
function jourParis(ts){try{return new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Paris",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date(ts*1000))}catch(e){return ""}}
function actualiser(auto){
  if(LIVE.busy)return;
  if(auto&&!P.positions.length)return;
  LIVE.essai=Date.now();
  /* actualisation automatique : ne pas redessiner la page pendant une saisie */
  var render=function(){var a=document.activeElement;if(auto===true&&a&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)&&$("#vue").contains(a))return;dessiner()};
  var codes=[];P.positions.forEach(function(p){if(p.code&&codes.indexOf(p.code)<0)codes.push(p.code)});
  if(!codes.length){LIVE.err="Aucune position à actualiser.";render();return}
  LIVE.busy=true;LIVE.err=null;render();
  var ctl=window.AbortController?new AbortController():null,tm=setTimeout(function(){if(ctl)ctl.abort()},12000);
  fetch("https://raw.githubusercontent.com/"+DEPOT+"/prix/prix.json?t="+Date.now(),{cache:"no-store",signal:ctl?ctl.signal:undefined})
    .then(function(r){clearTimeout(tm);if(!r.ok)throw new Error("http "+r.status);return r.json()})
    .then(function(j){
      var C=j&&j.cours;if(!C)throw new Error("vide");
      var ok=0;
      codes.forEach(function(c){var e=C[c];if(e&&e.p>0){LIVE.px[c]={px:e.p,prev:e.v>0?e.v:null,date:e.t?hParis(e.t):"",bas:e.b>0?e.b:null,jour:e.t?jourParis(e.t):""};ok++}});
      var fx=C["EURUSD=X"];
      if(fx&&fx.p>0.5&&fx.p<2.5){D.taux=fx.p;LIVE.fx=true}
      Object.keys(D.fx).forEach(function(d){var e=C[D.fx[d][0]];if(d!=="$"&&e&&e.p>0){D.tx=D.tx||{};D.tx[d]=e.p*D.fx[d][1]}});
      LIVE.busy=false;LIVE.n=codes.length;LIVE.ok=ok;LIVE.gen=j.genere||null;
      if(ok>0)LIVE.t=Date.now();
      LIVE.err=ok===0?"Aucune de tes actions n'est dans le fichier des cours.":(ok<codes.length?(codes.length-ok)+" action(s) absente(s) du fichier : leur cours reste celui de la dernière clôture.":null);
      relancerCours();
      render();
    })
    .catch(function(e){
      clearTimeout(tm);LIVE.busy=false;
      LIVE.err=String(e&&e.message).indexOf("http 404")===0
        ?"Les cours en direct ne sont pas encore publiés. Dans GitHub, ouvre Actions > Prix en direct > Run workflow, attends 3 minutes, puis réessaie."
        :"Impossible de lire les cours en direct (réseau ou bloqueur de contenu). Les cours de la dernière clôture restent affichés.";
      render();
    });
}
/* cours trop vieux pendant la Bourse : la page relance « Prix en direct » avec la clé GitHub de cet appareil, 10 minutes au moins entre deux relances */
function bourseOuverte(){
  try{var o={};new Intl.DateTimeFormat("en-GB",{timeZone:"Europe/Paris",weekday:"short",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).formatToParts(new Date()).forEach(function(x){o[x.type]=x.value});
    var m=o.hour*60+ +o.minute;return o.weekday!=="Sat"&&o.weekday!=="Sun"&&m>=545&&m<=1330}catch(e){return false}      /* 9 h 05 à 22 h 10 */
}
function relire(){[60,120,180,300].forEach(function(s){setTimeout(function(){if(LIVE.relance)actualiser(true)},s*1000)})}
function relancerCours(){
  var K="relance_prix_ha",cle=cleGH(),n=Date.now();
  if(LIVE.relance&&LIVE.gen*1000>LIVE.relance)LIVE.relance=null;                  /* les nouveaux cours sont arrivés */
  if(!cle||!LIVE.gen||n/1000-LIVE.gen<1200||!bourseOuverte())return;
  var av=+lireLS(K)||0;
  if(n-av<600000){if(!LIVE.relance&&LIVE.gen*1000<av){LIVE.relance=av;relire()}return}      /* page rechargée pendant l'attente */
  if(ENVOI.busy||texteAlertes()!==lireLS(CLE_AL))return;                          /* l'envoi de la liste relance déjà */
  try{localStorage.setItem(K,String(n))}catch(e){return}
  LIVE.relance=n;
  gh(cle,"POST","workflows/prix.yml/dispatches",{ref:"main"}).then(relire,function(e){LIVE.relance=null;try{localStorage.removeItem(K)}catch(x){}if(/^http 40[134]$/.test(String(e&&e.message)))ENVOI.err=erreurGH(e);dessiner()});
}
function etatLive(){
  if(LIVE.busy)return '<div class="sous">Actualisation des cours en cours…</div>';
  var h='';
  if(LIVE.t&&LIVE.gen){
    var age=Math.max(0,Math.round((Date.now()/1000-LIVE.gen)/60));
    h+='<div class="sous">Cours publiés à '+hm(LIVE.gen)+' (il y a '+(age>=120?Math.round(age/60)+" h":age+" min")+'), '+LIVE.ok+'/'+LIVE.n+' action(s)'+(LIVE.fx?", taux EUR/USD à jour":"")+'. Relus à chaque ouverture de la page.</div>';
    if(LIVE.relance)h+='<div class="sous" role="status">Ces cours sont trop vieux : GitHub est relancé, les nouveaux arrivent dans 1 à 5 minutes.</div>';
    else if(age>180)h+='<div class="sous">Ces cours datent de plus de 3 heures : la Bourse est fermée ou GitHub a pris du retard.</div>';
  }else h+='<div class="sous">Valeurs en euros, calculées sur la dernière clôture.</div>';
  if(LIVE.err)h+='<div class="sous perte" role="status">'+esc(LIVE.err)+'</div>';
  return h;
}
/* « Sur la séance » : de 0 h à 23 h 59 (heure de Paris). Une action ne compte que si son dernier cours date d'aujourd'hui ;
   avant l'ouverture de sa Bourse elle vaut 0, après la fermeture sa variation reste jusqu'à minuit. Sans cours en direct : inconnu. */
var duJour=function(L){return !!L&&L.jour!==""&&L.jour===jourParis(Date.now()/1000)};
var fxOf=function(p){return txDe(p.dev)||p.taux||null};
/* position saisie avant que l'action soit suivie, dans une autre monnaie que celle de sa Bourse : on garde le cours saisi à la main */
var autreDev=function(p){return !!D.noms[p.code]&&dev(p.code)!==p.dev};
function valeur(p){
  var L=autreDev(p)?null:LIVE.px[p.code],k=autreDev(p)?null:L?[L.px,L.prev,L.date]:cours(p.code),nat=k?k[0]:(p.manuel!=null?p.manuel:null);
  if(nat==null)return null;
  var fx=fxOf(p);if(!fx)return {nat:nat,noFx:true};
  var cur=nat/fx,cost=p.qty*p.pru+(p.frais||0),val=p.qty*cur,prev=L?(duJour(L)?L.prev:nat):null;
  return {nat:nat,cur:cur,value:val,cost:cost,latent:val-cost,latentPct:cost?(val-cost)/cost*100:0,
    day:prev!=null?p.qty*(nat-prev)/fx:null,dayPct:prev?(nat/prev-1)*100:null,date:k?k[2]:null,manuel:!k,live:!!L};
}
/* stop atteint : cours actuel au stop ou en dessous, ou plus bas de la séance au stop ou en dessous (sauf le jour de l'achat, où ce plus bas peut précéder l'achat) */
function basStop(p){var L=autreDev(p)?null:LIVE.px[p.code];return p.stop!=null&&L&&L.bas!=null&&L.bas<=p.stop&&L.jour&&p.date&&p.date<L.jour?L.bas:null}
function etatPos(p,v){
  if(!v||v.noFx&&false)return null;
  if(p.stop!=null&&(v.nat<=p.stop||basStop(p)!=null))return "ko";
  if(p.obj!=null&&v.nat>=p.obj)return "ok";
  return null;
}
function alerteStop(){
  var l=P.positions.map(function(p){return {p:p,v:valeur(p)}}).filter(function(r){return etatPos(r.p,r.v)==="ko"});
  if(!l.length)return "";
  return '<div class="alerte-stop" role="alert"><div><b>Stop atteint sur '+l.length+' action'+(l.length>1?"s":"")+'</b><ul>'+l.map(function(r){
    var p=r.p,v=r.v,d=" "+p.dev;
    return '<li>'+esc(p.nom||NOM(p.code))+' : stop '+np(p.stop)+d+', '+(v.nat<=p.stop?"cours "+np(v.nat)+d:"plus bas de la séance "+np(basStop(p))+d+", cours remonté à "+np(v.nat)+d)+(v.date?" ("+esc(v.date)+")":"")+'</li>'}).join("")+
    '</ul></div>'+(S.tab==="portefeuille"?"":'<button type="button" class="btn petit pri" data-act="aller" data-t="portefeuille">Voir mes positions</button>')+'</div>';
}
/* vente selon les règles officielles 2027 (hors stop) : doji rouge, le jour de l'achat ou après, puis bougie rouge ; ou durée maximale. Même calcul que vente_officielle() */
function venteOff(p){
  if(!p.date||!D.ventes)return null;
  var js=(D.seances[place(p.code)]||[]).filter(function(d){return d>=p.date}),n=js.length,fin=D.duree_vente-1;
  if(!cours(p.code))return null;
  var v=(D.ventes[p.code]||[]).filter(function(x){return x[0]>=p.date})[0];
  if(v&&n<130&&js.indexOf(v[1])<fin)return "doji rouge puis bougie rouge le "+fd(v[1])+" : vendre à l'ouverture suivante";
  if(n>=fin)return n===fin?"la prochaine séance est la "+D.duree_vente+"e : vendre à sa clôture":"gardée depuis "+(n>=130?"130 séances ou plus":n+" séances")+" (maximum "+D.duree_vente+") : à vendre";
  return null;
}
function alerteVente(){
  var l=P.positions.map(function(p){return {p:p,m:venteOff(p)}}).filter(function(r){return r.m});
  if(!l.length)return "";
  return '<div class="alerte-stop" role="alert"><div><b>Vente à faire selon les règles 2027 : '+l.length+' action'+(l.length>1?"s":"")+'</b><ul>'+l.map(function(r){
    return '<li>'+esc(r.p.nom||NOM(r.p.code))+' : '+esc(r.m)+'</li>'}).join("")+
    '</ul></div>'+(S.tab==="portefeuille"?"":'<button type="button" class="btn petit pri" data-act="aller" data-t="portefeuille">Voir mes positions</button>')+'</div>';
}
function totaux(){
  var rows=P.positions.map(function(p){return {p:p,v:valeur(p)}}),ok=rows.filter(function(r){return r.v&&!r.v.noFx});
  var val=sum(ok.map(function(r){return r.v.value})),cost=sum(ok.map(function(r){return r.v.cost}));
  var jr=ok.filter(function(r){return r.v.day!=null});
  return {rows:rows,ok:ok,val:val,cost:cost,latent:val-cost,pct:cost?(val-cost)/cost*100:0,day:jr.length?sum(jr.map(function(r){return r.v.day})):null,
    manquants:rows.length-ok.length};
}
function statsTrades(){
  var t=P.trades.slice(),n=t.length;if(!n)return null;
  var w=t.filter(function(x){return x.pnl>0}),l=t.filter(function(x){return x.pnl<=0});
  var gw=sum(w.map(function(x){return x.pnl})),gl=sum(l.map(function(x){return x.pnl}));
  var jours=t.map(function(x){return Math.max(0,Math.round((new Date(x.dateVente)-new Date(x.dateAchat))/864e5))});
  return {n:n,w:w.length,total:sum(t.map(function(x){return x.pnl})),taux:w.length/n*100,
    moyG:w.length?gw/w.length:null,moyP:l.length?gl/l.length:null,pf:gl<0?gw/-gl:null,esp:sum(t.map(function(x){return x.pnl}))/n,
    best:t.reduce(function(a,b){return b.pnl>a.pnl?b:a}),worst:t.reduce(function(a,b){return b.pnl<a.pnl?b:a}),duree:sum(jours)/n};
}

/* jauge stop - objectif, dessinée comme une bougie couchée : mèche du stop à l'objectif, corps de l'achat au cours (doji s'il n'y a pas d'achat) */
function jauge(o){
  var vals=[o.prix,o.stop,o.obj].concat(o.achat!=null?[o.achat]:[]);
  var lo=Math.min.apply(null,vals),hi=Math.max.apply(null,vals),sp=(hi-lo)||1;
  var X=function(v){return 1+(v-lo)/sp*98},f=function(v){return v.toFixed(2)},x=X(o.prix);
  var trait=function(cls,a,b){return '<div class="'+cls+'" style="left:'+f(Math.min(a,b))+'%;width:'+f(Math.abs(b-a))+'%"></div>'};
  /* étiquette au-dessus d'un repère, calée à gauche ou à droite près des bords */
  var haut=function(t,p){return '<span class="lb h" style="'+(p<12?"left:0":p>88?"right:0":"left:"+f(p)+"%;transform:translateX(-50%)")+'">'+t+'</span>'};
  var h='<div class="jauge'+(o.mini?" mini":"")+'" role="img" aria-label="'+esc(o.aria)+'">'+trait("meche",X(o.stop),X(o.obj));
  if(o.achat!=null)h+=trait("corps "+(o.prix>=o.achat?"gn":"rk"),X(o.achat),x);
  h+='<div class="tk s" style="left:'+f(X(o.stop))+'%"></div><div class="tk o" style="left:'+f(X(o.obj))+'%"></div>'+
    '<div class="mk'+(o.achat==null?" dj":"")+'" style="left:'+f(x)+'%"></div>'+haut("Cours",x);
  if(o.achat!=null&&Math.abs(X(o.achat)-x)>24)h+=haut("Achat",X(o.achat));
  return h+'<span class="lb l">Stop '+np(o.stop)+' '+o.dv+'</span><span class="lb r">Objectif '+np(o.obj)+' '+o.dv+'</span></div>';
}
function verdict(r){return r>=2?["ok","favorable"]:(r>=1?["mid","moyen"]:["ko","défavorable"])}
function rr(r){var v=verdict(r);return '<span class="rr '+v[0]+'">'+ICS[v[0]]+nf(r,1)+" "+v[1]+'</span>'}
var eqv=function(v,d){var f=txDe(d);return d!=="€"&&f?eur(v/f):""};

/* infobulle */
var tip=null,tipG=null;
function showTip(e,t){tipG=e.currentTarget;tip=tip||$("#tip");tip.textContent=t;tip.hidden=false;var w=tip.offsetWidth,x=e.clientX+12,y=e.clientY-38;if(x+w>innerWidth-8)x=e.clientX-w-12;tip.style.left=Math.max(8,x)+"px";tip.style.top=Math.max(8,y)+"px"}
function hideTip(){tip=tip||$("#tip");tip.hidden=true}
/* le graphique peut disparaître ou défiler sans prévenir (changement d'onglet, écran tactile) : on ferme alors la bulle et son trait */
function fermerTip(){if(!tip||tip.hidden)return;if(tipG)tipG.dispatchEvent(new Event("pointerleave"));hideTip()}
window.addEventListener("scroll",fermerTip,{capture:true,passive:true});
document.addEventListener("pointerdown",function(e){if(!tipG||!tipG.contains(e.target))fermerTip()},true);

/* graphiques */
function ticks(min,max,n){var sp=(max-min)||1,raw=sp/n,mag=Math.pow(10,Math.floor(Math.log10(raw))),f=raw/mag,step=(f<=1?1:f<=2?2:f<=5?5:10)*mag,o=[];
  for(var v=Math.ceil(min/step-1e-9)*step;v<=max+1e-9;v+=step)o.push(Math.round(v/step)*step);return o}
var AFTER=[];
function echelles(vals,H,T,B){
  var lo=Math.min(0,Math.min.apply(null,vals)),hi=Math.max(0,Math.max.apply(null,vals));if(lo===hi)hi=lo+1;
  var pad=(hi-lo)*.1;if(lo<0)lo-=pad;if(hi>0)hi+=pad;
  return {lo:lo,hi:hi,Y:function(v){return T+(hi-v)/(hi-lo)*(H-T-B)}};
}
var gid=0;
function chartW(){var m=$("#vue");return Math.max(300,Math.min(1160,(m?m.clientWidth:640)-(innerWidth>=980?86:50)))}
function chartCumul(pts){
  var id="g"+(++gid),W=chartW(),H=250,L=52,R=16,T=14,B=28;
  var xs=pts.map(function(p){return p.t}),x0=Math.min.apply(null,xs),x1=Math.max.apply(null,xs);if(x0===x1){x0-=864e5;x1+=864e5}
  var ec=echelles(pts.map(function(p){return p.y}),H,T,B),Y=ec.Y,X=function(t){return L+(t-x0)/(x1-x0)*(W-L-R)};
  var s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Résultat cumulé des trades clôturés"><defs><linearGradient id="'+id+'d" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--courbe)" stop-opacity=".5"/><stop offset="1" stop-color="var(--courbe)" stop-opacity=".04"/></linearGradient></defs>';
  ticks(ec.lo,ec.hi,4).forEach(function(v){s+='<line class="'+(v===0?"base":"grid")+'" x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(v).toFixed(1)+'" y2="'+Y(v).toFixed(1)+'"/><text x="'+(L-8)+'" y="'+(Y(v)+4).toFixed(1)+'" text-anchor="end">'+nf(v,0)+'</text>'});
  var path=pts.map(function(p,i){return (i?"L":"M")+X(p.t).toFixed(1)+","+Y(p.y).toFixed(1)}).join("");
  s+='<path class="aire" fill="url(#'+id+'d)" d="'+path+"L"+X(pts[pts.length-1].t).toFixed(1)+","+Y(0).toFixed(1)+"L"+X(pts[0].t).toFixed(1)+","+Y(0).toFixed(1)+'Z"/>';
  s+='<path class="ligne-g" d="'+path+'"/>';
  var last=pts[pts.length-1];
  s+='<text x="'+L+'" y="'+(H-8)+'">'+fd(pts[0].d)+'</text><text x="'+(W-R)+'" y="'+(H-8)+'" text-anchor="end">'+fd(last.d)+'</text>';
  s+='<line class="xh" id="'+id+'x" y1="'+T+'" y2="'+(H-B)+'" style="display:none"/><circle class="pt" id="'+id+'c" r="4.5" style="display:none"/>';
  s+='<circle class="pt" r="4.5" cx="'+X(last.t).toFixed(1)+'" cy="'+Y(last.y).toFixed(1)+'"/>';
  s+='<text x="'+(X(last.t)-8).toFixed(1)+'" y="'+(Y(last.y)-10).toFixed(1)+'" text-anchor="end" class="fin">'+eurS(last.y,0)+'</text></svg>';
  AFTER.push(function(){
    var g=$("#"+id);if(!g)return;var svg=$("svg",g),xl=$("#"+id+"x"),c=$("#"+id+"c");
    function mv(e){var r=svg.getBoundingClientRect(),vx=(e.clientX-r.left)/r.width*W,best=pts[0],bd=1e9;
      pts.forEach(function(p){var d=Math.abs(X(p.t)-vx);if(d<bd){bd=d;best=p}});
      xl.setAttribute("x1",X(best.t));xl.setAttribute("x2",X(best.t));xl.style.display="";c.setAttribute("cx",X(best.t));c.setAttribute("cy",Y(best.y));c.style.display="";
      showTip(e,fd(best.d)+(best.lab?" · "+best.lab:"")+" : cumul "+eurS(best.y))}
    function out(){xl.style.display="none";c.style.display="none";hideTip()}
    g.addEventListener("pointermove",mv);g.addEventListener("pointerdown",mv);g.addEventListener("pointerleave",out);
  });
  return '<div class="graph" id="'+id+'">'+s+'</div>';
}
function chartBarres(trades){
  var id="g"+(++gid),W=chartW(),H=170,L=52,R=16,T=10,B=24,t=trades.slice(-40),n=t.length;
  var ec=echelles(t.map(function(x){return x.pnl}),H,T,B),Y=ec.Y,band=(W-L-R)/n,bw=Math.min(24,band*.7);
  var s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Résultat de chaque trade">';
  ticks(ec.lo,ec.hi,3).forEach(function(v){s+='<line class="'+(v===0?"base":"grid")+'" x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(v).toFixed(1)+'" y2="'+Y(v).toFixed(1)+'"/><text x="'+(L-8)+'" y="'+(Y(v)+4).toFixed(1)+'" text-anchor="end">'+nf(v,0)+'</text>'});
  var y0=Y(0);
  t.forEach(function(x,i){
    var cx=L+band*i+band/2,x1=cx-bw/2,x2=cx+bw/2,y=Y(x.pnl),pos=x.pnl>=0,top=Math.min(y,y0),h=Math.max(Math.abs(y-y0),1),r=Math.min(4,h/2,bw/2),d;
    if(pos)d="M"+x1+","+y0+"V"+(top+r)+"Q"+x1+","+top+" "+(x1+r)+","+top+"H"+(x2-r)+"Q"+x2+","+top+" "+x2+","+(top+r)+"V"+y0+"Z";
    else d="M"+x1+","+y0+"V"+(top+h-r)+"Q"+x1+","+(top+h)+" "+(x1+r)+","+(top+h)+"H"+(x2-r)+"Q"+x2+","+(top+h)+" "+x2+","+(top+h-r)+"V"+y0+"Z";
    s+='<path class="'+(pos?"bg":"bp")+'" d="'+d+'" data-tip="'+esc(NOM(x.code)+" · "+fd(x.dateVente)+" : "+eurS(x.pnl)+" ("+pc(x.pnlPct)+")")+'"/>';
  });
  s+='</svg>';
  AFTER.push(function(){var g=$("#"+id);if(!g)return;
    function mv(e){var el=e.target.closest("[data-tip]");if(el)showTip(e,el.getAttribute("data-tip"));else hideTip()}
    g.addEventListener("pointermove",mv);g.addEventListener("pointerdown",mv);g.addEventListener("pointerleave",hideTip)});
  return '<div class="graph" id="'+id+'">'+s+'</div>';
}
function repartition(ok){
  var tri=ok.slice().sort(function(a,b){return b.v.value-a.v.value}),tot=sum(tri.map(function(r){return r.v.value}));
  if(!tot)return "";
  var parts=tri.slice(0,5).map(function(r,i){return {n:NOM(r.p.code),v:r.v.value,c:"var(--s"+(i+1)+")"}});
  if(tri.length>5)parts.push({n:"Autres",v:sum(tri.slice(5).map(function(r){return r.v.value})),c:"var(--other)"});
  return '<div class="alloc" role="img" aria-label="Répartition du portefeuille">'+parts.map(function(p){return '<i style="flex:'+p.v+';background:'+p.c+'"></i>'}).join("")+'</div>'+
    '<div class="legende">'+parts.map(function(p){return '<span><i style="background:'+p.c+'"></i>'+esc(p.n)+' <b>'+nf(p.v/tot*100,0)+' %</b></span>'}).join("")+'</div>';
}

/* éléments d'interface */
var S={tab:"apercu",ind:"Tous",q:"",perf:"objectif",idx:"^GSPC"};
function tuile(l,v,d,c){return '<div class="tuile"><div class="l">'+l+'</div><div class="v '+(c||"")+'">'+v+'</div><div class="d">'+d+'</div></div>'}
function btns(c){
  return '<a class="btn petit" href="'+yahoo(c)+'" target="_blank" rel="noopener">Cours</a>'+
   (D.prt?'<a class="btn petit sec" href="'+esc(D.prt)+'" target="_blank" rel="noopener">ProRealTime</a>':"")+
   '<button type="button" class="btn petit" data-act="copier" data-t="'+esc(TICK(c))+'">Copier le ticker</button>';
}
function carteSignal(s){
  var c=s.c,d=dev(c),k=cours(c),prix=k?k[0]:null;
  var aria="Stop "+np(s.stop)+" "+d+", cours "+np(prix)+" "+d+", objectif "+np(s.obj)+" "+d;
  var z=ZONE(c);
  return '<article class="pos t-'+verdict(s.ratio)[0]+'"><header><div class="id"><a class="nom" href="'+yahoo(c)+'" target="_blank" rel="noopener">'+esc(NOM(c))+'</a><span class="tick">'+esc(TICK(c))+'</span>'+PEA(c)+(/\+/.test(z)?'<span class="tag">'+esc(z)+'</span>':"")+(s.nv?'<span class="tag new">Nouveau</span>':"")+'</div>'+
    '<div class="px"><b>'+np(prix)+" "+d+'</b>'+(eqv(prix,d)?'<small>≈ '+eqv(prix,d)+'</small>':'')+(k?'<small>clôture du '+esc(k[2])+'</small>':'')+'</div></header>'+
    '<div>'+pill(s.p20,pc(s.p20)+" en 20 séances")+'</div>'+evtChips(c)+
    jauge({stop:s.stop,obj:s.obj,prix:prix,dv:d,aria:aria})+
    '<dl class="faits"><div><dt>Stop</dt><dd>'+np(s.stop)+" "+d+'<small>−'+nf(s.risque,1)+' %'+(eqv(s.stop,d)?" · ≈ "+eqv(s.stop,d):"")+'</small></dd></div>'+
    '<div><dt>Objectif (MM50)</dt><dd>'+np(s.obj)+" "+d+'<small>+'+nf(s.gain,1)+' %'+(eqv(s.obj,d)?" · ≈ "+eqv(s.obj,d):"")+'</small></dd></div>'+
    '<div><dt>Gain pour 1 de risque</dt><dd>'+rr(s.ratio)+'</dd></div>'+
    '<div><dt>Repli</dt><dd>'+s.j+' séance'+(s.j>1?"s":"")+'<small>'+pc(s.ecart)+' sous la MM50</small></dd></div>'+
    '<div class="large"><dt>Acheter à l\'ouverture suivante (règles 2027)</dt><dd>'+(s.omin<s.obj?'entre '+np(s.omin)+' et '+np(s.obj)+" "+d+'<small>en dehors, pas d\'achat</small>':'Pas d\'achat<small>le stop est trop proche de la MM50</small>')+'</dd></div>'+taille(s,prix,d)+'</dl>'+
    '<div class="actions" style="margin-top:2px"><button type="button" class="btn pri petit" data-act="ajout" data-code="'+esc(c)+'">J\'ai acheté</button>'+btns(c)+'</div></article>';
}
function ligneRepli(r){
  var c=r.c,k=cours(c),d=dev(c);
  return '<li class="li"><div><a class="nom" style="font-size:15px" href="'+yahoo(c)+'" target="_blank" rel="noopener">'+esc(NOM(c))+'</a> <span class="tick">'+esc(TICK(c))+'</span>'+
    '<div class="meta">'+r.j+' séance'+(r.j>1?"s":"")+' sous la MM50, écart '+pc(r.ecart)+'</div>'+evtChips(c)+'</div>'+
    '<div class="dr"><b>'+(k?np(k[0])+" "+d:"")+'</b><div>'+pill(r.p20,pc(r.p20))+'</div></div></li>';
}
function ligneHisto(x){
  var c=x.c,d=dev(c),e=x.etat==="stop"?'<span class="etat ko">'+ICS.ko+'Stop touché</span>':(x.etat==="objectif"?'<span class="etat ok">'+ICS.ok+'Objectif atteint</span>':'<span class="pill">En cours</span>');
  return '<li class="li"><div><a class="nom" style="font-size:15px" href="'+yahoo(c)+'" target="_blank" rel="noopener">'+esc(NOM(c))+'</a> <span class="tick">'+esc(TICK(c))+'</span><div class="meta">Clôture du signal '+np(x.k)+' '+d+', stop '+np(x.stop)+', objectif '+np(x.obj)+'</div></div>'+
    '<div class="dr"><b>'+np(x.now)+' '+d+'</b><div>'+pill(x.since,pc(x.since)+' depuis')+'</div><div style="margin-top:4px">'+e+'</div></div></li>';
}
function filtre(liste){
  var q=S.q.trim().toLowerCase();
  return liste.filter(function(x){
    var n=indice(ZONE(x.c));if(S.ind!=="Tous"&&(S.ind===AUTRES?ORDRE.indexOf(n)<3:n!==S.ind))return false;
    return !q||(NOM(x.c)+" "+TICK(x.c)+" "+x.c).toLowerCase().indexOf(q)>=0;
  });
}

/* vues */
function vueApercu(){
  var T=totaux(),st=statsTrades(),vide=!P.positions.length;
  var h='<div class="tete"><div><h1>Aperçu</h1><div class="sous">Clôture du '+esc(D.seance)+', page mise à jour le '+esc(D.maj)+'</div>'+(vide?"":etatLive())+'</div></div>';
  if(D.demo)h+='<div class="demo">Mode démo : cours fictifs, ne pas utiliser pour investir.</div>';
  h+='<div class="kpis">'+
    tuile("Valeur du portefeuille",vide?"—":eur(T.val),vide?"Aucune position":(T.day!=null?pc(T.day/(T.val-T.day||1)*100)+" ("+eurS(T.day)+") sur la séance":(LIVE.t?"Avec les cours actualisés":"Cours de la dernière clôture")),"")+
    tuile("Gain ou perte latent",vide?"—":eurS(T.latent),vide?"":pc(T.pct)+" sur "+eur(T.cost,0)+" investis",cl(T.latent))+
    tuile("Gain ou perte réalisé",st?eurS(st.total):"—",st?st.n+" trade"+(st.n>1?"s":"")+" clôturé"+(st.n>1?"s":""):"Aucun trade clôturé",st?cl(st.total):"")+
    tuile("Signaux du jour",D.signaux.length,D.repli.length+" action"+(D.repli.length>1?"s":"")+" en repli sous la MM50","")+'</div>';
  if(T.manquants)h+='<p class="aide" style="margin-top:10px">'+T.manquants+' position'+(T.manquants>1?"s":"")+' sans cours ou sans taux de change : non comptée'+(T.manquants>1?"s":"")+' dans les totaux.</p>';
  var al=T.ok.filter(function(r){return etatPos(r.p,r.v)});
  if(al.length){
    h+='<section><h2>À traiter</h2><ul class="liste">'+al.map(function(r){var e=etatPos(r.p,r.v);
      return '<li class="li"><div><b>'+esc(NOM(r.p.code))+'</b>'+FICHE(r.p.code)+'</div><div class="dr"><span class="etat '+e+'">'+ICS[e]+(e==="ko"?"Stop atteint":"Objectif atteint")+'</span></div></li>'}).join("")+'</ul></section>';
  }
  if(vide){
    h+='<section><div class="vide"><b>Ton portefeuille est vide</b>Ajoute une action que tu as achetée pour suivre son gain ou sa perte, son stop et son objectif.<br><button type="button" class="btn pri" data-act="ajout">Ajouter une position</button></div></section>';
  }
  h+='<section class="duo"><div><h2>Signaux du jour <span class="n">'+D.signaux.length+'</span></h2>';
  var sig=D.signaux.slice().sort(function(a,b){return b.ratio-a.ratio}).slice(0,5);
  h+=sig.length?'<ul class="liste">'+sig.map(function(s){var k=cours(s.c);return '<li class="li"><div><a class="nom" style="font-size:15px" href="'+yahoo(s.c)+'" target="_blank" rel="noopener">'+esc(NOM(s.c))+'</a>'+FICHE(s.c)+'<div class="meta">Stop −'+nf(s.risque,1)+' %, objectif +'+nf(s.gain,1)+' %</div>'+(k?jauge({stop:s.stop,obj:s.obj,prix:k[0],dv:dev(s.c),mini:true,aria:"Place du cours entre le stop et l'objectif"}):"")+'</div><div class="dr"><b>'+(k?nf(k[0])+" "+dev(s.c):"")+'</b><div>'+rr(s.ratio)+'</div></div></li>'}).join("")+'</ul><div class="actions"><button type="button" class="btn petit sec" data-act="aller" data-t="signaux">Voir tous les signaux</button></div>'
    :'<div class="vide">Aucun signal des règles officielles 2027 à la dernière séance.</div>';
  h+='</div><div><h2>Plus fortes hausses de la séance</h2>';
  var mx=Math.max.apply(null,D.top.map(function(x){return x.perf})),top=D.top.slice(0,6);
  h+=top.length?'<ul class="liste">'+top.map(function(x,i){return '<li class="li"><div><span class="rang">'+(i+1)+'</span><a class="nom" style="font-size:15px" href="'+yahoo(x.c)+'" target="_blank" rel="noopener">'+esc(NOM(x.c))+'</a>'+FICHE(x.c)+'<div class="barre-p" style="width:'+Math.max(6,x.perf/mx*100).toFixed(0)+'%"></div></div><div class="dr"><b>'+nf(x.cours)+" "+dev(x.c)+'</b><div>'+pill(x.perf,pc(x.perf))+'</div></div></li>'}).join("")+'</ul>':'<div class="vide">Classement indisponible.</div>';
  h+='</div></section>';
  if(st){
    var pts=cumul();
    h+='<section><h2>Résultat cumulé des trades</h2><div class="carte">'+chartCumul(pts)+'</div></section>';
  }
  return h+note();
}
function cumul(){
  var t=P.trades.slice().sort(function(a,b){return a.dateVente<b.dateVente?-1:(a.dateVente>b.dateVente?1:0)}),c=0;
  var pts=[{t:new Date(t[0].dateVente).getTime()-864e5,y:0,d:t[0].dateVente,lab:"départ"}];
  t.forEach(function(x){c+=x.pnl;pts.push({t:new Date(x.dateVente).getTime(),y:c,d:x.dateVente,lab:NOM(x.code)+" "+eurS(x.pnl)})});
  return pts;
}
function note(){return '<p class="note">Page mise à jour le '+esc(D.maj)+'. Outil d\'aide à l\'analyse, pas un conseil en investissement. Un signal indique que les règles sont remplies, pas que l\'achat est une bonne idée. Le passé ne préjuge pas de l\'avenir. L\'éligibilité au PEA est à vérifier auprès de ton courtier.</p>'}

function vueSignaux(){
  var h='<div class="tete"><div><h1>Signaux</h1><div class="sous">Clôture du '+esc(D.seance)+'. Conditions d\'achat des règles officielles 2027 : tendance haussière sur 6 mois et sur '+D.sem+' semaines, repli sous la MM50, puis doji Heikin Ashi.</div></div></div>';
  if(D.demo)h+='<div class="demo">Mode démo : cours fictifs, ne pas utiliser pour investir.</div>';
  h+='<div class="outils"><div class="seg" role="group" aria-label="Indice">'+["Tous"].concat(ORDRE.slice(0,3),AUTRES).map(function(n){return '<button type="button" data-act="ind" data-v="'+esc(n)+'" aria-pressed="'+(S.ind===n)+'">'+esc(n)+'</button>'}).join("")+'</div>'+
    '<input class="recherche" id="q" type="search" placeholder="Rechercher un nom ou un ticker" value="'+esc(S.q)+'" aria-label="Rechercher"></div>'+
    '<div class="outils"><label class="reglage" for="risque">Perte maximale acceptée par trade<input id="risque" type="number" min="1" step="any" inputmode="decimal" value="'+R.risque+'"> €</label></div><div id="listes"></div>';
  AFTER.push(function(){var ri=$("#risque");if(ri)ri.addEventListener("input",function(){var v=parseFloat(String(ri.value).replace(",","."));if(v>0){R.risque=v;sauverR();listes()}})});
  AFTER.push(listes);
  return h+note();
}
function listes(){
  var el=$("#listes");if(!el)return;
  var sig=filtre(D.signaux),rep=filtre(D.repli),h='<section><h2>Doji pendant le repli <span class="n">'+sig.length+'</span></h2>';
  h+='<p class="aide">Chaque carte montre le stop (0,5 % sous le plus bas du doji), l\'objectif (retour sur la MM50) et la place du cours entre les deux. Plus le cours est proche du stop, plus le rapport gain/risque est élevé. Classement par indice, puis par baisse sur 20 séances.</p>';
  if(!sig.length)h+='<div class="vide">Aucun signal pour ce filtre.</div>';
  groupes(sig.slice().sort(function(a,b){return a.p20-b.p20}),function(x){return x.c}).forEach(function(g){h+='<h3>'+g[0]+' <span class="n">'+g[1].length+'</span></h3><div class="grille">'+g[1].map(carteSignal).join("")+'</div>'});
  var hi=filtre(D.histo||[]);
  h+='</section><section><h2>Signaux des séances précédentes <span class="n">'+hi.length+'</span></h2><p class="aide">Les doji des 4 séances avant la dernière, et ce qui s\'est passé depuis. Stop et objectif sont ceux du jour du signal ; « Stop touché » veut dire que le plus bas d\'une séance suivante est passé sous le stop.</p>';
  if(!hi.length)h+='<div class="vide">Aucun signal lors des séances précédentes pour ce filtre.</div>';
  else{var dates=[];hi.forEach(function(x){if(dates.indexOf(x.d)<0)dates.push(x.d)});dates.sort().reverse();
    dates.forEach(function(dd){var g=hi.filter(function(x){return x.d===dd}).sort(function(a,b){return a.since-b.since});
      h+='<h3>'+fd(dd)+' <span class="n">'+g.length+'</span></h3><ul class="liste">'+g.map(ligneHisto).join("")+'</ul>'})}
  h+='</section><section><h2>En repli sous la MM50 <span class="n">'+rep.length+'</span></h2><p class="aide">Actions en repli sans signal à la dernière séance : pas de doji, ou pas de tendance haussière sur 6 mois.</p>';
  if(!rep.length)h+='<div class="vide">Aucune action en repli pour ce filtre.</div>';
  groupes(rep.slice().sort(function(a,b){return a.p20-b.p20}),function(x){return x.c}).forEach(function(g){h+='<h3>'+g[0]+' <span class="n">'+g[1].length+'</span></h3><ul class="liste">'+g[1].map(ligneRepli).join("")+'</ul>'});
  el.innerHTML=h+'</section>';
}

var eqP=function(p,x){var f=fxOf(p);return p.dev!=='€'&&f?eur(x/f):''};
function cartePos(r){
  var p=r.p,v=r.v,d=p.dev,e=v?etatPos(p,v):null,k=cours(p.code),h='<article class="pos'+(e==="ko"?" t-ko":v&&!v.noFx?(v.latent>0?" t-ok":v.latent<0?" t-ko":""):"")+'"><header><div class="id"><a class="nom" href="'+yahoo(p.code)+'" target="_blank" rel="noopener">'+esc(p.nom||NOM(p.code))+'</a><span class="tick">'+esc(p.tick||TICK(p.code))+'</span>'+PEA(p.code)+'</div>';
  if(v&&!v.noFx)h+='<div class="px"><b>'+eur(v.value)+'</b><small class="'+cl(v.latent)+'">'+eurS(v.latent)+" ("+pc(v.latentPct)+')</small></div>';
  else h+='<div class="px"><b>—</b><small>'+(v?"Taux de change manquant":"Cours à saisir")+'</small></div>';
  h+='</header>'+evtChips(p.code);
  if(e)h+='<div><span class="etat '+e+'">'+ICS[e]+(e==="ko"?"Stop atteint":"Objectif atteint")+(v.live?"":" à la clôture")+'</span></div>';
  if(v&&p.stop!=null&&p.obj!=null)h+=jauge({stop:p.stop,obj:p.obj,prix:v.nat,achat:p.pruNat,dv:d,aria:"Stop "+np(p.stop)+" "+d+", achat "+np(p.pruNat)+" "+d+", cours "+np(v.nat)+" "+d+", objectif "+np(p.obj)+" "+d});
  h+='<dl class="faits"><div><dt>Quantité</dt><dd>'+nf(p.qty,p.qty%1?2:0)+'</dd></div><div><dt>Prix de revient</dt><dd>'+eur(p.pru)+(d!=="€"?'<small>'+np(p.pruNat)+' '+d+'</small>':"")+'</dd></div>';
  if(v){
    h+='<div><dt>Cours'+(v.manuel?" saisi à la main":(v.live?" en direct ("+esc(v.date)+")":" à la clôture du "+esc(v.date)))+'</dt><dd>'+np(v.nat)+" "+d+(eqv(v.nat,d)?'<small>≈ '+eqv(v.nat,d)+'</small>':"")+'</dd></div>';
    h+='<div><dt>Sur la séance</dt><dd class="'+(v.dayPct!=null?cl(v.dayPct):"")+'">'+(v.dayPct!=null?pc(v.dayPct)+(v.day!=null&&!v.noFx?'<small>'+eurS(v.day)+'</small>':""):"—")+'</dd></div>';
  }
  if(p.stop!=null)h+='<div><dt>Stop</dt><dd>'+np(p.stop)+" "+d+(eqP(p,p.stop)?'<small>≈ '+eqP(p,p.stop)+'</small>':"")+(v?'<small>'+pc((p.stop/v.nat-1)*100)+' du cours</small>':"")+'</dd></div>';
  if(p.obj!=null)h+='<div><dt>Objectif</dt><dd>'+np(p.obj)+" "+d+(eqP(p,p.obj)?'<small>≈ '+eqP(p,p.obj)+'</small>':"")+(v?'<small>'+pc((p.obj/v.nat-1)*100)+' du cours</small>':"")+'</dd></div>';
  h+='</dl>'+(p.note?blocCom("Commentaire d'achat",p.note):"")+'<div class="actions" style="margin-top:2px"><button type="button" class="btn pri petit" data-act="vendre" data-id="'+p.id+'">Vendre</button><button type="button" class="btn petit" data-act="modifier" data-id="'+p.id+'">Modifier</button>'+btns(p.code)+'</div></article>';
  return h;
}
/* convertisseur euro-dollar : on tape dans une case, l'autre se remplit. La saisie est gardée si la page se redessine. */
var CONV={de:"e",v:"100"};
function lireConv(t){t=String(t).replace(/[\s€$]/g,"").replace(",",".");return /^(\d+\.?\d*|\.\d+)$/.test(t)?parseFloat(t):null}
function convAutre(){var v=lireConv(CONV.v);return v==null?"":nf(CONV.de==="e"?v*D.taux:v/D.taux)}
function convTaux(){return '1 € = '+nf(D.taux,4)+' $ · 1 $ = '+nf(1/D.taux,4)+' €. '+(LIVE.fx&&LIVE.gen?'Taux publié à '+hm(LIVE.gen):'Taux de la dernière clôture')+', hors frais de change de ton courtier.'}
function convertisseur(){
  var h='<section style="margin-top:20px"><h2>Convertisseur euro-dollar</h2><div class="carte">';
  if(!D.taux)return h+'<p class="aide" style="margin:0">Taux EUR/USD indisponible pour le moment.</p></div></section>';
  AFTER.push(function(){
    var e=$("#cv-e"),d=$("#cv-d");if(!e||!d)return;
    function lier(de,src,dst){src.addEventListener("input",function(){CONV.de=de;CONV.v=src.value;dst.value=convAutre();$("#cv-taux").textContent=convTaux()})}
    lier("e",e,d);lier("d",d,e);
  });
  function champ(k,lab){return '<div class="champ"><label for="cv-'+k+'">'+lab+'</label><input id="cv-'+k+'" type="text" inputmode="decimal" autocomplete="off" style="font-size:16px" value="'+esc(CONV.de===k?CONV.v:convAutre())+'"></div>'}
  return h+'<div class="champs" style="margin:0 0 12px;grid-template-columns:repeat(2,minmax(0,1fr))">'+champ("e","Euros (€)")+champ("d","Dollars ($)")+'</div><p class="aide" style="margin:0" id="cv-taux">'+convTaux()+'</p></div></section>';
}
function vuePortefeuille(){
  var T=totaux();
  var h='<div class="tete"><div><h1>Portefeuille</h1>'+etatLive()+'</div><div class="actions" style="margin:0"><button type="button" class="btn pri" data-act="ajout">Ajouter une position</button><button type="button" class="btn" data-act="live"'+(LIVE.busy?" disabled":"")+'>'+(LIVE.busy?"Actualisation…":"Actualiser les cours")+'</button><button type="button" class="btn" data-act="alertes">Alertes iPhone</button><button type="button" class="btn" data-act="export">Exporter ou importer</button></div></div>';
  h+='<div id="al-bandeau">'+bandeauAlertes()+'</div>'+bandeauSauv();
  if(!P.positions.length){
    h+='<div class="vide"><b>Aucune position pour l\'instant</b>Ajoute une action que tu as achetée : tu verras son gain ou sa perte, son stop et son objectif.<br><button type="button" class="btn pri" data-act="ajout">Ajouter une position</button></div>'+convertisseur();
  }else{
    h+='<div class="kpis">'+tuile("Investi",eur(T.cost,0),T.rows.length+" position"+(T.rows.length>1?"s":""),"")+tuile("Valeur",eur(T.val,0),(LIVE.t?"Avec les cours actualisés":"À la dernière clôture"),"")+
      tuile("Gain ou perte latent",eurS(T.latent,0),pc(T.pct),cl(T.latent))+tuile("Sur la séance",T.day!=null?eurS(T.day,0):"—",T.day!=null?pc(T.day/(T.val-T.day||1)*100):"",cl(T.day))+'</div>';
    if(T.manquants)h+='<p class="aide" style="margin-top:10px">'+T.manquants+' position'+(T.manquants>1?"s":"")+' sans cours ou sans taux : non comptée'+(T.manquants>1?"s":"")+' dans les totaux.</p>';
    if(T.ok.length>1)h+='<section style="margin-top:20px"><h2>Répartition</h2><div class="carte">'+repartition(T.ok)+'</div></section>';
    h+=convertisseur();
    var rows=T.rows.slice().sort(function(a,b){return (b.v&&b.v.value||0)-(a.v&&a.v.value||0)});
    h+='<section><h2>Positions <span class="n">'+rows.length+'</span></h2><div class="grille">'+rows.map(cartePos).join("")+'</div></section>';
  }
  return h+'<p class="note">Ton portefeuille est enregistré dans ce navigateur, sur cet appareil, et n\'est envoyé nulle part, sauf la liste des alertes iPhone si tu les actives (actions, stops et dates d\'achat). Pour le retrouver sur un autre appareil, utilise « Exporter ou importer ». Les valeurs en euros des actions cotées dans une autre monnaie utilisent le taux de change de la dernière clôture ou de la dernière actualisation : c\'est une estimation, ton courtier peut appliquer un autre taux.</p>';
}
/* objectif annuel 2027 : +1 % par mois (composé), suivi mois par mois. Données stockées dans P.obj27, donc exportées avec le portefeuille. */
var ANNEE=2027,TX=0.01,CIBLE_AN=Math.pow(1+TX,12)-1;
var MOIS=["Janvier","Février","Mars","Avril","Mai","Juin","Juillet","Août","Septembre","Octobre","Novembre","Décembre"];
var totRel=function(r){return (r.cto||0)+(r.pea||0)};
var netRel=function(r){return (r.ver||0)-(r.ret||0)};
function posMois(){var n=new Date(),y=n.getFullYear();return y<ANNEE?-1:(y>ANNEE?12:n.getMonth())}
function calcObj(){
  var o=P.obj27;if(!o||!o.depart)return null;
  var S0=totRel(o.depart),pos=posMois(),rows=[],prevV=S0,prevOk=true,T=S0,twr=1,nOk=0,dernier=null,chaine=true,twrC=1;
  for(var m=0;m<12;m++){
    var key=ANNEE+"-"+("0"+(m+1)).slice(-2),r=(o.releves||{})[key]||null,F=r?netRel(r):0;
    var Tp=T;T=T*(1+TX)+F;
    var row={m:m,key:key,rel:r,cible:T,debut:prevOk?prevV:null,fin:null,ret:null,etat:"avenir",ecart:null,cum:null,gainVise:TX*((prevOk?prevV:Tp)+F/2),gainReel:null};
    if(r){
      row.fin=totRel(r);row.ecart=row.fin-T;if(prevOk&&prevV>0)row.gainReel=row.fin-prevV-F;
      if(prevOk&&prevV>0){row.ret=(row.fin-prevV-F)/(prevV+F/2)*100;twr*=1+row.ret/100;nOk++;if(chaine){twrC*=1+row.ret/100;row.cum=(twrC-1)*100}}else chaine=false;
      row.etat=row.ret==null?"valeur":(row.ret>=TX*100-1e-9?"atteint":(m===pos?"encours":"manque"));
      prevV=row.fin;prevOk=true;dernier=row;
    }else{
      row.etat=m<pos?"arenseigner":(m===pos?"encours":"avenir");
      prevOk=false;chaine=false;
    }
    rows.push(row);
  }
  return {S0:S0,rows:rows,pos:pos,cumul:(twr-1)*100,nOk:nOk,dernier:dernier,cibleFin:rows[11].cible,
    cibleCumul:(Math.pow(1+TX,nOk)-1)*100};
}
var LIB={atteint:"Atteint",encours:"En cours",manque:"Non atteint",arenseigner:"À renseigner",avenir:"À venir",valeur:"Valeur saisie"};
function ligneMois(r,c){
  if(r.etat==="avenir"&&!r.rel)return '<div class="om avenir"><div class="om-t"><b>'+MOIS[r.m]+'</b><span class="badge-o avenir">À venir</span></div><div class="om-d"><div><span>Cible fin de mois</span><b>'+eur(r.cible,0)+'</b></div><div><span>Gain à réaliser</span><b>'+eurS(r.gainVise,0)+'</b></div></div></div>';
  var h='<div class="om '+r.etat+(r.m===c.pos?" cur":"")+'"><div class="om-t"><b>'+MOIS[r.m]+'</b><span class="badge-o '+r.etat+'">'+LIB[r.etat]+(r.etat==="atteint"?" ✓":"")+'</span></div>';
  var pct=r.ret==null?0:Math.max(0,Math.min(100,r.ret/(TX*100)*100));
  h+='<div class="om-g"><div class="barre-o" role="img" aria-label="'+esc(MOIS[r.m]+" : "+(r.ret==null?"pas de rendement calculé":nf(r.ret,2)+" % pour un objectif de 1 %"))+'"><i style="width:'+pct.toFixed(1)+'%"></i></div>'+
    '<div class="om-v '+(r.ret==null?"":cl(r.ret))+'">'+(r.ret==null?"—":pc(r.ret,2))+' <small>sur 1 %</small></div></div>';
  h+='<div class="om-d"><div><span>Cible fin de mois</span><b>'+eur(r.cible,0)+'</b></div><div><span>Gain à réaliser</span><b>'+eurS(r.gainVise,0)+'</b>'+(r.gainReel!=null?'<small class="'+cl(r.gainReel)+'">réalisé '+eurS(r.gainReel,0)+'</small>':'')+'</div><div><span>Valeur relevée</span><b>'+(r.fin!=null?eur(r.fin,0):"—")+'</b>'+(r.ecart!=null?'<small class="'+cl(r.ecart)+'">'+eurS(r.ecart,0)+' vs cible</small>':'')+'</div></div>';
  var rel=r.rel;
  h+='<div class="om-a"><button type="button" class="btn petit'+(rel?"":" pri")+'" data-act="releve" data-m="'+r.key+'">'+(rel?"Modifier":"Saisir le relevé")+'</button>'+
    (rel?'<small>CTO '+eur(rel.cto||0,0)+' · PEA '+eur(rel.pea||0,0)+(netRel(rel)?' · versements '+eurS(netRel(rel),0):'')+'</small>':'')+'</div></div>';
  return h;
}
function chartObj(c){
  var id="g"+(++gid),W=chartW(),H=220,L=58,R=14,T=14,B=30;
  var cible=[{x:0,y:c.S0,l:"Départ"}],reel=[{x:0,y:c.S0,l:"Départ"}];
  c.rows.forEach(function(r){cible.push({x:r.m+1,y:r.cible,l:MOIS[r.m]});if(r.fin!=null)reel.push({x:r.m+1,y:r.fin,l:MOIS[r.m]})});
  var vals=cible.concat(reel).map(function(p){return p.y}),lo=Math.min.apply(null,vals),hi=Math.max.apply(null,vals),pad=(hi-lo)*.12||hi*.02||1;lo-=pad;hi+=pad;
  var X=function(x){return L+x/12*(W-L-R)},Y=function(v){return T+(hi-v)/(hi-lo)*(H-T-B)};
  var s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Valeur du portefeuille comparée à la trajectoire cible de 1 % par mois">';
  ticks(lo,hi,4).forEach(function(v){s+='<line class="grid" x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(v).toFixed(1)+'" y2="'+Y(v).toFixed(1)+'"/><text x="'+(L-8)+'" y="'+(Y(v)+4).toFixed(1)+'" text-anchor="end">'+nf(v,0)+'</text>'});
  var ini=["J","F","M","A","M","J","J","A","S","O","N","D"];
  for(var m=1;m<=12;m++)s+='<text x="'+X(m).toFixed(1)+'" y="'+(H-10)+'" text-anchor="middle">'+ini[m-1]+'</text>';
  s+='<path class="ligne-c" d="'+cible.map(function(p,i){return (i?"L":"M")+X(p.x).toFixed(1)+","+Y(p.y).toFixed(1)}).join("")+'"/>';
  if(reel.length>1)s+='<path class="ligne-g" d="'+reel.map(function(p,i){return (i?"L":"M")+X(p.x).toFixed(1)+","+Y(p.y).toFixed(1)}).join("")+'"/>';
  reel.forEach(function(p){s+='<circle class="pt" r="4.5" cx="'+X(p.x).toFixed(1)+'" cy="'+Y(p.y).toFixed(1)+'" data-tip="'+esc(p.l+" : "+eur(p.y,0))+'"/>'});
  cible.forEach(function(p){s+='<circle class="pt-c" r="9" cx="'+X(p.x).toFixed(1)+'" cy="'+Y(p.y).toFixed(1)+'" data-tip="'+esc(p.l+" · cible "+eur(p.y,0))+'"/>'});
  s+='</svg>';
  AFTER.push(function(){var g=$("#"+id);if(!g)return;
    function mv(e){var el=e.target.closest("[data-tip]");if(el)showTip(e,el.getAttribute("data-tip"));else hideTip()}
    g.addEventListener("pointermove",mv);g.addEventListener("pointerdown",mv);g.addEventListener("pointerleave",hideTip)});
  return '<div class="graph" id="'+id+'">'+s+'</div><div class="legende-o"><span><i class="l-r"></i>Valeur relevée</span><span><i class="l-c"></i>Trajectoire cible (+1 % par mois)</span></div>';
}
/* sauvegarde : avertissement si aucune copie récente du portefeuille */
var SAUV="sauvegarde_ha";
function lireSauv(){try{var o=JSON.parse(localStorage.getItem(SAUV));return o&&o.t?o:null}catch(e){return null}}
function noterSauv(){try{localStorage.setItem(SAUV,JSON.stringify({t:Date.now()}))}catch(e){}}
function donneesPresentes(){return P.positions.length>0||P.trades.length>0||!!(P.obj27&&P.obj27.depart)}
function bandeauSauv(){
  if(!donneesPresentes())return "";
  var s=lireSauv(),age=s?Math.floor((Date.now()-s.t)/864e5):null;
  if(s&&age<=30)return "";
  return '<div class="alerte-s" role="status"><span>'+(s?"Ta dernière sauvegarde date de "+age+" jours.":"Tu n'as pas encore de sauvegarde.")+' Ces données ne sont que dans ce navigateur : vider les données du site les efface.</span><button type="button" class="btn petit pri" data-act="telecharger">Télécharger la sauvegarde</button></div>';
}
function telecharger(){
  try{
    var blob=new Blob([JSON.stringify(P)],{type:"application/json"}),a=document.createElement("a");
    a.href=URL.createObjectURL(blob);a.download="sauvegarde-bourse-"+today()+".json";document.body.appendChild(a);a.click();
    setTimeout(function(){URL.revokeObjectURL(a.href);a.remove()},2000);
    noterSauv();render();
  }catch(e){formIO()}
}
function ligneSauv(){var s=lireSauv();return '<p class="aide" style="margin:12px 0 0">'+(s?"Dernière sauvegarde : le "+new Date(s.t).toLocaleDateString("fr-FR")+".":"Aucune sauvegarde enregistrée sur cet appareil.")+' <button type="button" class="lien" data-act="telecharger">Télécharger une sauvegarde</button></p>'}

/* rythme requis et projection */
function blocRythme(c){
  var d=c.dernier;if(!d||!c.nOk)return "";
  var reste=11-d.m,cum=1+c.cumul/100,moy=(Math.pow(cum,1/c.nOk)-1)*100,h='<section><h2>Rythme et projection</h2><div class="kpis">';
  if(reste>0){
    var req=(Math.pow((1+CIBLE_AN)/cum,1/reste)-1)*100,proj=d.fin*Math.pow(1+moy/100,reste),ecart=proj-c.cibleFin;
    h+=tuile("Rythme moyen jusqu'ici",pc(moy,2),"par mois, sur "+c.nOk+" mois (objectif +1 %)",cl(moy-TX*100))+
      tuile("Rythme requis",pc(req,2),"par mois, sur les "+reste+" mois restants, pour atteindre +"+nf(CIBLE_AN*100,2)+" %",req<=TX*100+1e-9?"gain":"perte")+
      tuile("Projection fin "+ANNEE,eur(proj,0),"à ton rythme moyen, "+eurS(ecart,0)+" vs objectif",cl(ecart));
  }else{
    h+=tuile("Résultat de l'année",pc(c.cumul,2),"objectif +"+nf(CIBLE_AN*100,2)+" %",cl(c.cumul-CIBLE_AN*100))+tuile("Valeur finale",eur(d.fin,0),eurS(d.fin-c.cibleFin,0)+" vs cible",cl(d.fin-c.cibleFin));
  }
  h+='</div>'+(c.nOk<3?'<p class="aide" style="margin:8px 0 0">Seulement '+c.nOk+' mois de recul : la projection est très fragile.</p>':'')+
    '<p class="aide" style="margin:8px 0 0">La projection reconduit ton rythme moyen sur les mois restants, sans nouveau versement. Ce n\'est pas une prévision.</p></section>';
  return h;
}

/* comparaison avec un indice */
function serieComp(c,sym){
  var I=(D.indices||{})[sym];if(!I||!I.base)return null;
  var pf=[{x:0,y:0}],ix=[{x:0,y:0}],cb=[{x:0,y:0}],last=null;
  c.rows.forEach(function(r){
    cb.push({x:r.m+1,y:(Math.pow(1+TX,r.m+1)-1)*100});
    if(r.cum!=null&&I.mois[r.key]){pf.push({x:r.m+1,y:r.cum});ix.push({x:r.m+1,y:(I.mois[r.key]/I.base-1)*100});last=r}
  });
  return pf.length>1?{pf:pf,ix:ix,cb:cb,nom:I.nom,date:I.date,last:last}:null;
}
function chartComp(sr){
  var id="g"+(++gid),W=chartW(),H=220,L=50,R=14,T=14,B=30,all=sr.pf.concat(sr.ix,sr.cb).map(function(p){return p.y});
  var lo=Math.min(0,Math.min.apply(null,all)),hi=Math.max(0,Math.max.apply(null,all)),pad=(hi-lo)*.12||1;if(lo<0)lo-=pad;hi+=pad;
  var X=function(x){return L+x/12*(W-L-R)},Y=function(v){return T+(hi-v)/(hi-lo)*(H-T-B)};
  var tr=function(a,cls){return '<path class="'+cls+'" d="'+a.map(function(p,i){return (i?"L":"M")+X(p.x).toFixed(1)+","+Y(p.y).toFixed(1)}).join("")+'"/>'};
  var s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Rendement cumulé du portefeuille comparé à '+esc(sr.nom)+' et à la cible">';
  ticks(lo,hi,4).forEach(function(v){s+='<line class="'+(v===0?"base":"grid")+'" x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(v).toFixed(1)+'" y2="'+Y(v).toFixed(1)+'"/><text x="'+(L-8)+'" y="'+(Y(v)+4).toFixed(1)+'" text-anchor="end">'+nf(v,0)+' %</text>'});
  var ini=["J","F","M","A","M","J","J","A","S","O","N","D"];for(var m=1;m<=12;m++)s+='<text x="'+X(m).toFixed(1)+'" y="'+(H-10)+'" text-anchor="middle">'+ini[m-1]+'</text>';
  s+=tr(sr.cb,"ligne-c")+tr(sr.ix,"ligne-i")+tr(sr.pf,"ligne-g");
  sr.pf.slice(1).forEach(function(p,i){var q=sr.ix[i+1];
    s+='<circle class="pt" r="4.5" cx="'+X(p.x).toFixed(1)+'" cy="'+Y(p.y).toFixed(1)+'" data-tip="'+esc(MOIS[p.x-1]+" · portefeuille "+pc(p.y,2))+'"/>'+
       '<circle class="pt-i" r="4" cx="'+X(q.x).toFixed(1)+'" cy="'+Y(q.y).toFixed(1)+'" data-tip="'+esc(MOIS[q.x-1]+" · "+sr.nom+" "+pc(q.y,2))+'"/>'});
  s+='</svg>';
  AFTER.push(function(){var g=$("#"+id);if(!g)return;function mv(e){var el=e.target.closest("[data-tip]");if(el)showTip(e,el.getAttribute("data-tip"));else hideTip()}
    g.addEventListener("pointermove",mv);g.addEventListener("pointerdown",mv);g.addEventListener("pointerleave",hideTip)});
  return '<div class="graph" id="'+id+'">'+s+'</div><div class="legende-o"><span><i class="l-r"></i>Portefeuille (hors versements)</span><span><i class="l-i"></i>'+esc(sr.nom)+'</span><span><i class="l-c"></i>Cible +1 % par mois</span></div>';
}
function blocIndice(c){
  var ids=Object.keys(D.indices||{}),h='<section><h2>Comparaison avec un indice</h2>';
  if(!ids.length)return h+'<div class="carte"><p class="aide" style="margin:0">Les indices ne sont pas disponibles dans cette mise à jour de la page. Relance le tableau de bord dans GitHub pour les charger.</p></div></section>';
  if(ids.indexOf(S.idx)<0)S.idx=ids[0];
  h+='<div class="outils"><div class="seg" role="group" aria-label="Indice de comparaison">'+ids.map(function(k){return '<button type="button" data-act="idx" data-v="'+esc(k)+'" aria-pressed="'+(S.idx===k)+'">'+esc(D.indices[k].nom)+'</button>'}).join("")+'</div></div>';
  var sr=serieComp(c,S.idx);
  if(!sr)return h+'<div class="carte"><p class="aide" style="margin:0">La comparaison apparaîtra dès que tes relevés de janvier (et des mois suivants, sans trou) et les clôtures de l\'indice seront disponibles.</p></div></section>';
  var a=sr.pf[sr.pf.length-1].y,b=sr.ix[sr.ix.length-1].y,e=a-b;
  h+='<div class="carte">'+chartComp(sr)+'<p class="verdict-i">À fin '+MOIS[sr.last.m].toLowerCase()+' : portefeuille <b class="'+cl(a)+'">'+pc(a,2)+'</b>, '+esc(sr.nom)+' <b class="'+cl(b)+'">'+pc(b,2)+'</b>, soit <b class="'+cl(e)+'">'+(e>=0?"+":"−")+nf(Math.abs(e),2)+' point'+(Math.abs(e)>=2?"s":"")+'</b> '+(e>=0?"au-dessus":"en dessous")+' de l\'indice.</p></div>'+
    '<p class="aide" style="margin:8px 0 0">Indice en monnaie locale et sans dividendes (dollars pour le S&amp;P 500 et le Nasdaq), alors que ton portefeuille est en euros : la comparaison est indicative. Clôtures de l\'indice jusqu\'au '+esc(sr.date)+'.</p>';
  return h+'</section>';
}
function vueObjectif(){
  var c=calcObj(),h='';
  if(!c){
    h+='<section><div class="carte intro-o"><h2>Objectif '+ANNEE+' : +1 % par mois</h2>'+
      '<p>Gagner 1 % chaque mois, cumulé, donne <b>+'+nf(CIBLE_AN*100,2)+' % sur l\'année</b> (et non 12 %), puisque chaque mois s\'ajoute au précédent. Pour 20 000 €, cela fait '+eur(20000*(1+CIBLE_AN),0)+' à la fin de l\'année.</p>'+
      '<p>Pour suivre cet objectif, saisis la valeur de ton portefeuille au <b>1er janvier '+ANNEE+'</b> (ou à la clôture du 31 décembre) sur Trade Republic (CTO) et sur Bourse Direct (PEA). Chaque mois, tu relèveras ensuite les mêmes valeurs.</p>'+
      '<button type="button" class="btn pri" data-act="obj-depart">Saisir mon point de départ</button></div></section>';
    return h;
  }
  var d=c.dernier,tot=d?d.fin:c.S0;
  h+='<div class="kpis">'+tuile("Point de départ",eur(c.S0,0),"CTO "+eur(P.obj27.depart.cto||0,0)+" · PEA "+eur(P.obj27.depart.pea||0,0),"")+
    tuile("Objectif fin "+ANNEE,eur(c.S0*(1+CIBLE_AN),0),"+"+nf(CIBLE_AN*100,2)+" % ("+eurS(c.S0*CIBLE_AN,0)+"), hors versements","")+
    tuile("Dernière valeur relevée",d?eur(tot,0):"—",d?MOIS[d.m]+" · "+eurS(d.ecart,0)+" vs cible":"Aucun relevé","")+
    tuile("Progression cumulée",d&&c.nOk?pc(c.cumul,2):"—",d&&c.nOk?"objectif à ce stade : +"+nf(c.cibleCumul,2)+" %":"sur "+nf(CIBLE_AN*100,2)+" % visés",d&&c.nOk?cl(c.cumul):"")+'</div>';
  var pct=Math.max(0,Math.min(100,c.cumul/(CIBLE_AN*100)*100));
  h+='<section><h2>Avancement de l\'année</h2><div class="carte"><div class="barre-an" role="img" aria-label="Progression de l\'année : '+nf(c.cumul,2)+' % sur '+nf(CIBLE_AN*100,2)+' % visés"><i style="width:'+pct.toFixed(1)+'%"></i>';
  for(var k=1;k<=12;k++)h+='<u style="left:'+((Math.pow(1+TX,k)-1)/CIBLE_AN*100).toFixed(2)+'%"></u>';
  h+='</div><div class="barre-an-l"><span>0 %</span><span><b class="'+cl(c.cumul)+'">'+(c.nOk?pc(c.cumul,2):"—")+'</b> réalisé sur '+nf(CIBLE_AN*100,2)+' % visés ('+nf(pct,0)+' %)</span></div>'+
    '<p class="aide" style="margin:10px 0 0">Les 12 repères sont les cibles de fin de chaque mois. Le rendement du mois tient compte de tes versements et retraits : un dépôt ne compte pas comme un gain.</p></div></section>';
  if(c.pos===-1)h+='<div class="demo" style="background:var(--accent-soft);color:var(--ink);border-color:var(--line)">L\'objectif démarre le 1er janvier '+ANNEE+'. Tu peux déjà saisir ton point de départ.</div>';
  h+=blocRythme(c);
  h+='<section><h2>Valeur et trajectoire cible</h2><div class="carte">'+chartObj(c)+'</div></section>';
  h+=blocIndice(c);
  h+='<section><h2>Mois par mois <span class="n">objectif : +1 % chaque mois</span></h2><div class="mois-liste">'+c.rows.map(function(r){return ligneMois(r,c)}).join("")+'</div></section>';
  h+='<div class="actions" style="margin-top:14px"><button type="button" class="btn" data-act="obj-depart">Modifier le point de départ</button></div>'+ligneSauv();
  return h;
}
function formDepart(){
  var o=P.obj27&&P.obj27.depart||{};
  ouvrir('<h2>Point de départ au 1er janvier '+ANNEE+'</h2><p class="aide" style="margin:0">Indique la valeur totale de chaque compte en euros, liquidités comprises, telle que ton courtier l\'affiche au 1er janvier (ou à la clôture du 31 décembre).</p>'+
    '<form id="fd" novalidate><div class="champs"><div class="champ"><label for="d-cto">Trade Republic (CTO), en €</label><input id="d-cto" type="number" step="any" min="0" inputmode="decimal" value="'+(o.cto!=null?o.cto:"")+'"></div>'+
    '<div class="champ"><label for="d-pea">Bourse Direct (PEA), en €</label><input id="d-pea" type="number" step="any" min="0" inputmode="decimal" value="'+(o.pea!=null?o.pea:"")+'"></div></div>'+
    '<div class="recap" id="d-recap" aria-live="polite"></div><p class="erreur" id="d-err" role="alert"></p><div class="pied"><button type="button" class="btn" data-act="fermer">Annuler</button><button type="submit" class="btn pri">Enregistrer</button></div></form>',function(){
    function maj(){var a=num("#d-cto")||0,b=num("#d-pea")||0,t=a+b;$("#d-recap").innerHTML=t>0?'Total <b>'+eur(t,0)+'</b> · objectif fin '+ANNEE+' : <b>'+eur(t*(1+CIBLE_AN),0)+'</b> (+'+nf(CIBLE_AN*100,2)+' %), soit environ '+eur(t*TX,0)+' à gagner le premier mois.':""}
    $("#d-cto").addEventListener("input",maj);$("#d-pea").addEventListener("input",maj);maj();
    $("#fd").addEventListener("submit",function(ev){ev.preventDefault();
      var a=num("#d-cto")||0,b=num("#d-pea")||0;
      if(a<0||b<0||!(a+b>0))return void($("#d-err").textContent="Entre au moins une valeur positive.");
      P.obj27=P.obj27||{releves:{}};P.obj27.releves=P.obj27.releves||{};P.obj27.depart={cto:a,pea:b};
      var ok=sauver();fermer();if(!ok)alert("Impossible d'enregistrer sur cet appareil (navigation privée ?).");render();
    });
  });
}
function formReleve(key){
  var c=calcObj();if(!c)return;
  var m=parseInt(key.slice(5),10)-1,r=(P.obj27.releves||{})[key]||{},row=c.rows[m];
  ouvrir('<h2>Relevé de '+MOIS[m].toLowerCase()+' '+ANNEE+'</h2><p class="aide" style="margin:0">Valeur de chaque compte en euros, liquidités comprises. Tu peux la mettre à jour en cours de mois ; le chiffre du dernier jour du mois fait foi.</p>'+
    '<form id="fr" novalidate><div class="champs"><div class="champ"><label for="r-cto">Trade Republic (CTO), en €</label><input id="r-cto" type="number" step="any" min="0" inputmode="decimal" value="'+(r.cto!=null?r.cto:"")+'"></div>'+
    '<div class="champ"><label for="r-pea">Bourse Direct (PEA), en €</label><input id="r-pea" type="number" step="any" min="0" inputmode="decimal" value="'+(r.pea!=null?r.pea:"")+'"></div>'+
    '<div class="champ"><label for="r-ver">Versements du mois, en € (facultatif)</label><input id="r-ver" type="number" step="any" min="0" inputmode="decimal" value="'+(r.ver?r.ver:"")+'"><small>Argent ajouté sur les comptes.</small></div>'+
    '<div class="champ"><label for="r-ret">Retraits du mois, en € (facultatif)</label><input id="r-ret" type="number" step="any" min="0" inputmode="decimal" value="'+(r.ret?r.ret:"")+'"><small>Argent retiré des comptes.</small></div></div>'+
    '<div class="recap" id="r-recap" aria-live="polite"></div><p class="erreur" id="r-err" role="alert"></p><div class="pied">'+(r.cto!=null||r.pea!=null?'<button type="button" class="btn" data-act="releve-suppr" data-m="'+key+'">Supprimer</button>':"")+
    '<button type="button" class="btn" data-act="fermer">Annuler</button><button type="submit" class="btn pri">Enregistrer</button></div></form>',function(){
    function calc(){
      var a=num("#r-cto")||0,b=num("#r-pea")||0,F=(num("#r-ver")||0)-(num("#r-ret")||0),fin=a+b,deb=row.debut,out=null;
      if(fin>0&&deb>0){var ret=(fin-deb-F)/(deb+F/2)*100;out='Rendement du mois : <b class="'+cl(ret)+'">'+pc(ret,2)+'</b> pour un objectif de +1 % · gain de <b class="'+cl(fin-deb-F)+'">'+eurS(fin-deb-F,0)+'</b> pour '+eur(TX*(deb+F/2),0)+' visés · valeur de départ du mois '+eur(deb,0)+', cible de fin de mois '+eur((m?c.rows[m-1].cible:c.S0)*(1+TX)+F,0)+'.'}
      else if(fin>0)out='Le rendement de ce mois sera calculé quand le mois précédent aura son relevé.';
      $("#r-recap").innerHTML=out||"";
    }
    ["#r-cto","#r-pea","#r-ver","#r-ret"].forEach(function(s){$(s).addEventListener("input",calc)});calc();
    $("#fr").addEventListener("submit",function(ev){ev.preventDefault();
      var a=num("#r-cto"),b=num("#r-pea"),v=num("#r-ver")||0,t=num("#r-ret")||0,er=$("#r-err");
      if(a==null&&b==null)return void(er.textContent="Entre la valeur d'au moins un compte.");
      if((a||0)<0||(b||0)<0||v<0||t<0)return void(er.textContent="Les montants doivent être positifs.");
      if(!((a||0)+(b||0)>0))return void(er.textContent="La valeur totale doit être supérieure à 0.");
      P.obj27.releves=P.obj27.releves||{};P.obj27.releves[key]={cto:a||0,pea:b||0,ver:v,ret:t};
      var ok=sauver();fermer();if(!ok)alert("Impossible d'enregistrer sur cet appareil (navigation privée ?).");render();
    });
  });
}
/* commentaires d'achat (p.note, x.noteAchat) et de vente (x.noteVente) : enregistrés avec le portefeuille, donc inclus dans la sauvegarde */
function champCom(id,lab,val,ph){return '<div class="champ large"><label for="'+id+'">'+lab+'</label><textarea class="com-t" id="'+id+'" rows="3" placeholder="'+esc(ph)+'">'+esc(val||"")+'</textarea></div>'}
var lireCom=function(id){return String(($(id)||{}).value||"").trim()};
var PH_ACHAT="Pourquoi tu achètes, ce que tu attends…",PH_VENTE="Pourquoi tu vends, ce que tu retiens…";
function blocCom(titre,txt){return '<div class="com'+(txt?"":" vide-c")+'"><b>'+esc(titre)+'</b>'+(txt?esc(txt):"Pas de commentaire")+'</div>'}
function carteCom(o){
  var x=o.x,t=o.t,h='<article class="pos"><header><div class="id"><span class="nom">'+esc(x.nom||NOM(x.code))+'</span><span class="tick">'+esc(x.tick||TICK(x.code))+'</span></div>'+
    (t?'<div class="px"><b class="'+cl(x.pnl)+'">'+eurS(x.pnl)+'</b><small class="'+cl(x.pnl)+'">'+pc(x.pnlPct)+'</small></div>':'<div class="px"><small>Position ouverte</small></div>')+'</header>';
  h+=blocCom("Achat du "+fd(t?x.dateAchat:x.date),t?x.noteAchat:x.note);
  if(t)h+=blocCom("Vente du "+fd(x.dateVente),x.noteVente);
  return h+'<div class="actions" style="margin-top:2px"><button type="button" class="btn petit" data-act="commenter" data-id="'+x.id+'">Modifier les commentaires</button></div></article>';
}
function vueCommentaires(){
  var l=P.positions.map(function(x){return {x:x,t:false,d:x.date||""}}).concat(P.trades.map(function(x){return {x:x,t:true,d:x.dateVente||""}}));
  if(!l.length)return '<div class="vide"><b>Aucun commentaire</b>Quand tu ajoutes une position ou que tu la vends, tu peux écrire un commentaire. Tu les retrouves tous ici.<br><button type="button" class="btn pri" data-act="aller" data-t="portefeuille">Aller au portefeuille</button></div>';
  l.sort(function(a,b){return a.d<b.d?1:(a.d>b.d?-1:0)});
  return '<section><h2>Historique des commentaires <span class="n">'+l.length+'</span></h2><p class="aide">Du plus récent au plus ancien, à la date de vente, ou d\'achat si la position est encore ouverte.</p><div class="grille">'+l.map(carteCom).join("")+'</div></section>'+ligneSauv();
}
function formCom(id){
  var t=P.trades.filter(function(x){return x.id===id})[0],p=t?null:P.positions.filter(function(x){return x.id===id})[0],x=t||p;if(!x)return;
  ouvrir('<h2>Commentaires : '+esc(x.nom||NOM(x.code))+'</h2><form id="fc" novalidate><div class="champs">'+
    champCom("c-achat","Achat du "+fd(t?x.dateAchat:x.date),t?x.noteAchat:x.note,PH_ACHAT)+(t?champCom("c-vente","Vente du "+fd(x.dateVente),x.noteVente,PH_VENTE):"")+
    '</div><div class="pied"><button type="button" class="btn" data-act="fermer">Annuler</button><button type="submit" class="btn pri">Enregistrer</button></div></form>',function(){
    $("#fc").addEventListener("submit",function(ev){ev.preventDefault();
      if(t){t.noteAchat=lireCom("#c-achat");t.noteVente=lireCom("#c-vente")}else p.note=lireCom("#c-achat");
      var ok=sauver();fermer();if(!ok)alert("Impossible d'enregistrer sur cet appareil (navigation privée ?).");render();
    });
  });
}
function vuePerformance(){
  var st=statsTrades(),T=totaux();
  var h='<div class="tete"><div><h1>Performance</h1><div class="sous">'+(S.perf==="trades"?"Résultat des trades clôturés, frais inclus.":S.perf==="commentaires"?"Tes commentaires d'achat et de vente.":"Objectif annuel de +1 % par mois, suivi mois par mois.")+'</div></div></div>'+
    '<div class="outils"><div class="seg" role="group" aria-label="Affichage">'+[["objectif","Objectif "+ANNEE],["trades","Trades clôturés"],["commentaires","Commentaires"]].map(function(x){return '<button type="button" data-act="perf" data-v="'+x[0]+'" aria-pressed="'+(S.perf===x[0])+'">'+x[1]+'</button>'}).join("")+'</div></div>';
  if(S.perf==="commentaires")return h+bandeauSauv()+vueCommentaires()+note();
  if(S.perf!=="trades")return h+bandeauSauv()+vueObjectif()+note();
  if(!st){
    return h+'<div class="vide"><b>Aucun trade clôturé</b>Quand tu vends une position, son résultat apparaît ici : gain cumulé, taux de réussite, journal des trades.<br><button type="button" class="btn pri" data-act="aller" data-t="portefeuille">Aller au portefeuille</button></div>'+note();
  }
  var tot=st.total+(T.ok.length?T.latent:0);
  h+='<div class="kpis">'+tuile("Résultat réalisé",eurS(st.total),st.n+" trade"+(st.n>1?"s":""),cl(st.total))+
    tuile("Taux de réussite",nf(st.taux,0)+" %",st.w+" gagnant"+(st.w>1?"s":"")+" sur "+st.n,"")+
    tuile("Gain moyen",st.moyG!=null?eurS(st.moyG):"—","par trade gagnant","gain")+
    tuile("Perte moyenne",st.moyP!=null?eurS(st.moyP):"—","par trade perdant",st.moyP!=null?"perte":"")+'</div>';
  h+='<div class="kpis" style="margin-top:10px">'+tuile("Gain pour 1 € perdu",st.pf!=null?nf(st.pf,2):"—","somme des gains ÷ somme des pertes","")+
    tuile("Résultat moyen par trade",eurS(st.esp),"espérance observée",cl(st.esp))+
    tuile("Durée moyenne",nf(st.duree,1)+" j","entre l'achat et la vente","")+
    tuile("Réalisé + latent",eurS(tot,0),T.ok.length?"avec les positions ouvertes":"aucune position ouverte",cl(tot))+'</div>';
  var pts=cumul();
  h+='<section><h2>Résultat cumulé</h2><div class="carte">'+chartCumul(pts)+'</div></section>';
  h+='<section><h2>Résultat de chaque trade</h2><div class="carte">'+chartBarres(P.trades.slice().sort(function(a,b){return a.dateVente<b.dateVente?-1:1}))+'</div>'+(P.trades.length>40?'<p class="aide" style="margin-top:8px">Les 40 derniers trades sont affichés.</p>':"")+'</section>';
  var t=P.trades.slice().sort(function(a,b){return a.dateVente<b.dateVente?1:-1});
  h+='<section><h2>Journal des trades <span class="n">'+t.length+'</span></h2><div class="tw"><table><tr><th>Vente</th><th>Action</th><th>Qté</th><th>Achat</th><th>Vente</th><th>Résultat</th><th>%</th><th>Durée</th><th></th></tr>'+
    t.map(function(x){var j=Math.max(0,Math.round((new Date(x.dateVente)-new Date(x.dateAchat))/864e5));
      return '<tr><td>'+fd(x.dateVente)+'</td><td>'+esc(x.nom||NOM(x.code))+' <span class="tick">'+esc(x.tick||TICK(x.code))+'</span></td><td>'+nf(x.qty,x.qty%1?2:0)+'</td><td>'+eur(x.pru)+'</td><td>'+eur(x.vente)+'</td><td class="'+cl(x.pnl)+'"><b>'+eurS(x.pnl)+'</b></td><td class="'+cl(x.pnl)+'">'+pc(x.pnlPct)+'</td><td>'+j+' j</td><td><button type="button" class="btn petit danger" data-act="suppr-trade" data-id="'+x.id+'" aria-label="Supprimer ce trade">Supprimer</button></td></tr>'}).join("")+'</table></div></section>';
  return h+note();
}

/* simulateur : portefeuille fictif qui applique la méthode, comparé au tien */
var RAISON_MOTIF={stop:"stop touché",objectif:"objectif atteint","durée":"durée maximale",signal:"signal de vente"};
function paliersTxt(Sm,K){
  var p=Sm?Sm.params.paliers:[[0.5,.05],[1,.08],[1.5,.12],[2,.17],[3,.23],[4,.33],[null,.45]],prev=null;
  return p.map(function(x){var t=prev==null?"moins de "+nf(x[0],1):(x[0]==null?nf(prev,1)+" et plus":"de "+nf(prev,1)+" à "+nf(x[0],1));prev=x[0];
    return t+" : "+nf(x[1]*100,0)+" % du capital"+(K?" (≈ "+eur(x[1]*K,0)+")":"")}).join(" ; ");
}
function SIM(){return S.sv==="essai"?D.essai:D.sim}
function ESS(){return S.sv==="essai"}
function capEssai(){try{return +localStorage.getItem("essai_cap_ha")||null}catch(e){return null}}
function simK(){return ESS()?(simCapital()||capEssai()):simCapital()}
function simCapital(){var o=P.obj27;return o&&o.depart?totRel(o.depart):null}
function libMois(k){var a=k.split("-");return MOIS[+a[1]-1]+" "+a[0]}
function dEur(c,x,f){return c.endsWith(".PA")?x:x/f}
function pxSim(c,x,f){return nf(x)+" "+dev(c)+(dev(c)==="$"&&f?' <small>≈ '+eur(x/f)+'</small>':"")}
function moyenne(a){return a.length?sum(a)/a.length:null}
function statsLigne(n,w,m){return n?n+" trade"+(n>1?"s":"")+" clos, "+w+" gagnant"+(w>1?"s":"")+(m!=null?", moyenne "+pc(m,1):""):"aucun trade clos"}
function simMois(m){
  var Sm=SIM(),ts=Sm.trades.filter(function(t){return t.ds.slice(0,7)===m});
  return {ts:ts,n:ts.length,w:ts.filter(function(t){return t.pct>0}).length,moy:moyenne(ts.map(function(t){return t.pct})),eur:sum(ts.map(function(t){return t.eur}))};
}
function moiTrades(m){
  var ts=P.trades.filter(function(x){return (x.dateVente||"").slice(0,7)===m});
  var pp=ts.filter(function(x){return x.pnlPct!=null});
  return {ts:ts,n:ts.length,w:ts.filter(function(x){return x.pnl>0}).length,moy:moyenne(pp.map(function(x){return x.pnlPct})),eur:sum(ts.map(function(x){return x.pnl}))};
}
function simPrisMois(m){
  var Sm=SIM(),a=m+"-01",b=m+"-31";
  return Sm.trades.filter(function(t){return t.de>=a&&t.de<=b}).map(function(t){return {c:t.c,t:t}}).concat(
    Sm.ouvertes.filter(function(o){return o.de>=a&&o.de<=b}).map(function(o){return {c:o.c,o:o}}));
}
function simAvait(code,m){var Sm=SIM(),b=m+"-31",a=m+"-01";return Sm.trades.some(function(t){return t.c===code&&t.de<=b&&t.ds>=a})||Sm.ouvertes.some(function(o){return o.c===code&&o.de<=b})}
function jaiAvait(code,m){var b=m+"-31",a=m+"-01";return P.trades.some(function(x){return x.code===code&&(x.dateAchat||"")<=b&&(x.dateVente||"9")>=a})||P.positions.some(function(p){return p.code===code&&(p.date||"")<=b})}
function mesAchatsMois(m){
  var a=m+"-01",b=m+"-31",o=[];
  P.trades.forEach(function(x){if(x.dateAchat>=a&&x.dateAchat<=b)o.push({c:x.code,t:x})});
  P.positions.forEach(function(p){if(p.date>=a&&p.date<=b)o.push({c:p.code,p:p})});
  return o;
}
function ligneToi(e){
  if(!e)return "—";
  if(e.t)return fd(e.t.dateAchat)+" : "+eur(e.t.pru)+" → "+eur(e.t.vente)+'<br><b class="'+cl(e.t.pnl)+'">'+(e.t.pnlPct!=null?pc(e.t.pnlPct,1):eurS(e.t.pnl))+'</b> <small>vendu le '+fd(e.t.dateVente)+'</small>';
  var v=valeur(e.p);
  return fd(e.p.date)+" : "+eur(e.p.pru)+' <small>en cours</small>'+(v?'<br><b class="'+cl(v.latentPct)+'">'+pc(v.latentPct,1)+'</b>':"");
}
function ligneSim(e){
  if(!e)return "—";
  if(e.t){var t=e.t;return fd(t.de)+" : "+pxSim(e.c,t.pe,t.fe)+" → "+pxSim(e.c,t.ps,t.fs)+'<br><b class="'+cl(t.pct)+'">'+pc(t.pct,1)+'</b> <small>'+RAISON_MOTIF[t.motif]+", le "+fd(t.ds)+'</small>'}
  var o=e.o;return fd(o.de)+" : "+pxSim(e.c,o.pe,o.fe)+' <small>en cours</small><br><b class="'+cl(o.pct)+'">'+pc(o.pct,1)+'</b>';
}
function pctDe(e,sim){if(!e)return null;if(sim)return e.t?e.t.pct:e.o.pct;if(e.t)return e.t.pnlPct;var v=valeur(e.p);return v?v.latentPct:null}
function puces(l,sim){var h=l.slice(0,8).map(function(e){var p=pctDe(e,sim);return '<span class="chip-s">'+esc(NOM(e.c))+' '+(p!=null?'<b class="'+cl(p)+'">'+pc(p,1)+'</b>':"")+'</span>'}).join("");return h+(l.length>8?' <span class="chip-s">+ '+(l.length-8)+' autres</span>':"")}
function carteMois(m,c){
  var Sm=SIM(),sm=simMois(m),mo=Sm.mois[m],K=simK(),moi=moiTrades(m);
  var row=c?c.rows.filter(function(r){return r.key===m})[0]:null,mine=row&&row.ret!=null?row.ret:null;
  var cours=m===Sm.derniere.slice(0,7);
  var ecart=mine!=null?mine-mo.ret:null,gagnant=ecart==null?null:(Math.abs(ecart)<0.3?"egal":(ecart>0?"toi":"sim"));
  var h='<div class="carte ms"><div class="ms-t"><b>'+libMois(m)+'</b>'+(cours?'<span class="badge-o encours">En cours</span>':"")+'</div>';
  if(ESS())return h+'<div class="ms-c ms-un"><div class="ms-col"><span class="ms-l">Simulateur</span><b class="'+cl(mo.ret)+'">'+pc(mo.ret,2)+'</b><small>'+(K?eurS(mo.ret/100*K,0)+" sur "+eur(K,0)+" · ":"")+statsLigne(sm.n,sm.w,sm.moy)+'</small></div></div></div>';
  h+='<div class="ms-c"><div class="ms-col"><span class="ms-l">Simulateur</span><b class="'+cl(mo.ret)+'">'+pc(mo.ret,2)+'</b><small>'+(K?eurS(mo.ret/100*K,0)+" sur ton capital · ":"")+statsLigne(sm.n,sm.w,sm.moy)+'</small></div>'+
    '<div class="ms-col"><span class="ms-l">Toi</span><b class="'+(mine==null?"":cl(mine))+'">'+(mine==null?"—":pc(mine,2))+'</b><small>'+(mine==null?"relevé du mois non saisi · ":(row.gainReel!=null?eurS(row.gainReel,0)+" · ":""))+statsLigne(moi.n,moi.w,moi.moy)+'</small></div></div>';
  var v;
  if(gagnant==null)v='Saisis ton relevé de '+MOIS[+m.slice(5)-1].toLowerCase()+' (onglet Performance) pour désigner la meilleure approche du mois.';
  else if(gagnant==="egal")v='<b>Égalité.</b> Écart de '+nf(Math.abs(ecart),2)+' point : rien à en tirer ce mois-ci.';
  else v='<b>'+(gagnant==="sim"?"Le simulateur fait mieux":"Tu fais mieux")+'</b> de '+nf(Math.abs(ecart),2)+' point'+(Math.abs(ecart)>=2?"s":"")+' ce mois-ci.';
  var pris=simPrisMois(m),mes=mesAchatsMois(m);
  var seulSim=pris.filter(function(e){return !jaiAvait(e.c,m)}),seulMoi=mes.filter(function(e){return !simAvait(e.c,m)});
  var comm=[];pris.forEach(function(e){if(!jaiAvait(e.c,m))return;var k=-1;comm.forEach(function(x,i){if(x.c===e.c)k=i});if(k<0)return void comm.push(e);
    var mon=mesAchatsMois(m).filter(function(a){return a.c===e.c})[0];if(!mon)return;var dm=new Date(mon.t?mon.t.dateAchat:mon.p.date),f=function(z){return Math.abs(new Date(z.t?z.t.de:z.o.de)-dm)};if(f(e)<f(comm[k]))comm[k]=e});
  var nom=function(e){return esc(NOM(e.c))};
  var hints=[];
  if(seulMoi.length)hints.push("tu as acheté "+seulMoi.length+" action"+(seulMoi.length>1?"s":"")+" sans signal du simulateur");
  if(seulSim.length)hints.push("tu as laissé passer "+seulSim.length+" signal"+(seulSim.length>1?"aux":"")+" pris par le simulateur");
  if(gagnant&&gagnant!=="egal"&&hints.length)v+=' À regarder : '+hints.join(" ; ")+'.';
  if(mine!=null&&moi.n<1&&P.positions.length)v+=' Ton rendement inclut aussi tes positions plus anciennes et ton argent non investi.';
  h+='<p class="verdict-s">'+v+'</p>';
  if(seulSim.length)h+='<div class="ms-l2"><span>Pris par le simulateur, pas par toi</span> '+puces(seulSim,true)+'</div>';
  if(seulMoi.length)h+='<div class="ms-l2"><span>Pris par toi, pas par le simulateur</span> '+puces(seulMoi,false)+'</div>';
  if(comm.length){
    h+='<div class="tw ms-tw"><table><tr><th>Action</th><th>Toi</th><th>Simulateur</th><th>Écart</th></tr>'+comm.slice(0,15).map(function(e){
      var mon=null;P.trades.forEach(function(x){if(x.code===e.c&&(x.dateAchat||"")<=m+"-31"&&(x.dateVente||"9")>=m+"-01"&&(!mon||Math.abs(new Date(x.dateAchat)-new Date(e.t?e.t.de:e.o.de))<Math.abs(new Date(mon.t.dateAchat)-new Date(e.t?e.t.de:e.o.de))))mon={t:x}});
      if(!mon)P.positions.forEach(function(p){if(p.code===e.c&&(p.date||"")<=m+"-31")mon={p:p}});
      var a=pctDe(mon,false),b=pctDe(e,true),d=a!=null&&b!=null?a-b:null;
      return '<tr><td>'+nom(e)+' <span class="tick">'+esc(TICK(e.c))+'</span></td><td>'+ligneToi(mon)+'</td><td>'+ligneSim(e)+'</td><td class="'+(d==null?"":cl(d))+'">'+(d==null?"—":'<b>'+(d>=0?"+":"−")+nf(Math.abs(d),1)+' pt</b>')+'</td></tr>'}).join("")+'</table></div>';
  }
  return h+'</div>';
}

function ligneStat(Sm,lib,ts){
  var n=ts.length;if(!n)return "";
  var g=ts.filter(function(t){return t.pct>0}),p=ts.filter(function(t){return t.pct<=0}),mv=moyenne(ts.map(function(t){return t.pct})),imp=sum(ts.map(function(t){return t.eur}))/Sm.params.capital*100;
  return '<tr><td>'+lib+(n<8?' <small>(peu de trades)</small>':'')+'</td><td>'+n+'</td><td>'+nf(g.length/n*100,0)+' %</td><td>'+(g.length?pc(moyenne(g.map(function(t){return t.pct})),1):"—")+'</td><td>'+(p.length?pc(moyenne(p.map(function(t){return t.pct})),1):"—")+'</td><td class="'+cl(mv)+'"><b>'+pc(mv,2)+'</b></td><td class="'+cl(imp)+'">'+(imp>=0?"+":"−")+nf(Math.abs(imp),2)+' pt</td></tr>';
}
function tableStat(Sm,titre,groupes){
  var lignes=groupes.map(function(g){return ligneStat(Sm,g[0],Sm.trades.filter(g[1]))}).join("");
  return '<div class="carte stat"><h3>'+titre+'</h3><div class="tw"><table><tr><th></th><th>Trades</th><th>Gagnants</th><th>Gain moyen</th><th>Perte moyenne</th><th>Par trade</th><th>Impact</th></tr>'+lignes+'</table></div></div>';
}
function analyseSim(Sm){
  var T=Sm.trades;if(!T.length)return "";
  var g=T.filter(function(t){return t.pct>0}),p=T.filter(function(t){return t.pct<=0});
  var mg=g.length?moyenne(g.map(function(t){return t.pct})):0,mp=p.length?Math.abs(moyenne(p.map(function(t){return t.pct}))):0;
  var seuil=mg+mp?mp/(mg+mp)*100:null,taux=g.length/T.length*100;
  var h='<section><h2>Où le simulateur gagne et perd</h2><p class="aide" style="margin:0 0 10px">Mesure seulement : rien n\'est modifié dans les règles. « Impact » = ce que la catégorie ajoute ou retire au capital, en points.</p>';
  if(seuil!=null)h+='<div class="carte stat"><p style="margin:0;line-height:1.5">Avec un gain moyen de <b>'+pc(mg,1)+'</b> et une perte moyenne de <b>'+pc(-mp,1)+'</b>, il faudrait environ <b>'+nf(seuil,0)+' %</b> de trades gagnants pour ne pas perdre d\'argent. Le simulateur en a <b>'+nf(taux,0)+' %</b>.</p></div>';
  var pal=Sm.params.paliers,prev=null,gp=pal.map(function(x,i){var lo=prev,hi=x[0];prev=hi;var lib=lo==null?"moins de "+nf(hi,1):(hi==null?nf(lo,1)+" et plus":nf(lo,1)+" à "+nf(hi,1));
    return [lib+" ("+nf(x[1]*100,0)+" % du capital)",function(t){return (lo==null||t.r>=lo)&&(hi==null||t.r<hi)}]});
  h+=tableStat(Sm,"Par rapport gain/risque du signal",gp);
  var ds=function(t){return (t.pe-t.stop)/t.pe*100};
  h+=tableStat(Sm,"Par distance entre l\'achat et le stop",[["moins de 2 %",function(t){return ds(t)<2}],["de 2 à 4 %",function(t){return ds(t)>=2&&ds(t)<4}],["de 4 à 6 %",function(t){return ds(t)>=4&&ds(t)<6}],["6 % et plus",function(t){return ds(t)>=6}]]);
  h+=tableStat(Sm,"Par durée de détention",[["1 à 2 séances",function(t){return t.j<=2}],["3 à 5 séances",function(t){return t.j>=3&&t.j<=5}],["6 à 10 séances",function(t){return t.j>=6&&t.j<=10}],["11 à 20 séances",function(t){return t.j>=11&&t.j<=20}],["plus de 20 séances",function(t){return t.j>20}]]);
  h+=tableStat(Sm,"Par motif de sortie",[["stop touché",function(t){return t.motif==="stop"}],["objectif atteint",function(t){return t.motif==="objectif"}],["durée maximale",function(t){return t.motif==="durée"}],["signal de vente (doji rouge)",function(t){return t.motif==="signal"}]]);
  var st=T.filter(function(t){return t.motif==="stop"}),gap=st.filter(function(t){return t.ps<t.stop*0.9995});
  if(st.length)h+='<p class="aide" style="margin:-4px 0 12px">Sur '+st.length+' stop'+(st.length>1?"s":"")+' touché'+(st.length>1?"s":"")+', '+gap.length+' '+(gap.length>1?"ont été exécutés":"a été exécuté")+' en gap (sous le niveau du stop). Perte moyenne des stops : '+pc(moyenne(st.map(function(t){return t.pct})),1)+', pour '+pc(-moyenne(st.map(function(t){return (t.pe-t.stop)/t.pe*100})),1)+' prévus (hors frais et gaps).</p>';
  var zs={};T.forEach(function(t){zs[ZONE(t.c)||"Autre"]=1});
  h+=tableStat(Sm,"Par marché",Object.keys(zs).sort().map(function(z){return [z,function(t){return (ZONE(t.c)||"Autre")===z}]}));
  return h+'</section>';
}

function chartTests(Sm,tests){
  var cap=Sm.params.capital,id="g"+(++gid),W=chartW(),H=230,L=50,R=62,T=14,B=30,ms=function(d){return new Date(d+"T00:00:00Z").getTime()};
  var S3=[{nom:"Règles officielles 2027",bulle:"officielles",l:"ligne-i",p:"pt-i",i:"l-i",c:Sm.equity}].concat(tests).map(function(k){k.v={};k.c.forEach(function(e){k.v[e[0]]=(e[1]/cap-1)*100});return k});
  var pts=[{d:Sm.debut,t:ms(Sm.debut),y:S3.map(function(){return 0})}].concat(Sm.equity.filter(function(e){return S3.every(function(k){return k.v[e[0]]!=null})}).map(function(e){return {d:e[0],t:ms(e[0]),y:S3.map(function(k){return k.v[e[0]]})}}));
  if(pts.length<2)return "";
  var f=pts[pts.length-1],t0=pts[0].t,t1=f.t,ys=[0];pts.forEach(function(p){ys=ys.concat(p.y)});
  var lo=Math.min.apply(null,ys),hi=Math.max.apply(null,ys),pad=(hi-lo)*.12||1;if(lo<0)lo-=pad;hi+=pad;
  var X=function(t){return L+(t-t0)/(t1-t0)*(W-L-R)},Y=function(v){return T+(hi-v)/(hi-lo)*(H-T-B)};
  var s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Rendement cumulé : '+S3.map(function(k,j){return k.bulle+" "+pc(f.y[j],1)}).join(", ")+'">';
  ticks(lo,hi,4).forEach(function(v){s+='<line class="'+(v===0?"base":"grid")+'" x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(v).toFixed(1)+'" y2="'+Y(v).toFixed(1)+'"/><text x="'+(L-8)+'" y="'+(Y(v)+4).toFixed(1)+'" text-anchor="end">'+nf(v,0)+' %</text>'});
  var ini=["J","F","M","A","M","J","J","A","S","O","N","D"],d0=new Date(t0);
  for(var i=0;i<24;i++){var tm=Date.UTC(d0.getUTCFullYear(),d0.getUTCMonth()+i,15);if(tm>=t0&&tm<=t1)s+='<text x="'+X(tm).toFixed(1)+'" y="'+(H-10)+'" text-anchor="middle">'+ini[new Date(tm).getUTCMonth()]+'</text>'}
  S3.forEach(function(k,j){
    s+='<path class="'+k.l+'" d="'+pts.map(function(p,i){return (i?"L":"M")+X(p.t).toFixed(1)+","+Y(p.y[j]).toFixed(1)}).join("")+'"/><circle class="'+k.p+'" r="4" cx="'+X(f.t).toFixed(1)+'" cy="'+Y(f.y[j]).toFixed(1)+'"/>'});
  var et=f.y.map(function(v){return {v:v,y:Y(v)}}).sort(function(a,b){return a.y-b.y});       // étiquettes écartées d'au moins 14 px, sans sortir du cadre
  et.forEach(function(q,i){if(i)q.y=Math.max(q.y,et[i-1].y+14)});
  for(var n=et.length-1;n>=0;n--)et[n].y=Math.min(et[n].y,n===et.length-1?H-B:et[n+1].y-14);
  s+=et.map(function(q){return '<text x="'+(W-R+9)+'" y="'+(q.y+4).toFixed(1)+'">'+pc(q.v,2)+'</text>'}).join("")+'<line class="xh" y1="'+T+'" y2="'+(H-B)+'" visibility="hidden"/></svg>';
  AFTER.push(function(){var g=$("#"+id);if(!g)return;var x=g.querySelector(".xh");
    function mv(e){var b=g.getBoundingClientRect(),px=(e.clientX-b.left)/b.width*W,q=pts[0];pts.forEach(function(p){if(Math.abs(X(p.t)-px)<Math.abs(X(q.t)-px))q=p});
      x.setAttribute("x1",X(q.t));x.setAttribute("x2",X(q.t));x.setAttribute("visibility","visible");showTip(e,fd(q.d)+S3.map(function(k,j){return " · "+k.bulle+" "+pc(q.y[j],1)}).join(""))}
    g.addEventListener("pointermove",mv);g.addEventListener("pointerdown",mv);g.addEventListener("pointerleave",function(){x.setAttribute("visibility","hidden");hideTip()})});
  return '<div class="carte" style="margin-bottom:12px"><div class="graph" id="'+id+'">'+s+'</div><div class="legende-o">'+S3.map(function(k){return '<span><i class="'+k.i+'"></i>'+k.nom+'</span>'}).join("")+'</div></div>';
}
function blocResume(Sm){
  var v=Sm.resume,A=ESS()?D.test_a:null,B=ESS()?D.test_b:null,C=ESS()?D.test_c:null,F=ESS()?D.test_d:null,G=ESS()?D.test_e:null,T=[];if(!v)return "";
  if(A)T.push({nom:"Test A",bulle:"test A",l:"ligne-g",p:"pt",i:"l-r",c:A.courbe});
  if(B)T.push({nom:"Test B",bulle:"test B",l:"ligne-b",p:"pt-b",i:"l-b",c:B.courbe});
  if(C)T.push({nom:"Test C",bulle:"test C",l:"ligne-tc",p:"pt-tc",i:"l-tc",c:C.courbe});
  if(F)T.push({nom:"Test D",bulle:"test D",l:"ligne-td",p:"pt-td",i:"l-td",c:F.courbe});
  if(G)T.push({nom:"Test E",bulle:"test E",l:"ligne-te",p:"pt-te",i:"l-te",c:G.courbe});
  var ligne=function(nom,v){return '<tr><td><b>'+nom+'</b></td><td class="'+cl(v.ret)+'"><b>'+pc(v.ret,2)+'</b></td><td class="'+cl(v.sans3)+'">'+pc(v.sans3,2)+'</td><td class="'+cl(v.ouv)+'">'+pc(v.ouv,2)+'</td><td>'+nf(v.n,v.n%1?1:0)+'</td><td>'+(v.n?nf(v.gagnants,v.gagnants%1?1:0)+" ("+nf(v.gagnants/v.n*100,0)+" %)":"—")+'</td><td>'+(v.gain!=null?pc(v.gain,1):"—")+'</td><td>'+(v.perte!=null?pc(v.perte,1):"—")+'</td><td>'+pc(v.dd,1)+'</td></tr>'};
  return '<section><h2>'+(T.length?'Règles officielles'+(T.length>1?', ':' et ')+T.map(function(k){return k.bulle}).join(', ').replace(/, ([^,]*)$/,' et $1'):'Résultat des règles officielles')+'</h2><p class="aide" style="margin:0 0 10px">« Sans les 3 meilleurs » retire du rendement les trois plus gros gains (trades clos ou positions encore ouvertes) : si le résultat s\'effondre, la règle ne tient qu\'à quelques coups de chance. « Dont positions ouvertes » est la part encore non vendue, donc non acquise.</p>'+(A?'<p class="aide" style="margin:0 0 10px"><b>Test A :</b> mêmes signaux d\'achat et même stop, mais il vend le lendemain d\'un doji (rouge ou vert), en séance, si le cours touche le plus bas de ce doji. Le doji du signal d\'achat ne compte pas. Le reste de la page suit les règles officielles.</p>':'')+(B?'<p class="aide" style="margin:0 0 10px"><b>Test B :</b> une autre stratégie, sans doji. Il achète une action qui clôture au plus haut de toute son histoire et la vend quand elle recule nettement (10 fois son mouvement quotidien moyen). Il garde 20 actions au plus, à parts égales. Comme il y a trop de signaux, les actions sont tirées au sort : la page donne la moyenne de 100 tirages, qui vont de '+pc(B.mini,1)+' à '+pc(B.maxi,1)+'. Un trade dure souvent près d\'un an : environ '+nf(B.ouvertes,0)+' positions sont encore ouvertes, donc ce résultat n\'est pas acquis.</p>':'')+(C?'<p class="aide" style="margin:0 0 10px"><b>Test C :</b> exactement les règles officielles, mais sur '+nf(C.actions,0)+' actions au lieu de '+nf(C.base,0)+', avec les 15 autres indices européens. '+nf(C.ajoutees,0)+' de ses '+nf(C.n,0)+' trades clos viennent des actions ajoutées. Ces indices ont été choisis parce qu\'ils ont monté en 2026 : le résultat passé peut donc être flatté.</p>':'')+(F?'<p class="aide" style="margin:0 0 10px"><b>Test D :</b> mêmes signaux d\'achat, même stop et même durée maximale, mais il vend quand l\'action, remontée au-dessus de sa MM20 (moyenne des 20 dernières clôtures), clôture de nouveau en dessous. La vente se fait à l\'ouverture suivante.</p>':'')+(G?'<p class="aide" style="margin:0 0 10px"><b>Test E :</b> une autre stratégie, sans doji, fondée sur les prix où l\'action s\'est le plus échangée depuis 6 mois. Il achète quand l\'action, tombée sous la zone des 70 % d\'échanges, y remonte puis tient lors d\'un petit repli. Il vend une moitié au prix le plus échangé (POC), l\'autre en haut de la zone (VAH), ou tout au stop, placé 0,5 % sous le plus bas des 10 dernières séances. Il y a trop de signaux pour l\'argent disponible : la page donne la moyenne de 100 tirages au sort, qui vont de '+pc(G.mini,1)+' à '+pc(G.maxi,1)+'. Environ '+nf(G.ouvertes,0)+' positions sont encore ouvertes. Le profil est approximatif, car Yahoo ne donne que le volume total de chaque jour.</p>':'')+(T.length?chartTests(Sm,T):'')+
    '<div class="carte stat"><div class="tw"><table><tr><th>Règles</th><th>Rendement</th><th>Sans les 3 meilleurs</th><th>Dont positions ouvertes</th><th>Trades</th><th>Gagnants</th><th>Gain moyen</th><th>Perte moyenne</th><th>Baisse maximale</th></tr>'+
    ligne('Règles officielles 2027',v)+(A?ligne('Test A : vente au bas du doji',A):'')+(B?ligne('Test B : plus haut historique',B):'')+(C?ligne('Test C : liste élargie',C):'')+(F?ligne('Test D : vente sous la MM20',F):'')+(G?ligne('Test E : volume profile',G):'')+'</table></div></div></section>';
}
function detailRes(q){
  var G=D.diag||{},E=D.essai,achats=E?E.trades.concat(E.ouvertes):[],t=String(q||"").trim().toLowerCase();
  if(!t)return '<p class="aide" style="margin:10px 0 0">Choisis une action dans la liste ou tape son ticker.</p>';
  var codes=Object.keys(G),ex=codes.filter(function(c){return TICK(c).toLowerCase()===t||c.toLowerCase()===t}),
      m=ex.length?ex:codes.filter(function(c){return TICK(c).toLowerCase().indexOf(t)===0||NOM(c).toLowerCase().indexOf(t)===0});
  if(!m.length)m=codes.filter(function(c){return NOM(c).toLowerCase().indexOf(t)>=0});
  if(!m.length)return '<p class="aide" style="margin:10px 0 0">Aucun doji journalier sur la période d\'essai pour « '+esc(q)+' », ou action introuvable.</p>';
  return m.slice(0,3).map(function(c){
    var u=c.slice(-3)===".PA"?" €":" $";
    var rows=G[c].map(function(l){
      var d=l[0],sp=l[1],t6=l[2],ne=l[3],base=l[4],ec=l[5],js=l[6],pj=l[7],mh=l[8],cel;
      if(base){
        var raison=!t6?"Écarté : pas de tendance haussière sur 6 mois":sp<2?"Écarté probablement : stop à "+nf(sp,1)+" % du cours, minimum 2 %":"",
            p=achats.filter(function(x){return x.c===c&&x.de===ne})[0];
        cel=raison?'<span class="perte">✗</span> '+esc(raison):
          p?'<span class="gain">✓</span> <b>Acheté le '+fd(p.de)+' à '+nf(p.pe,2)+u+'</b>':
          '<span class="gain">✓</span> Passe les filtres, mais non acheté (argent disponible, action déjà détenue ou ouverture hors niveaux)';
      }else{
        cel='<small>Pas un signal de la méthode : '+esc(js===0?'Le cours est au-dessus de la MM50 ('+(ec>=0?"+":"−")+nf(Math.abs(ec),1)+' %) : pas de repli.':
          js>15?'Sous la MM50 depuis '+js+' séances : repli trop long (maximum 15).':
          'Sous la MM50 depuis '+js+' séance'+(js>1?"s":"")+', mais tendance avant le repli insuffisante : cours au-dessus de la MM50 pendant '+(pj==null?"—":pj+" %")+' des 30 séances précédentes (80 % requis), MM50 '+(mh?"plus haute":"pas plus haute")+' qu\'il y a 30 séances.')+'</small>';
      }
      return '<tr><td><b>'+fd(d)+'</b><br><small>stop à '+nf(sp,1)+' % sous le cours</small></td><td>'+cel+'</td></tr>'}).join("");
    return '<div class="carte stat" style="margin-top:12px"><h3>'+esc(NOM(c))+' <span class="tick">'+esc(TICK(c))+'</span></h3><div class="tw"><table><tr><th>Doji journalier</th><th>Règles officielles</th></tr>'+rows+'</table></div></div>'}).join("")+(m.length>3?'<p class="aide">Précise ta recherche : '+m.length+' actions correspondent.</p>':"");
}
function blocDetail(){
  var G=D.diag;if(!G)return "";
  var h='<section><h2>Détail pour une action</h2><p class="aide" style="margin:0 0 10px">Tape un ticker ou un nom (par exemple MAS ou Masco). Pour chaque doji journalier de la période, tu vois si c\'est un signal de la méthode (sinon, pourquoi non), quel filtre l\'a écarté, ou s\'il a été acheté. Le stop trop proche est estimé sur le cours du signal ; le simulateur le vérifie sur le prix d\'achat réel.</p>'+
    '<input class="recherche" id="dq" type="search" list="dl-diag" placeholder="Ticker ou nom d\'une action" value="'+esc(S.dq||"")+'" aria-label="Action à examiner" autocomplete="off"><datalist id="dl-diag">'+Object.keys(G).sort().map(function(c){return '<option value="'+esc(TICK(c))+'">'+esc(NOM(c))+'</option>'}).join("")+'</datalist><div id="diag-res">'+detailRes(S.dq||"")+'</div></section>';
  AFTER.push(function(){var i=$("#dq");if(i)i.addEventListener("input",function(){S.dq=i.value;$("#diag-res").innerHTML=detailRes(S.dq)})});
  return h;
}
function chartSim(c){
  var Sm=SIM(),cap=Sm.params.capital,id="g"+(++gid),W=chartW(),H=220,L=50,R=14,T=14,B=30;
  var t0=new Date(Sm.debut+"T00:00:00Z").getTime(),t1=t0+(ESS()?Math.max(100*864e5,(new Date(Sm.derniere+"T00:00:00Z").getTime()-t0)*1.08):365*864e5);
  var pts=[{t:t0,y:0,d:Sm.debut}].concat(Sm.equity.map(function(e){return {t:new Date(e[0]+"T00:00:00Z").getTime(),y:(e[1]/cap-1)*100,d:e[0]}}));
  var me=[];if(c)c.rows.forEach(function(r){if(r.cum!=null){var a=r.key.split("-");me.push({t:Date.UTC(+a[0],+a[1],0),y:r.cum,l:MOIS[+a[1]-1]})}});
  var IX=!ESS()?(D.indices||{})[S.idx]:null,ix=[];
  if(IX&&IX.base){var ik=Object.keys(IX.mois).sort(),dl=new Date(Sm.derniere+"T00:00:00Z").getTime();ik.forEach(function(k){var a=k.split("-"),te=Math.min(Date.UTC(+a[0],+a[1],0),dl);if(te>=t0)ix.push({t:te,y:(IX.mois[k]/IX.base-1)*100,l:MOIS[+a[1]-1]})});if(ix.length)ix.unshift({t:t0,y:0,l:""})}
  var ys=pts.map(function(p){return p.y}).concat(me.map(function(p){return p.y}),ix.map(function(p){return p.y})),lo=Math.min(0,Math.min.apply(null,ys)),hi=Math.max(0,Math.max.apply(null,ys)),pad=(hi-lo)*.12||1;if(lo<0)lo-=pad;hi+=pad;
  var X=function(t){return L+(t-t0)/(t1-t0)*(W-L-R)},Y=function(v){return T+(hi-v)/(hi-lo)*(H-T-B)};
  var tr=function(a,cls){return a.length?'<path class="'+cls+'" d="'+a.map(function(p,i){return (i?"L":"M")+X(p.t).toFixed(1)+","+Y(p.y).toFixed(1)}).join("")+'"/>':""};
  var s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Rendement cumulé du simulateur et du portefeuille">';
  ticks(lo,hi,4).forEach(function(v){s+='<line class="'+(v===0?"base":"grid")+'" x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(v).toFixed(1)+'" y2="'+Y(v).toFixed(1)+'"/><text x="'+(L-8)+'" y="'+(Y(v)+4).toFixed(1)+'" text-anchor="end">'+nf(v,0)+' %</text>'});
  var ini=["J","F","M","A","M","J","J","A","S","O","N","D"],d0=new Date(t0);
  for(var i=0;i<12;i++){var tm=Date.UTC(d0.getUTCFullYear(),d0.getUTCMonth()+i,1),mm=new Date(tm).getUTCMonth();if(tm>=t0&&tm<t1)s+='<text x="'+X(tm+15*864e5).toFixed(1)+'" y="'+(H-10)+'" text-anchor="middle">'+ini[mm]+'</text>'}
  s+=tr(ix,"ligne-c")+tr(pts,"ligne-i")+tr(me,"ligne-g");
  ix.forEach(function(p){if(p.l)s+='<circle class="pt-c" r="3.5" cx="'+X(p.t).toFixed(1)+'" cy="'+Y(p.y).toFixed(1)+'" data-tip="'+esc(IX.nom+" · fin "+p.l.toLowerCase()+" · "+pc(p.y,2))+'"/>'});
  var parM={};pts.forEach(function(p){parM[p.d.slice(0,7)]=p});
  Object.keys(parM).forEach(function(k){var p=parM[k];if(k===Sm.debut.slice(0,7)&&p.d===Sm.debut)return;s+='<circle class="pt-i" r="4" cx="'+X(p.t).toFixed(1)+'" cy="'+Y(p.y).toFixed(1)+'" data-tip="'+esc("Simulateur · "+fd(p.d)+" · "+pc(p.y,2))+'"/>'});
  me.forEach(function(p){s+='<circle class="pt" r="4.5" cx="'+X(p.t).toFixed(1)+'" cy="'+Y(p.y).toFixed(1)+'" data-tip="'+esc("Toi · fin "+p.l.toLowerCase()+" · "+pc(p.y,2))+'"/>'});
  s+='</svg>';
  AFTER.push(function(){var g=$("#"+id);if(!g)return;function mv(e){var el=e.target.closest("[data-tip]");if(el)showTip(e,el.getAttribute("data-tip"));else hideTip()}
    g.addEventListener("pointermove",mv);g.addEventListener("pointerdown",mv);g.addEventListener("pointerleave",hideTip)});
  return '<div class="graph" id="'+id+'">'+s+'</div><div class="legende-o"><span><i class="l-i"></i>Simulateur (chaque jour)</span>'+(me.length?'<span><i class="l-r"></i>Toi, fin de mois (hors versements)</span>':"")+(ix.length?'<span><i class="l-c"></i>'+esc(IX.nom)+', fin de mois</span>':"")+'</div>'+(ix.length?'<p class="aide" style="margin:8px 0 0">Indice en monnaie locale, sans dividendes, clôtures jusqu\'au '+esc(IX.date)+'.</p>':"");
}
function vueSimulateur(){
  if(!S.sv)S.sv=(D.sim&&D.sim.demarre)||!D.essai?"officiel":"essai";
  var Sm=SIM(),K=simK(),E=ESS();
  var h='<div class="tete"><div><h1>Simulateur</h1><div class="sous">Un portefeuille fictif applique la méthode à la lettre. Compare-le au tien.</div></div></div>'+
    (D.essai?'<div class="outils"><div class="seg" role="group" aria-label="Affichage">'+[["officiel","Simulateur 2027"],["essai","Essai sur le passé"]].map(function(x){return '<button type="button" data-act="sv" data-v="'+x[0]+'" aria-pressed="'+(S.sv===x[0])+'">'+x[1]+'</button>'}).join("")+'</div></div>':"");
  if(E&&Sm)h+='<p class="aide" style="margin:10px 0 0"><b>Essai sur le passé.</b> Les signaux réels depuis le '+fd(Sm.debut)+' sont rejoués avec les règles ci-dessous, pour voir à quoi ressemble le simulateur avant le 4 janvier. Ce n\'est pas une preuve que la méthode marchera : la liste d\'actions est celle d\'aujourd\'hui et la période est courte. Aucune comparaison avec toi, tu n\'avais pas encore de point de départ.</p>'+(K?'<p class="aide" style="margin:6px 0 0">Montants calculés sur '+eur(K,0)+(simCapital()?" (ton point de départ).":'. <button type="button" class="lien" data-act="essai-cap">Changer</button>')+'</p>':'<p class="aide" style="margin:6px 0 0"><button type="button" class="lien" data-act="essai-cap">Voir les montants en euros</button> pour un capital de ton choix.</p>');
  var P=Sm?Sm.params:null,T6=P&&P.tendance;
  var regles='<details class="regles"><summary>Règles officielles 2027</summary><ul>'+
    '<li>Il part du même capital que toi au 1er janvier (en pourcentage : le résultat est appliqué à ton point de départ saisi dans Performance).</li>'+
    (T6?'<li><b>Filtre de tendance :</b> il n\'achète que si l\'action est en tendance haussière depuis 6 mois, au moment du doji : MM50 plus haute qu\'il y a '+T6.seances+' séances, et cours au-dessus de la MM50 pendant au moins '+nf(T6.part*100,0)+' % de ces séances.</li>':'')+
    '<li><b>Achat :</b> à l\'ouverture de la séance qui suit chaque signal (les mêmes que tes alertes), avec le stop sous ce doji. Pas d\'achat si le stop est à moins de '+nf(P?P.stop_min*100:2,0)+' % du prix d\'achat.</li>'+
    '<li><b>Taille :</b> '+(P&&P.taille_fixe?nf(P.taille_fixe*100,0)+' % du capital par position'+(K?' (≈ '+eur(P.taille_fixe*K,0)+'), quel que soit le rapport gain/risque':''):'selon le rapport gain/risque : '+paliersTxt(Sm,K))+'. Si le stop est touché, la perte ne dépasse pas '+nf(P?P.perte_max*100:1.5,1)+' % du capital (la taille est réduite si le stop est très éloigné). Pas de nombre maximum de positions : seul l\'argent disponible limite les achats. Si plusieurs signaux arrivent le même jour, il prend d\'abord le meilleur rapport gain/risque.</li>'+
    (P&&P.sortie_signal?'<li><b>Vente :</b> l\'objectif (MM50) ne déclenche pas la vente. Il garde tant que les bougies tiennent et vend à l\'ouverture qui suit un <b>doji rouge puis une bougie rouge</b> (Heikin Ashi). Le stop reste actif : s\'il est touché, il vend (un gap au-delà du stop se solde au prix d\'ouverture). Sortie à la clôture après '+P.duree+' séances au maximum.</li>':
      '<li>Il vend au stop ou à l\'objectif. Si les deux sont touchés le même jour, il suppose le stop touché en premier. Un gap au-delà du stop se solde au prix d\'ouverture. Sortie à la clôture après '+(P?P.duree:30)+' séances.</li>')+
    '<li>Frais de '+nf(P?P.frais*100:0.1,1)+' % à l\'achat et à la vente. Les cours de Yahoo sont quotidiens : un résultat réel peut différer.</li>'+
    '<li><b>Règles figées pour 2027.</b> Revue le 30 juin 2027, si au moins '+(P?P.revue_trades:40)+' trades sont clos : on compare les trades clos, l\'objectif +1 % par mois, l\'indice et tes propres décisions.</li></ul></details>';
  if(!Sm)return h+'<div class="vide"><b>Simulateur indisponible</b>Le calcul n\'a pas abouti dans cette mise à jour. Relance « Tableau de bord » dans GitHub ; si le message revient, regarde la ligne « simulateur » du journal.</div>'+regles+note();
  if(!Sm.demarre)return h+'<div class="vide"><b>Le simulateur démarre à la première séance de 2027</b>Les signaux de la dernière séance de 2026 seront achetés à l\'ouverture de la séance suivante. Ensuite, la courbe, les trades et le débrief mensuel apparaîtront ici.</div>'+regles+note();
  var c=E?null:calcObj(),last=Sm.equity.length?Sm.equity[Sm.equity.length-1]:null,cum=last?(last[1]/Sm.params.capital-1)*100:0;
  var nClos=Sm.trades.length,gagn=Sm.trades.filter(function(t){return t.pct>0}).length;
  var lm=c?c.rows.filter(function(r){return r.cum!=null&&Sm.mois[r.key]}).pop():null;
  var mine=lm?lm.cum:null,sCmp=lm?(Sm.mois[lm.key].fin/Sm.params.capital-1)*100:null;
  if(E){var tc=Sm.trades;h+='<div class="kpis">'+tuile("Simulateur depuis le "+fd(Sm.debut),pc(cum,2),K?eurS(cum/100*K,0)+" sur "+eur(K,0):"à fin "+fd(last?last[0]:""),cl(cum))+
    tuile("Trades clos",String(nClos),nClos?gagn+" gagnant"+(gagn>1?"s":"")+" sur "+nClos+" ("+nf(gagn/nClos*100,0)+" %)":"aucun pour l'instant","")+
    tuile("Gain moyen d\'un trade gagnant",nClos&&gagn?pc(moyenne(tc.filter(function(t){return t.pct>0}).map(function(t){return t.pct})),1):"—","perte moyenne des autres : "+(nClos-gagn?pc(moyenne(tc.filter(function(t){return t.pct<=0}).map(function(t){return t.pct})),1):"—"),"")+
    tuile("Positions ouvertes",String(Sm.ouvertes.length),"au dernier cours connu","")+'</div>';}
  else h+='<div class="kpis">'+tuile("Simulateur depuis le début",pc(cum,2),(K?eurS(cum/100*K,0)+" sur ton capital":"à fin "+fd(last?last[0]:""))+"",cl(cum))+
    tuile("Toi",mine==null?"—":pc(mine,2),mine==null?"saisis tes relevés dans Performance":"à fin "+MOIS[+lm.key.slice(5)-1].toLowerCase()+", hors versements",mine==null?"":cl(mine))+
    tuile("Écart",mine==null?"—":(mine-sCmp>=0?"+":"−")+nf(Math.abs(mine-sCmp),2)+" pt",mine==null?"à calculer":"toi moins simulateur, même date",mine==null?"":cl(mine-sCmp))+
    tuile("Positions ouvertes",String(Sm.ouvertes.length),statsLigne(nClos,gagn,moyenne(Sm.trades.map(function(t){return t.pct}))),"")+'</div>';
  if(!K&&!E)h+='<p class="aide" style="margin:10px 0 0">Saisis ton point de départ (Performance &gt; Objectif) pour voir les montants en euros sur ton capital.</p>';
  var idk=Object.keys(D.indices||{});if(idk.indexOf(S.idx)<0&&idk.length)S.idx=idk[0];
  h+='<section><h2>Courbe comparée</h2>'+(!E&&idk.length>1?'<div class="outils"><div class="seg" role="group" aria-label="Indice de comparaison">'+idk.map(function(k){return '<button type="button" data-act="idx" data-v="'+esc(k)+'" aria-pressed="'+(S.idx===k)+'">'+esc(D.indices[k].nom)+'</button>'}).join("")+'</div></div>':"")+'<div class="carte">'+chartSim(c)+'</div></section>';
  var mois=Object.keys(Sm.mois).sort().reverse();
  h+='<section><h2>'+(E?'Mois par mois':'Débrief mensuel')+'</h2>';
  var vs=0,vt=0;if(c)Object.keys(Sm.mois).forEach(function(m){var r=c.rows.filter(function(x){return x.key===m})[0];if(r&&r.ret!=null){var e=r.ret-Sm.mois[m].ret;if(Math.abs(e)>=0.3){if(e>0)vt++;else vs++}}});
  if(vs+vt)h+='<p class="aide" style="margin:0 0 10px">Mois gagnés depuis le début : simulateur '+vs+', toi '+vt+'.</p>';
  h+=(nClos<20?'<p class="aide" style="margin:0 0 10px">Avec '+nClos+' trade'+(nClos>1?"s":"")+' clos, le hasard pèse encore beaucoup : un mois ne prouve rien. Attends au moins 3 à 6 mois, et une vingtaine de trades, avant de changer ta façon de faire.</p>':"");
  h+=mois.map(function(m){return carteMois(m,c)}).join("")+'</section>';
  h+=analyseSim(Sm)+blocResume(Sm)+(E?blocDetail():'');
  var o=Sm.ouvertes;
  h+='<section><h2>Positions ouvertes du simulateur <span class="n">'+o.length+'</span></h2>';
  h+=o.length?'<div class="tw"><table><tr><th>Action</th><th>Achat</th><th>Taille</th><th>Stop</th><th>Objectif</th><th>Cours</th><th>Résultat</th><th>Durée</th></tr>'+o.map(function(x){return '<tr><td>'+esc(NOM(x.c))+' <span class="tick">'+esc(TICK(x.c))+'</span></td><td>'+fd(x.de)+"<br>"+pxSim(x.c,x.pe,x.fe)+'</td><td>'+nf(x.tp,0)+' %'+(K?'<br><small>≈ '+eur(x.tp/100*K,0)+'</small>':'')+'<br><small>gain/risque '+nf(x.r,1)+'</small></td><td>'+nf(x.stop)+" "+dev(x.c)+'</td><td>'+nf(x.obj)+" "+dev(x.c)+'</td><td>'+nf(x.now)+" "+dev(x.c)+'</td><td class="'+cl(x.pct)+'"><b>'+pc(x.pct,1)+'</b></td><td>'+x.j+' séance'+(x.j>1?"s":"")+'</td></tr>'}).join("")+'</table></div>':'<div class="vide">Aucune position ouverte.</div>';
  h+='</section>';
  var t=Sm.trades.slice().reverse().slice(0,40);
  h+='<section><h2>Trades clos du simulateur <span class="n">'+Sm.trades.length+'</span></h2>';
  h+=t.length?'<div class="tw"><table><tr><th>Sortie</th><th>Action</th><th>Achat</th><th>Taille</th><th>Vente</th><th>Motif</th><th>Résultat</th><th>Durée</th></tr>'+t.map(function(x){return '<tr><td>'+fd(x.ds)+'</td><td>'+esc(NOM(x.c))+' <span class="tick">'+esc(TICK(x.c))+'</span></td><td>'+fd(x.de)+"<br>"+pxSim(x.c,x.pe,x.fe)+'</td><td>'+nf(x.tp,0)+' %'+(K?'<br><small>≈ '+eur(x.tp/100*K,0)+'</small>':'')+'</td><td>'+pxSim(x.c,x.ps,x.fs)+'</td><td>'+RAISON_MOTIF[x.motif]+'</td><td class="'+cl(x.pct)+'"><b>'+pc(x.pct,1)+'</b>'+(K?'<br><small>'+eurS(x.eur/Sm.params.capital*K,0)+'</small>':"")+'</td><td>'+x.j+' j</td></tr>'}).join("")+'</table></div>'+(Sm.trades.length>40?'<p class="aide" style="margin-top:8px">Les 40 derniers trades sont affichés.</p>':""):'<div class="vide">Aucun trade clos pour l\'instant.</div>';
  var ig=Sm.ignores.length;
  h+='</section>'+(ig?'<p class="aide">'+ig+' signal'+(ig>1?"aux":"")+' non pris par le simulateur (portefeuille plein, ouverture sous le stop…). Dernier : '+esc(NOM(Sm.ignores[ig-1].c))+', '+esc(Sm.ignores[ig-1].raison)+'.</p>':"");
  return h+regles+note();
}
var VUES={apercu:vueApercu,signaux:vueSignaux,portefeuille:vuePortefeuille,performance:vuePerformance,simulateur:vueSimulateur};

/* navigation */
function chrome(){
  var nav=TABS.map(function(t){return '<button type="button" data-act="aller" data-t="'+t[0]+'">'+IC[t[0]]+'<span>'+t[1]+'</span></button>'}).join("");
  $("#haut").innerHTML='<div class="brand">'+MARQUE+'<span>Heikin Ashi</span></div><nav aria-label="Sections">'+nav+'</nav><div class="direct" id="direct"></div>';
  $("#bas").innerHTML='<span>'+D.n+' actions analysées'+(D.total>D.n?' sur '+D.total:'')+'</span>'+(D.evt_n?'<span>Annonces connues pour '+D.evt_n+' actions</span>':'')+(D.taux?'<span>1 € = '+nf(D.taux,4)+' $</span>':'')+'<button type="button" class="lien" data-act="theme" id="theme"></button>';
  $("#tabbar").innerHTML=nav;
}
/* pastille du haut : heure des cours en direct (point vert s'ils ont moins de 20 minutes), sinon date de la clôture */
function majDirect(){
  var e=$("#direct"),g=LIVE.t&&LIVE.gen;
  e.className="direct"+(g&&Date.now()/1000-LIVE.gen<1200?" vif":"");
  e.innerHTML='<i></i>'+(g?(jourParis(LIVE.gen)===jourParis(Date.now()/1000)?"Cours de "+hm(LIVE.gen):"Cours du "+hParis(LIVE.gen)):"Clôture du "+esc(String(D.seance).slice(0,5)));
}
function marquerNav(){$$("[data-act=aller]").forEach(function(b){if(b.getAttribute("data-t")===S.tab)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current")})}
function render(){
  fermerTip();AFTER.length=0;gid=0;
  $("#vue").innerHTML=alerteStop()+alerteVente()+VUES[S.tab]();
  marquerNav();majDirect();AFTER.forEach(function(f){f()});AFTER.length=0;
  var q=$("#q");if(q)q.addEventListener("input",function(){S.q=q.value;listes()});
}
var dessiner=render;
function route(){var t=(location.hash||"").replace("#","");var nouveau=TABS.some(function(x){return x[0]===t})?t:"apercu";var chg=nouveau!==S.tab;S.tab=nouveau;render();if(chg)window.scrollTo(0,0)}
function clair(){try{return localStorage.getItem(THEME)==="light"}catch(e){return false}}
function majTheme(){var r=document.documentElement,c=clair();if(c)r.setAttribute("data-theme","light");else r.removeAttribute("data-theme");$("#theme").textContent=c?"Passer au thème sombre":"Passer au thème clair"}
function changerTheme(){try{if(clair())localStorage.removeItem(THEME);else localStorage.setItem(THEME,"light")}catch(e){}majTheme()}

/* dialogues */
var dlg=null;
function ouvrir(html,bind){dlg=dlg||$("#dlg");dlg.innerHTML='<div class="dlg">'+html+'</div>';if(!dlg.open){if(dlg.showModal)dlg.showModal();else dlg.setAttribute("open","")}if(bind)bind()}
function fermer(){dlg=dlg||$("#dlg");if(dlg.close)dlg.close();else dlg.removeAttribute("open")}
var IDX=(function(){var m={};Object.keys(D.noms).forEach(function(c){var n=D.noms[c].toLowerCase(),t=TICK(c).toLowerCase();m[(D.noms[c]+" ("+TICK(c)+")").toLowerCase()]=c;m[c.toLowerCase()]=c;if(!m[t])m[t]=c;if(!m[n])m[n]=c});return m})();
function resoudre(t){t=String(t||"").trim();return IDX[t.toLowerCase()]||null}
var num=function(id){var v=parseFloat(String(($(id)||{}).value||"").replace(",","."));return isFinite(v)?v:null};

function formPosition(p,pre){
  pre=pre||{};var edit=!!p,code=p?p.code:(pre.code||"");
  var lib=code?(D.noms[code]?NOM(code)+" ("+TICK(code)+")":code):"";
  var opts=Object.keys(D.noms).map(function(c){return '<option value="'+esc(NOM(c)+" ("+TICK(c)+")")+'">'}).join("");
  var h='<h2>'+(edit?"Modifier la position":"Ajouter une position")+'</h2><p class="aide" style="margin:0">Saisis ce que tu as réellement payé, en euros ou dans la monnaie de cotation.</p><form id="fp" novalidate><div class="champs">'+
   '<div class="champ large"><label for="f-code">Action</label><input id="f-code" list="dl" autocomplete="off" placeholder="Nom ou ticker (par exemple Engie, AAPL)" value="'+esc(lib)+'"'+((edit||pre.code)?" readonly":"")+'><datalist id="dl">'+opts+'</datalist></div>'+
   '<div class="champ g-nat" hidden><label for="f-natdev">Devise de cotation</label><select id="f-natdev">'+Object.keys(DEVN).map(optDev).join("")+'</select></div>'+
   '<div class="champ"><label for="f-qty">Quantité</label><input id="f-qty" type="number" step="any" min="0" inputmode="decimal" value="'+(p?p.qty:"")+'"></div>'+
   '<div class="champ"><label for="f-px">Prix payé par action</label><input id="f-px" type="number" step="any" min="0" inputmode="decimal" value="'+(p&&p.saisi!=null?p.saisi:"")+'"></div>'+
   '<div class="champ g-dev" hidden><label for="f-dev">Devise du prix payé</label><select id="f-dev"><option value="€">€ (euros)</option><option value="$">$ (dollars)</option></select></div>'+
   '<div class="champ g-taux" hidden><label for="f-taux">Taux (1 € = … <span class="u-tx"></span>)</label><input id="f-taux" type="number" step="any" min="0" inputmode="decimal" value=""></div>'+
   '<div class="champ"><label for="f-date">Date d\'achat</label><input id="f-date" type="date" value="'+(p?p.date:today())+'"></div>'+
   '<div class="champ"><label for="f-frais">Frais d\'achat (€, facultatif)</label><input id="f-frais" type="number" step="any" min="0" inputmode="decimal" value="'+(p&&p.frais?p.frais:"")+'"></div>'+
   '<div class="champ"><label for="f-stop">Stop <span class="u-nat"></span></label><input id="f-stop" type="number" step="any" min="0" inputmode="decimal" value="'+(p&&p.stop!=null?p.stop:(pre.stop!=null?pre.stop.toFixed(pre.stop<5?3:2):""))+'"></div>'+
   '<div class="champ"><label for="f-obj">Objectif <span class="u-nat"></span></label><input id="f-obj" type="number" step="any" min="0" inputmode="decimal" value="'+(p&&p.obj!=null?p.obj:(pre.obj!=null?pre.obj.toFixed(pre.obj<5?3:2):""))+'"></div>'+
   '<div class="champ g-man large" hidden><label for="f-man">Dernier cours connu (cette action n\'est pas suivie par le scanner)</label><input id="f-man" type="number" step="any" min="0" inputmode="decimal" value="'+(p&&p.manuel!=null?p.manuel:"")+'"></div>'+
   champCom("f-note","Commentaire d'achat (facultatif)",p?p.note:"",PH_ACHAT)+
   '</div><div class="recap" id="f-recap" aria-live="polite"></div><p class="erreur" id="f-err" role="alert"></p><div class="pied">'+
   (edit?'<button type="button" class="btn danger" data-act="suppr-pos" data-id="'+p.id+'" style="margin-right:auto">Supprimer la position</button>':"")+
   '<button type="button" class="btn" data-act="fermer">Annuler</button><button type="submit" class="btn pri">Enregistrer</button></div></form>';
  ouvrir(h,function(){
    if(p&&!D.noms[p.code])$("#f-natdev").value=p.dev;
    var ndVu="";
    function etat(){
      var txt=$("#f-code").value,c=resoudre(txt)||txt.trim().toUpperCase(),connu=!!D.noms[c],nd=connu?dev(c):($("#f-natdev").value||dev(c));
      $(".g-nat").hidden=connu||!c;$(".g-man").hidden=connu||!c;$(".g-dev").hidden=nd==="€";$(".g-taux").hidden=nd==="€";
      if(nd!==ndVu){     /* la monnaie de cotation change : adapter le choix de devise et le taux proposé */
        ndVu=nd;var mien=p&&p.dev===nd,t=mien&&p.taux?p.taux:(nd==="€"?null:txDe(nd));
        $("#f-dev").innerHTML=optDev("€")+(nd==="€"?"":optDev(nd));$("#f-dev").value=mien&&p.devSaisie===nd?nd:"€";
        $("#f-taux").value=t?(mien&&p.taux?t:t.toFixed(4)):"";$(".u-tx").textContent=nd;
      }
      $$(".u-nat").forEach(function(s){s.textContent="(en "+nd+")"});
      return {c:c,connu:connu,nd:nd};
    }
    function calc(){
      var e=etat(),qty=num("#f-qty"),px=num("#f-px"),tx=num("#f-taux"),fr=num("#f-frais")||0,st=num("#f-stop"),ob=num("#f-obj"),dvs=e.nd!=="€"?$("#f-dev").value:"€",pru=null,nat=null;
      if(px>0){if(e.nd==="€"){pru=nat=px}else if(dvs==="€"){pru=px;if(tx>0)nat=px*tx}else{nat=px;if(tx>0)pru=px/tx}}
      var l=[];
      if(e.nd!=="€"&&nat!=null)l.push("Niveau d'achat sur ProRealTime : <b>"+nf(nat)+" "+e.nd+"</b>");
      if(pru!=null&&qty>0)l.push("Prix de revient : <b>"+eur(pru)+"</b> par action, <b>"+eur(pru*qty+fr)+"</b> au total frais compris");
      if(nat!=null&&st!=null&&ob!=null){
        if(nat<=st)l.push('<span class="perte">Ton prix est au niveau du stop ou en dessous.</span>');
        else if(nat>=ob)l.push('<span class="perte">Ton prix est au niveau de l\'objectif ou au-dessus : plus de gain visé.</span>');
        else{var r=(ob-nat)/nat*100,k=(nat-st)/nat*100;l.push("Risque <b>−"+nf(k,1)+" %</b>, gain visé <b>+"+nf(r,1)+" %</b>, gain/risque "+rr(r/k))}
      }
      $("#f-recap").innerHTML=l.length?l.join("<br>"):"Renseigne la quantité et le prix payé pour voir le calcul.";
      return {e:e,qty:qty,px:px,tx:tx,fr:fr,st:st,ob:ob,dvs:dvs,pru:pru,nat:nat};
    }
    $$("#fp input,#fp select").forEach(function(i){i.addEventListener("input",calc);i.addEventListener("change",calc)});
    calc();
    $("#fp").addEventListener("submit",function(ev){
      ev.preventDefault();var r=calc(),err=$("#f-err");err.textContent="";
      if(!r.e.c)return void(err.textContent="Choisis une action.");
      if(!(r.qty>0))return void(err.textContent="Entre une quantité supérieure à 0.");
      if(!(r.px>0))return void(err.textContent="Entre le prix payé par action.");
      if(r.pru==null||r.nat==null)return void(err.textContent="Entre le taux de change pour convertir le prix.");
      var date=$("#f-date").value;if(!date)return void(err.textContent="Entre la date d'achat.");
      if((r.st!=null)!==(r.ob!=null))return void(err.textContent="Renseigne le stop et l'objectif ensemble, ou aucun des deux.");
      var man=num("#f-man");
      var pos={id:p?p.id:uid(),code:r.e.c,nom:r.e.connu?NOM(r.e.c):r.e.c,tick:r.e.connu?TICK(r.e.c):r.e.c.replace(/\.PA$/,""),dev:r.e.nd,qty:r.qty,pru:r.pru,pruNat:r.nat,
        saisi:r.px,devSaisie:r.dvs,taux:r.e.nd!=="€"?(r.tx||null):null,date:date,frais:r.fr,stop:r.st,obj:r.ob,manuel:r.e.connu?null:man,note:lireCom("#f-note")};
      if(p)P.positions=P.positions.map(function(x){return x.id===p.id?pos:x});else P.positions.push(pos);
      var ok=sauver();fermer();if(!ok)alert("Impossible d'enregistrer sur cet appareil (navigation privée ?).");
      if(S.tab!=="portefeuille")location.hash="#portefeuille";else render();
    });
  });
}
function formVente(p){
  var h='<h2>Vendre '+esc(p.nom||NOM(p.code))+'</h2><p class="aide" style="margin:0">Position : '+nf(p.qty,p.qty%1?2:0)+' actions à '+eur(p.pru)+' de prix de revient.</p><form id="fv" novalidate><div class="champs">'+
   '<div class="champ"><label for="v-qty">Quantité vendue</label><input id="v-qty" type="number" step="any" min="0" inputmode="decimal" value="'+p.qty+'"></div>'+
   '<div class="champ"><label for="v-px">Prix de vente par action</label><input id="v-px" type="number" step="any" min="0" inputmode="decimal"></div>'+
   (p.dev!=="€"?'<div class="champ"><label for="v-dev">Devise du prix de vente</label><select id="v-dev">'+optDev("€")+optDev(p.dev)+'</select></div><div class="champ"><label for="v-taux">Taux (1 € = … '+p.dev+')</label><input id="v-taux" type="number" step="any" min="0" inputmode="decimal" value="'+(txDe(p.dev)?txDe(p.dev).toFixed(4):(p.taux||""))+'"></div>':"")+
   '<div class="champ"><label for="v-date">Date de vente</label><input id="v-date" type="date" value="'+today()+'"></div>'+
   '<div class="champ"><label for="v-frais">Frais de vente (€, facultatif)</label><input id="v-frais" type="number" step="any" min="0" inputmode="decimal"></div>'+
   champCom("v-note","Commentaire de vente (facultatif)","",PH_VENTE)+'</div>'+(p.note?blocCom("Rappel de ton commentaire d'achat",p.note)+'<br>':"")+
   '<div class="recap" id="v-recap" aria-live="polite"></div><p class="erreur" id="v-err" role="alert"></p><div class="pied"><button type="button" class="btn" data-act="fermer">Annuler</button><button type="submit" class="btn pri">Enregistrer la vente</button></div></form>';
  ouvrir(h,function(){
    function calc(){
      var q=num("#v-qty"),px=num("#v-px"),fr=num("#v-frais")||0,dv=p.dev!=="€"?$("#v-dev").value:"€",tx=p.dev!=="€"?num("#v-taux"):1,ve=null;
      if(px>0){if(dv==="€")ve=px;else if(tx>0)ve=px/tx}
      var out=null;
      if(ve!=null&&q>0&&q<=p.qty+1e-9){var fa=(p.frais||0)*q/p.qty,cost=p.pru*q+fa,pnl=ve*q-fr-cost;out={ve:ve,q:q,fa:fa,fr:fr,cost:cost,pnl:pnl,pct:cost?pnl/cost*100:0};
        $("#v-recap").innerHTML="Vendu "+eur(ve*q)+" pour "+eur(cost)+" de coût d'achat : <b class=\""+cl(pnl)+"\">"+eurS(pnl)+" ("+pc(out.pct)+")</b>"}
      else $("#v-recap").textContent="Renseigne la quantité et le prix de vente pour voir le résultat.";
      return {out:out,q:q,px:px,tx:tx};
    }
    $$("#fv input,#fv select").forEach(function(i){i.addEventListener("input",calc);i.addEventListener("change",calc)});calc();
    $("#fv").addEventListener("submit",function(ev){
      ev.preventDefault();var r=calc(),err=$("#v-err");err.textContent="";
      if(!(r.q>0)||r.q>p.qty+1e-9)return void(err.textContent="La quantité vendue doit être comprise entre 0 et "+nf(p.qty,p.qty%1?2:0)+".");
      if(!r.out)return void(err.textContent=p.dev!=="€"?"Entre le prix de vente et, si besoin, le taux de change.":"Entre le prix de vente par action.");
      var date=$("#v-date").value;if(!date)return void(err.textContent="Entre la date de vente.");
      P.trades.push({id:uid(),code:p.code,nom:p.nom||NOM(p.code),tick:p.tick,dev:p.dev,qty:r.q,pru:p.pru,vente:r.out.ve,dateAchat:p.date,dateVente:date,
        frais:r.out.fa+r.out.fr,pnl:r.out.pnl,pnlPct:r.out.pct,noteAchat:p.note||"",noteVente:lireCom("#v-note")});
      var reste=p.qty-r.q;
      if(reste<=1e-9)P.positions=P.positions.filter(function(x){return x.id!==p.id});
      else P.positions=P.positions.map(function(x){if(x.id!==p.id)return x;var y=Object.assign({},x);y.qty=reste;y.frais=(x.frais||0)-r.out.fa;return y});
      var ok=sauver();fermer();if(!ok)alert("Impossible d'enregistrer sur cet appareil (navigation privée ?).");render();
    });
  });
}
/* alertes iPhone : liste (code, stop et date d'achat seulement, ni quantité ni montant) rangée dans le secret GitHub POSITIONS.
   Avec une clé GitHub enregistrée sur cet appareil, la page l'envoie elle-même, chiffrée, à chaque changement. */
var CLE_AL="alertes_iphone_ha",CLE_GH="cle_github_ha";
var ENVOI={busy:false,err:null,tm:null};
function lireLS(k){try{return localStorage.getItem(k)}catch(e){return null}}
function cleGH(){return window.nacl&&window.BigInt?lireLS(CLE_GH):null}
function texteAlertes(){return JSON.stringify(P.positions.filter(function(p){return p.stop!=null&&p.date&&!autreDev(p)}).map(function(p){return {c:p.code,s:p.stop,d:p.date}}).sort(function(a,b){return a.c<b.c?-1:a.c>b.c?1:a.d<b.d?-1:a.d>b.d?1:a.s-b.s}))}
/* BLAKE2b, 24 octets : nonce du chiffrement attendu par GitHub (crypto_box_seal de libsodium) */
function blake24(m){
  var B=BigInt,M64=(B(1)<<B(64))-B(1),IV=["6a09e667f3bcc908","bb67ae8584caa73b","3c6ef372fe94f82b","a54ff53a5f1d36f1","510e527fade682d1","9b05688c2b3e6c1f","1f83d9abfb41bd6b","5be0cd19137e2179"].map(function(x){return B("0x"+x)});
  var SG=["0123456789abcdef","ea489fd61c02b753","b8c052fdae367194","7931dcbe265a40f8","905724afe1bc683d","2c6a0b834d75fe19","c51fed4a0763928b","db7ec13950f4862a","6fe9b308c2d714a5","a2847615fb9e3cd0"];
  var h=IV.slice();h[0]^=B(0x01010000^24);
  var v=h.concat(IV);v[12]^=B(m.length);v[14]^=M64;
  var w=[];for(var i=0;i<16;i++){var x=B(0);for(var j=7;j>=0;j--)x=(x<<B(8))|B(m[i*8+j]||0);w.push(x)}
  function rot(x,n){return ((x>>B(n))|(x<<B(64-n)))&M64}
  function G(a,b,c,d,x,y){v[a]=(v[a]+v[b]+x)&M64;v[d]=rot(v[d]^v[a],32);v[c]=(v[c]+v[d])&M64;v[b]=rot(v[b]^v[c],24);v[a]=(v[a]+v[b]+y)&M64;v[d]=rot(v[d]^v[a],16);v[c]=(v[c]+v[d])&M64;v[b]=rot(v[b]^v[c],63)}
  for(var r=0;r<12;r++){var s=SG[r%10].split("").map(function(c){return w[parseInt(c,16)]});
    G(0,4,8,12,s[0],s[1]);G(1,5,9,13,s[2],s[3]);G(2,6,10,14,s[4],s[5]);G(3,7,11,15,s[6],s[7]);
    G(0,5,10,15,s[8],s[9]);G(1,6,11,12,s[10],s[11]);G(2,7,8,13,s[12],s[13]);G(3,4,9,14,s[14],s[15])}
  var o=new Uint8Array(24);for(var k=0;k<24;k++)o[k]=Number(((h[k>>3]^v[k>>3]^v[(k>>3)+8])>>B(8*(k&7)))&B(255));
  return o;
}
function chiffrer(texte,cle64){
  var pub=Uint8Array.from(atob(cle64),function(c){return c.charCodeAt(0)}),e=nacl.box.keyPair(),j=new Uint8Array(64);
  j.set(e.publicKey);j.set(pub,32);
  var c=nacl.box(new TextEncoder().encode(texte),blake24(j),pub,e.secretKey),o=new Uint8Array(32+c.length);
  o.set(e.publicKey);o.set(c,32);return btoa(String.fromCharCode.apply(null,o));
}
function gh(cle,methode,chemin,corps){
  return fetch("https://api.github.com/repos/"+DEPOT+"/actions/"+chemin,{method:methode,cache:"no-store",headers:{Authorization:"Bearer "+cle,Accept:"application/vnd.github+json"},body:corps?JSON.stringify(corps):undefined})
    .then(function(r){if(!r.ok)throw new Error("http "+r.status);return r.status===204?null:r.text().then(function(t){return t?JSON.parse(t):null})});
}
function envoyerListe(cle,texte,test){
  return gh(cle,"GET","secrets/public-key").then(function(k){return gh(cle,"PUT","secrets/POSITIONS",{encrypted_value:chiffrer(texte,k.key),key_id:k.key_id})})
    .then(function(){return gh(cle,"POST","workflows/prix.yml/dispatches",{ref:"main",inputs:{test:test?"true":"false"}})})
    .then(function(){try{localStorage.setItem(CLE_AL,texte)}catch(e){}});
}
function erreurGH(e){
  var m=String(e&&e.message);
  if(m==="http 401")return "la clé GitHub est expirée, supprimée ou mal copiée.";
  if(m==="http 403"||m==="http 404")return "la clé GitHub n'a pas les bons droits. Il faut le dépôt bourse, avec Actions et Secrets en « Read and write ».";
  return "GitHub ne répond pas ou la connexion est coupée.";
}
function envoiAuto(){
  var cle=cleGH(),t=texteAlertes();
  if(!cle||ENVOI.busy||t===lireLS(CLE_AL))return;
  ENVOI.busy=true;
  envoyerListe(cle,t,false).then(function(){ENVOI.err=null},function(e){ENVOI.err=erreurGH(e)}).then(function(){
    ENVOI.busy=false;majBandeauAl();
    if(!ENVOI.err&&texteAlertes()!==t)planifierEnvoi();      /* un changement est arrivé pendant l'envoi */
  });
}
function planifierEnvoi(){if(!cleGH())return;clearTimeout(ENVOI.tm);ENVOI.tm=setTimeout(envoiAuto,1500)}
function bandeauAlertes(){
  var t=lireLS(CLE_AL),b=function(x,l){return '<div class="alerte-s" role="status"><span>'+x+'</span><button type="button" class="btn petit pri" data-act="alertes">'+l+'</button></div>'};
  if(cleGH())return ENVOI.err?b("Alertes iPhone pas à jour : "+esc(ENVOI.err),"Corriger"):"";
  if(t===null||t===texteAlertes())return "";
  return b("Tes actions ou tes stops ont changé : la liste des alertes iPhone n'est plus à jour.","Mettre à jour");
}
function majBandeauAl(){var z=$("#al-bandeau");if(z)z.innerHTML=bandeauAlertes()}
function formAlertes(){
  var g="https://github.com/"+DEPOT,cle=cleGH(),lien=function(u,t){return '<a class="lien" href="'+u+'" target="_blank" rel="noopener">'+t+'</a>'};
  var nk="https://github.com/settings/personal-access-tokens/new?name=Alertes%20bourse&description=Alertes%20iPhone%20du%20tableau%20de%20bord&expires_in=365&actions=write&secrets=write";
  var sans=P.positions.filter(function(p){return p.stop==null}).length;
  var h='<h2>Alertes iPhone</h2><p class="aide" style="margin:0">Une notification quand un stop est atteint, ou le matin quand les règles 2027 demandent de vendre, même page fermée.</p>';
  if(cle){
    h+='<p>'+(ENVOI.err?'<span class="perte">Dernier envoi raté : '+esc(ENVOI.err)+'</span>':(texteAlertes()===lireLS(CLE_AL)?"<b>Envoi automatique actif.</b> La liste est à jour.":"<b>Envoi automatique actif.</b> Envoi en cours…"))+'</p><p class="aide">Chaque achat, vente ou changement de stop fait sur cet appareil est envoyé tout seul.</p>';
  }
  if(!cle||ENVOI.err){
    h+='<p style="margin-bottom:4px"><b>'+(cle?"Remplacer la clé":"Envoi automatique")+'</b></p><ol style="padding-left:20px;line-height:1.7;margin-top:0"><li>Ouvre '+lien(nk,"Nouvelle clé GitHub")+'.</li><li>Dans « Repository access », choisis <b>Only select repositories</b>, puis <b>bourse</b>.</li><li>Dans « Permissions », vérifie que <b>Actions</b> et <b>Secrets</b> sont en « Read and write ».</li><li>Clique sur <b>Generate token</b>, puis copie la clé.</li><li>Colle-la ici, puis appuie sur <b>Activer</b>.</li></ol>'+
      '<div class="champ large"><label for="al-cle">Clé GitHub (gardée seulement dans ce navigateur)</label><input id="al-cle" type="password" autocomplete="off" autocapitalize="off" spellcheck="false"></div>';
  }
  h+='<p class="erreur" id="al-err" role="alert"></p>'+(sans?'<p class="aide">'+sans+' position'+(sans>1?"s":"")+' sans stop : pas d\'alerte possible.</p>':"");
  if(!cle)h+='<details><summary>Sans clé : copier la liste à la main</summary><ol style="padding-left:20px;line-height:1.7"><li>Appuie sur <b>Copier la liste</b>.</li><li>Ouvre '+lien(g+"/settings/secrets/actions/POSITIONS","le secret POSITIONS")+' et colle la liste, ou crée-le avec '+lien(g+"/settings/secrets/actions/new","Nouveau secret")+'.</li><li>Ouvre '+lien(g+"/actions/workflows/prix.yml","Prix en direct")+' et appuie sur <b>Run workflow</b>.</li></ol>'+
    '<div class="champ large"><label for="al-t">Liste (actions, stops et dates d\'achat)</label><textarea id="al-t" readonly rows="3" spellcheck="false">'+esc(texteAlertes())+'</textarea></div><button type="button" class="btn petit" data-act="al-copier">Copier la liste</button></details>';
  h+='<div class="pied"><button type="button" class="btn" data-act="fermer">Fermer</button>'+(cle?'<button type="button" class="btn danger" data-act="al-retirer">Retirer la clé</button>':"")+(!cle||ENVOI.err?'<button type="button" class="btn pri" data-act="al-activer">Activer</button>':'<button type="button" class="btn pri" data-act="al-test">Envoyer un test</button>')+'</div>';
  ouvrir(h);
}
function connecterCle(b,cle,neuve){
  var er=$("#al-err"),t=texteAlertes(),lab=b.textContent;er.textContent="";
  if(!cle)return void(er.textContent="Colle d'abord la clé GitHub.");
  if(!window.nacl||!window.BigInt)return void(er.textContent="Ce navigateur ne permet pas l'envoi automatique.");
  if(neuve&&t==="[]")return void(er.textContent="Aucune position avec un stop sur cet appareil. Active l'envoi sur l'appareil où tu saisis tes achats.");
  if(ENVOI.busy)return void(er.textContent="Un envoi est en cours, réessaie dans quelques secondes.");
  ENVOI.busy=true;b.disabled=true;b.textContent="Envoi…";
  envoyerListe(cle,t,true).then(function(){
    if(neuve)try{localStorage.setItem(CLE_GH,cle)}catch(e){}
    ENVOI.busy=false;ENVOI.err=null;majBandeauAl();formAlertes();
    $("#al-err").innerHTML='<span class="gain">C\'est envoyé. « Test réussi » doit arriver sur ton iPhone dans une à deux minutes.</span>';
  },function(e){ENVOI.busy=false;b.disabled=false;b.textContent=lab;er.textContent="Envoi impossible : "+erreurGH(e)});
}
function formIO(){
  var s=lireSauv();
  ouvrir('<h2>Exporter ou importer</h2><p class="aide" style="margin:0">Pour sauvegarder ton portefeuille ou le retrouver sur un autre appareil, télécharge un fichier ou copie le texte. Pour importer, choisis un fichier de sauvegarde ou colle un texte exporté : il remplace les données de cet appareil (positions, trades et objectif '+ANNEE+').</p>'+
    '<div class="champs"><div class="champ large"><label for="io-f">Importer depuis un fichier de sauvegarde</label><input id="io-f" type="file" accept=".json,application/json,text/plain"></div>'+
    '<div class="champ large"><label for="io-t">Portefeuille (texte)</label><textarea id="io-t" spellcheck="false">'+esc(JSON.stringify(P))+'</textarea>'+(s?'<small>Dernière sauvegarde : le '+new Date(s.t).toLocaleDateString("fr-FR")+'.</small>':'<small>Aucune sauvegarde enregistrée sur cet appareil.</small>')+'</div></div><p class="erreur" id="io-err" role="alert"></p>'+
    '<div class="pied"><button type="button" class="btn" data-act="fermer">Fermer</button><button type="button" class="btn" data-act="telecharger">Télécharger</button><button type="button" class="btn" data-act="io-copier">Copier</button><button type="button" class="btn pri" data-act="io-importer">Importer ce texte</button></div>',function(){
    $("#io-f").addEventListener("change",function(){var f=this.files&&this.files[0];if(!f)return;var r=new FileReader();r.onload=function(){$("#io-t").value=String(r.result||"")};r.readAsText(f)});
  });
}

/* actions */
document.addEventListener("click",function(e){
  var b=e.target.closest("[data-act]");if(!b)return;var a=b.getAttribute("data-act"),id=b.getAttribute("data-id");
  if(a==="aller"){var t=b.getAttribute("data-t");if(location.hash==="#"+t)route();else location.hash="#"+t;return}
  if(a==="ind"){S.ind=b.getAttribute("data-v");$$("[data-act=ind]").forEach(function(x){x.setAttribute("aria-pressed",String(x===b))});listes();return}
  if(a==="copier"){var t2=b.getAttribute("data-t"),lab=b.textContent;
    var fin=function(){b.textContent="Copié";setTimeout(function(){b.textContent=lab},1400)};
    if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(t2).then(fin,function(){window.prompt("Copie le ticker :",t2)});else window.prompt("Copie le ticker :",t2);return}
  if(a==="live"){actualiser();return}
  if(a==="perf"){S.perf=b.getAttribute("data-v");render();return}
  if(a==="sv"){S.sv=b.getAttribute("data-v");render();return}
  if(a==="essai-cap"){var v=prompt("Capital pour l'essai, en euros :",String(capEssai()||""));if(v!==null){try{localStorage.setItem("essai_cap_ha",String(parseFloat(String(v).replace(/\s/g,"").replace(",","."))||""))}catch(e){}render()}return}
  if(a==="idx"){S.idx=b.getAttribute("data-v");render();return}
  if(a==="telecharger"){telecharger();return}
  if(a==="obj-depart"){formDepart();return}
  if(a==="releve"){formReleve(b.getAttribute("data-m"));return}
  if(a==="releve-suppr"){var kk=b.getAttribute("data-m");if(confirm("Supprimer ce relevé ?")){delete P.obj27.releves[kk];sauver();fermer();render()}return}
  if(a==="theme"){changerTheme();return}
  if(a==="fermer"){fermer();return}
  if(a==="ajout"){var c=b.getAttribute("data-code"),s=c&&D.signaux.filter(function(x){return x.c===c})[0];formPosition(null,s?{code:c,stop:s.stop,obj:s.obj}:{});return}
  if(a==="modifier"){var p=P.positions.filter(function(x){return x.id===id})[0];if(p)formPosition(p);return}
  if(a==="vendre"){var p2=P.positions.filter(function(x){return x.id===id})[0];if(p2)formVente(p2);return}
  if(a==="commenter"){formCom(id);return}
  if(a==="suppr-pos"){if(confirm("Supprimer cette position ? Elle ne sera pas comptée comme un trade.")){P.positions=P.positions.filter(function(x){return x.id!==id});sauver();fermer();render()}return}
  if(a==="suppr-trade"){if(confirm("Supprimer ce trade du journal ?")){P.trades=P.trades.filter(function(x){return x.id!==id});sauver();render()}return}
  if(a==="export"){formIO();return}
  if(a==="alertes"){formAlertes();return}
  if(a==="al-activer"){connecterCle(b,$("#al-cle").value.trim(),true);return}
  if(a==="al-test"){connecterCle(b,cleGH(),false);return}
  if(a==="al-retirer"){if(confirm("Retirer la clé de ce navigateur ? La liste ne sera plus envoyée automatiquement.")){try{localStorage.removeItem(CLE_GH)}catch(x){}ENVOI.err=null;fermer();render()}return}
  if(a==="al-copier"){var tl=$("#al-t");tl.select();try{document.execCommand("copy")}catch(x){}if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(tl.value).catch(function(){});try{localStorage.setItem(CLE_AL,tl.value)}catch(x){}b.textContent="Copié";render();return}
  if(a==="io-copier"){var ta=$("#io-t");ta.select();try{document.execCommand("copy")}catch(x){}if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(ta.value);noterSauv();b.textContent="Copié";return}
  if(a==="io-importer"){
    var er=$("#io-err");er.textContent="";var o;
    try{o=JSON.parse($("#io-t").value)}catch(x){er.textContent="Ce texte n'est pas un portefeuille exporté valide.";return}
    if(!o||!Array.isArray(o.positions)||!Array.isArray(o.trades)){er.textContent="Ce texte n'est pas un portefeuille exporté valide.";return}
    if(!confirm("Remplacer le portefeuille de cet appareil par ces données ("+o.positions.length+" position(s), "+o.trades.length+" trade(s)) ?"))return;
    P={positions:o.positions,trades:o.trades};if(o.obj27&&o.obj27.depart)P.obj27=o.obj27;sauver();fermer();render();
  }
});
document.addEventListener("DOMContentLoaded",function(){});
dlgInit();
function dlgInit(){
  dlg=$("#dlg");
  var dep=null;dlg.addEventListener("pointerdown",function(e){dep=e.target});
  dlg.addEventListener("click",function(e){if(e.target===dlg&&dep===dlg)fermer()});   /* sélectionner du texte jusqu'au bord ne ferme pas la fenêtre */
}
chrome();majTheme();
window.addEventListener("hashchange",route);
function verifierMaj(){
  if(location.protocol.indexOf("http")!==0||!window.fetch)return;
  fetch(location.pathname+"?v="+Date.now(),{cache:"no-store"}).then(function(r){return r.text()}).then(function(t){
    var m=t.match(/"maj":"([^"]+)"/);if(!m||m[1]===D.maj||$("#maj-bandeau"))return;
    var b=document.createElement("div");b.id="maj-bandeau";b.setAttribute("role","status");
    b.innerHTML='<span>Une version plus récente de la page est disponible.</span><button type="button" class="btn petit pri" id="maj-go">Actualiser</button>';
    document.body.appendChild(b);
    $("#maj-go").addEventListener("click",function(){location.replace(location.pathname+"?v="+Date.now()+location.hash)});
  }).catch(function(){});
}
window.verifierMaj=verifierMaj;verifierMaj();
var lw=innerWidth,rt=null;window.addEventListener("resize",function(){clearTimeout(rt);rt=setTimeout(function(){if(Math.abs(innerWidth-lw)>40&&(S.tab==="performance"||S.tab==="apercu"||S.tab==="simulateur")&&!($("#dlg")||{}).open){lw=innerWidth;render()}},200)});
route();
/* cours relus à chaque ouverture ou rechargement, et au retour sur la page (icône de l'iPhone, changement d'onglet) */
actualiser(true);planifierEnvoi();      /* envoi repris s'il avait raté */
function retour(){if(document.visibilityState!=="hidden")planifierEnvoi();if(document.visibilityState!=="hidden"&&Date.now()-(LIVE.essai||0)>60000)actualiser(true)}
document.addEventListener("visibilitychange",retour);window.addEventListener("pageshow",retour);
/* page laissée ouverte à minuit : « Sur la séance » repart de 0 */
var jourVu=jourParis(Date.now()/1000);
setInterval(function(){var j=jourParis(Date.now()/1000);if(j!==jourVu){jourVu=j;actualiser(true)}},30000);
})();
"""

PAGE = r"""<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="dark light">
<meta name="theme-color" content="#0c1322">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Scanner HA">
<link rel="apple-touch-icon" href="data:image/png;base64,@@ICONE@@">
<title>Scanner Heikin Ashi</title>
<script>try{var t=localStorage.getItem("theme_ha2");if(t==="light")document.documentElement.setAttribute("data-theme",t)}catch(e){}</script>
<style>@@POLICE@@@@CSS@@</style></head><body>
<header class="haut" id="haut"></header>
<main class="main" id="vue"><p class="aide">Chargement… Cette page nécessite JavaScript.</p></main>
<footer class="bas" id="bas"></footer>
<nav class="tabbar" id="tabbar" aria-label="Sections"></nav>
<div class="tip" id="tip" hidden></div><dialog id="dlg"></dialog>
<script>window.DATA=@@DATA@@;</script>
<script>@@NACL@@</script>
<script>@@JS@@</script></body></html>
"""

ICONE = "iVBORw0KGgoAAAANSUhEUgAAALQAAAC0CAIAAACyr5FlAAACOUlEQVR4Xu3dMU5CQRRA0cG4AEoqa9fnQlyftSsxBmPUaMgVDTOfcyoaixle7sAncXb7w/2A79zYFn5iODAcdMqBctApB8pBpxwoB51yoBx0yoFy0CkHykGnHCgHnXKgHHTKgXLQKQfKQaccKAedcqAcdMqBctApB8pBpxwoB91t/5PNen58Oq7t7sF/O3rlWHnzPhljfHp9zQwHPnPQKQfKQaccKAedcqAcdMqBctApB8pBpxwoB51yoBx0yoFy0CkHykGnHCgHnXKgHHTKgXLQKQfKQaccKAedcqAcdMqBctApB8pBpxwoB51yoBx0yoFy0CkHykGnHCgHnXKgHHS7/WGNW4k+XpazAUtcBrXGsbKxyVjlMqgFhmN7k3E0/7pmH475d/Ack69u6uGYfO/+xMxrnHo4uCzDgeccdMrBmuVY4knRmWZe4+zlmHnvzjf56mYfjjFm38Ffm3wyxlhhODY5H/NPxhjr/PD23748jFrizftvCxwrXIrhYM2vslyWcqAcdMqBctApB8pBpxwoB51yoBx0yoFy0CkHykGnHCgHnXKgHHTKgXLQKQfKQaccKAedcqAcdMqBctApB8pBpxwoB51yoBx0yoFy0CkHykGnHCgHnXKgHHTKgXLQKQfKccrH23fcxHO02x/uT+0bV8qxgmOFTjlQDjrlQDnolAPloFMOlINOOVAOOuVAOeiUA+WgUw6Ug045UA465UA56JQD5aBTDpSDTjlQDjrlQDnolAPloHsBeZQppzg/4hkAAAAASUVORK5CYII="


DIAG = {}


def _telecharger_lot(yf, lot, periode):
    """Télécharge un lot de codes et renvoie {code: bougies terminées} (la bougie du jour est ignorée)."""
    brut = yf.download(lot, period=periode, interval="1d", group_by="ticker", auto_adjust=False, progress=False)
    sortie = {}
    for code in lot:
        try:
            df = brut[code][["Open", "High", "Low", "Close"]].dropna()
        except KeyError:
            continue
        if code == "SJM":                      # trace de contrôle (voir les lignes VERIFICATION)
            DIAG["SJM_" + periode] = [(f"{d:%d/%m}", round(float(c), 2)) for d, c in df.Close.tail(3).items()]
        sortie[code] = df[df.index.date < dt.date.today()]
    return sortie


def _reconstruire(h, apres):
    """Bougies journalières reconstruites à partir des bougies horaires, pour les séances terminées
    postérieures à `apres` (au moins 6 bougies horaires dans la journée, sinon on ne garde pas la journée)."""
    h = h.dropna()
    if h.empty:
        return None
    jours = pd.Index(h.index.date)
    g = h.groupby(jours)
    d = pd.DataFrame({"Open": g.Open.first(), "High": g.High.max(), "Low": g.Low.min(), "Close": g.Close.last(),
                      "n": g.Close.count()})
    d.index = pd.to_datetime(d.index)
    d = d[(d.index > pd.Timestamp(apres)) & (d.index.date < dt.date.today()) & (d.n >= 6)]
    return d[["Open", "High", "Low", "Close"]]


def _par_marche(codes):
    """Chaque Bourse est téléchargée séparément : fuseaux horaires et calendriers différents."""
    return [g for g in ([c for c in codes if marche(c) == m] for m in MARCHES) if g]


def telecharger(codes):
    try:
        import yfinance as yf
    except ImportError:
        sys.exit("Module manquant : pip install yfinance pandas")
    donnees = {}
    for groupe in _par_marche(codes):
        for i in range(0, len(groupe), 150):          # par lots, pour ne pas surcharger Yahoo
            for code, df in _telecharger_lot(yf, groupe[i:i + 150], HISTORIQUE).items():
                if len(df) >= 70:
                    donnees[code] = df
    # rattrapage : actions dont la dernière bougie est en retard sur les autres, on redemande le dernier mois
    if donnees:
        ref = max(df.index[-1] for df in donnees.values())
        retard = [c for c, df in donnees.items() if df.index[-1] < ref]
        DIAG["retard_avant"] = len(retard)
        for groupe in _par_marche(retard):
            for i in range(0, len(groupe), 150):
                try:
                    neuf = _telecharger_lot(yf, groupe[i:i + 150], "1mo")
                except Exception:
                    continue
                for code, df2 in neuf.items():
                    extra = df2[df2.index > donnees[code].index[-1]]
                    if len(extra):
                        donnees[code] = pd.concat([donnees[code], extra])
        DIAG["retard_apres_jour"] = sum(1 for df in donnees.values() if df.index[-1] < ref)
        # Yahoo saute parfois une séance dans ses données quotidiennes : on la reconstitue avec les bougies horaires
        encore = [c for c, df in donnees.items() if df.index[-1] < ref]
        DIAG["reconstruites"] = 0
        for i in range(0, len(encore), 100):
            lot = encore[i:i + 100]
            try:
                brut = yf.download(lot, period="5d", interval="1h", group_by="ticker", auto_adjust=False, progress=False)
            except Exception:
                continue
            for code in lot:
                try:
                    extra = _reconstruire(brut[code][["Open", "High", "Low", "Close"]], donnees[code].index[-1])
                except KeyError:
                    continue
                if extra is not None and len(extra):
                    donnees[code] = pd.concat([donnees[code], extra])
                    DIAG["reconstruites"] += 1
        DIAG["retard_apres"] = sum(1 for df in donnees.values() if df.index[-1] < ref)
    return donnees


# ---------------------------------------------------------------------------------------------
# Simulateur : un portefeuille fictif qui applique mécaniquement la méthode, séance après séance.
# Il est recalculé en entier à chaque mise à jour de la page à partir des cours (résultat identique
# tant que Yahoo ne corrige pas ses données), sans fichier d'état.
# ---------------------------------------------------------------------------------------------
ESSAI_DEBUT = "2026-09-01"    # essai sur le passé : mêmes règles, rejouées sur les cours réels depuis cette date
DEBUT_SIM = "2027-01-01"     # point de départ : les signaux de la dernière séance de 2026 sont achetés à la 1re séance de 2027
CAPITAL_SIM = 100000.0       # capital fictif de référence (le résultat est lu en %, la page l'applique à ton capital)
# taille de la position (part du capital) selon le rapport gain/risque au prix d'achat : (borne haute du rapport, part du capital)
PALIERS_SIM = [(0.5, 0.05), (1.0, 0.08), (1.5, 0.12), (2.0, 0.17), (3.0, 0.23), (4.0, 0.33), (float("inf"), 0.45)]
PERTE_MAX_SIM = 0.015        # perte maximale si le stop est touché : 1,5 % du capital (réduit la taille si le stop est très éloigné)
FRAIS_SIM = 0.001            # frais à l'achat et à la vente (0,1 %)
DUREE_MAX_SIM = 30           # séances maximum de détention : sortie à la clôture au-delà
TENDANCE_LONGUE_SEANCES = 126   # 6 mois de bourse
TENDANCE_LONGUE_PART = 0.70      # part minimale des séances au-dessus de la MM50 sur ces 6 mois
# RÈGLES OFFICIELLES 2027 (validées par l'utilisateur le 25/12/2026, figées jusqu'à la revue du 30/06/2027)
REGLES_OFFICIELLES = {"stop_min": 0.02, "taille_fixe": 0.15, "sortie_signal": "toujours", "duree_max": 60, "tendance_longue": True}
# TEST A (demandé le 30/12/2026, « Essai sur le passé » seulement) : mêmes achats et même stop, mais vente le lendemain d'un doji
# de n'importe quelle couleur, en séance, si le cours touche le plus bas de ce doji (remplace doji rouge puis bougie rouge)
TEST_A = dict(REGLES_OFFICIELLES, sortie_signal="bas_doji")
# TEST B (demandé le 30/12/2026, « Essai sur le passé » seulement) : achat au plus haut de tout l'historique, stop suiveur à 10 ATR.
# Quand il y a plus de signaux que de places, on tire au sort. Pour ne pas retenir un tirage chanceux, le test B est la moyenne
# de `tirages` portefeuilles ; le tirage ne dépend que du numéro, du code et de la date, donc il ne change pas d'un jour à l'autre.
TEST_B = {"places": 20, "atr": 40, "multiple": 10, "prix_min": 15, "echanges_min": 1e6, "tirages": 100}
# TEST C (demandé le 01/01/2027, « Essai sur le passé » seulement) : règles officielles 2027 sans changement, mais sur toute la
# liste suivie (ZONES, avec les 15 autres indices européens) au lieu de la liste d'origine (ZONES_SIM)
# TEST D (demandé le 01/01/2027, « Essai sur le passé » seulement) : mêmes achats, même stop et même durée maximale, mais vente à
# l'ouverture qui suit une clôture repassant sous la MM20 (remplace doji rouge puis bougie rouge)
TEST_D = dict(REGLES_OFFICIELLES, sortie_signal="mm20")
# TEST E (demandé le 01/01/2027, « Essai sur le passé » seulement) : volume profile. Achat après le retour du cours dans la zone de
# valeur et un petit repli ; vente moitié au POC, moitié à la VAH. Le volume de chaque jour est réparti également entre son plus bas
# et son plus haut. Comme pour le test B, la page donne la moyenne de `tirages` portefeuilles tirés au sort.
TEST_E = {"profil": 126, "tranches": 50, "zone": 0.70, "sous": 3, "repli": 5, "creux": 10, "part_poc": 0.5, "duree": 60, "taille": 0.15, "tirages": 100}
SEANCES_VENTE = 130          # séances gardées dans la page pour signaler les ventes officielles
REVUE_TRADES_MIN = 40        # nombre de trades clos à atteindre pour la revue du 30 juin 2027
PARAMS_SIM = {"capital": CAPITAL_SIM, "paliers": [[None if b == float("inf") else b, p] for b, p in PALIERS_SIM], "perte_max": PERTE_MAX_SIM,
              "frais": FRAIS_SIM, "duree": DUREE_MAX_SIM}


def part_capital(ratio):
    for borne, part in PALIERS_SIM:
        if ratio < borne:
            return part
    return PALIERS_SIM[-1][1]


def taux_historique(demo=False, index=None, dv="$"):
    """Unités de la devise `dv` pour 1 euro à chaque séance (dollars par défaut). Renvoie une série alignée sur `index`, ou None."""
    try:
        if demo:
            return pd.Series(taux_changes(True)[dv], index=index)
        import yfinance as yf
        h = yf.download(CHANGES[dv][0], period="3y", interval="1d", progress=False, auto_adjust=False)
        s = h["Close"]
        if isinstance(s, pd.DataFrame):
            s = s.iloc[:, 0]
        s = s.dropna() * CHANGES[dv][1]
        if getattr(s.index, "tz", None) is not None:
            s = s.tz_localize(None)
        s.index = s.index.normalize()
        if s.empty:
            return None
        return s.reindex(s.index.union(index)).ffill().bfill().reindex(index)
    except Exception as e:
        DIAG["sim_fx_erreur"] = str(e)[:100]
        return None


def simuler(donnees, analyses, taux, demo=False, debut=None, opts=None):
    """Rejoue la méthode depuis `debut`. Règles : achat à l'ouverture de la séance qui suit le signal ; stop et objectif
    de l'alerte ; si le stop et l'objectif sont touchés le même jour, le stop est supposé touché en premier ; un gap
    au-delà du stop se solde au prix d'ouverture ; achats classés par meilleur rapport gain/risque."""
    if opts is None:
        opts = REGLES_OFFICIELLES
    stop_min, taille_fixe, confirmation = opts.get("stop_min"), opts.get("taille_fixe"), int(opts.get("confirmation") or 0)
    sortie_sig, duree_max = opts.get("sortie_signal"), int(opts.get("duree_max") or DUREE_MAX_SIM)
    tend_longue = bool(opts.get("tendance_longue"))
    debut = pd.Timestamp(debut or DEBUT_SIM)
    dates = sorted({d for df in donnees.values() for d in df.index})
    params = dict(PARAMS_SIM, duree=duree_max, stop_min=stop_min or 0, taille_fixe=taille_fixe or 0, sortie_signal=sortie_sig or "",
                  tendance=({"seances": TENDANCE_LONGUE_SEANCES, "part": TENDANCE_LONGUE_PART} if tend_longue else None), revue_trades=REVUE_TRADES_MIN)
    sortie = {"debut": debut.strftime("%Y-%m-%d"), "params": params, "equity": [], "trades": [], "ouvertes": [],
              "ignores": [], "mois": {}, "derniere": None, "demarre": False}
    if not dates:
        return sortie
    sortie["derniere"] = dates[-1].strftime("%Y-%m-%d")
    avant = [d for d in dates if d < debut]
    apres = [d for d in dates if d >= debut]
    if not apres:
        return sortie
    sortie["demarre"] = True
    fx_serie = taux_historique(demo, pd.DatetimeIndex(dates))
    cste = float(taux) if taux else 1.10
    if fx_serie is None:
        DIAG["sim_fx_fixe"] = True

    # autres devises (liste élargie seulement) : sans taux, on arrête plutôt que de fausser le résultat
    autres = {}
    for dv in {devise(c) for c in donnees} - {"€", "$"}:
        autres[dv] = taux_historique(demo, pd.DatetimeIndex(dates), dv)
        if autres[dv] is None:
            raise ValueError(f"taux de change indisponible ({dv})")

    def fx(code, d):
        dv = devise(code)
        if dv == "€":
            return 1.0
        if dv != "$":
            return float(autres[dv].loc[d])
        v = float(fx_serie.get(d, cste)) if fx_serie is not None else cste
        return v if v > 0.3 else cste

    # signaux (code -> {date: (stop, objectif)}) : seulement ceux utiles (à partir de la veille du départ)
    depart_signaux = avant[-1] if avant else apres[0]
    signaux = {}
    for code, a in analyses.items():
        df = donnees[code]
        sel = a.index[a.signal.values & (a.index >= depart_signaux)]
        if tend_longue and len(sel):
            # tendance haussière sur 6 mois (126 séances) : MM50 plus haute qu'il y a 6 mois et cours au-dessus de la MM50 au moins 70 % du temps
            tendance_ok = tendance_6_mois(df, a.mm50)
        for d in sel:
            i = df.index.get_loc(d)
            if tend_longue and not bool(tendance_ok.iloc[i]):
                continue
            n = niveaux(float(df.Close.iloc[i]), float(df.Low.iloc[i]), float(a.mm50.iloc[i]))
            signaux.setdefault(code, {})[d] = (n["stop"], n["objectif"], float(df.High.iloc[i]))
    pos, cash, attente, trades, equity = {}, CAPITAL_SIM, [], [], []
    ignores = []
    dernier_cours = {}

    def valeur_positions(d):
        t = 0.0
        for code, p in pos.items():
            t += p["qty"] * dernier_cours.get(code, p["px"]) / fx(code, d)
        return t

    sessions = ([avant[-1]] if avant else []) + apres
    for k, d in enumerate(sessions):
        actif = d >= debut
        if actif:
            # 1) achats décidés à la séance précédente, classés par meilleur rapport gain/risque
            equite_veille = cash + valeur_positions(d)
            candidats, reste, annules = [], [], []
            for code, dsig, stop, obj, hi, nb in attente:
                df = donnees[code]
                if d not in df.index:
                    if (d - dsig).days <= 7:
                        reste.append((code, dsig, stop, obj, hi, nb))      # pas de cotation ce jour-là : on réessaie à la séance suivante
                    continue
                o, h, l = float(df.Open.loc[d]), float(df.High.loc[d]), float(df.Low.loc[d])
                if confirmation:
                    # achat seulement si le cours dépasse le plus haut du doji, dans les `confirmation` séances qui suivent
                    if o >= hi:
                        px = o
                    elif l > stop and h >= hi:
                        px = hi
                    else:
                        if l <= stop:
                            annules.append((code, d, "stop touché avant la confirmation"))
                        elif nb + 1 < confirmation:
                            reste.append((code, dsig, stop, obj, hi, nb + 1))
                        else:
                            annules.append((code, d, "pas de confirmation"))
                        continue
                else:
                    px = o
                ratio = (obj - px) / (px - stop) if px > stop else -1
                candidats.append((ratio, code, dsig, stop, obj, px))
            attente = reste
            for code, dd_, raison in annules:
                ignores.append({"c": code, "d": dd_.strftime("%Y-%m-%d"), "raison": raison})
            for ratio, code, dsig, stop, obj, o in sorted(candidats, key=lambda x: -x[0]):
                raison = None
                if code in pos:
                    raison = "déjà en portefeuille"
                elif o <= stop:
                    raison = "ouverture sous le stop"
                elif o >= obj:
                    raison = "ouverture au-dessus de l'objectif"
                elif stop_min and (o - stop) / o < stop_min:
                    raison = "stop trop proche"
                else:
                    f = fx(code, d)
                    cible = (taille_fixe or part_capital(ratio)) * equite_veille / (o / f)       # taille selon la qualité du signal
                    plafond = PERTE_MAX_SIM * equite_veille / ((o - stop) / f)                # perte au stop limitée
                    dispo = cash / (1 + FRAIS_SIM) / (o / f)
                    qty = int(min(cible, plafond, dispo))
                    if qty < 1 or qty < 0.5 * int(min(cible, plafond)):
                        raison = "cash insuffisant"
                    else:
                        cout = qty * o / f
                        cash -= cout * (1 + FRAIS_SIM)
                        pos[code] = {"qty": qty, "px": o, "stop": stop, "obj": obj, "d": d, "fx": f, "n": 0, "fr": cout * FRAIS_SIM,
                                     "sig": dsig, "tp": cout / equite_veille * 100, "r": ratio}
                if raison:
                    ignores.append({"c": code, "d": d.strftime("%Y-%m-%d"), "raison": raison})
            # 2) sorties (y compris le jour même de l'achat)
            for code in list(pos):
                df = donnees[code]
                p = pos[code]
                if d not in df.index:
                    continue
                o, h, l, c = (float(df[x].loc[d]) for x in ("Open", "High", "Low", "Close"))
                dernier_cours[code] = c
                p["n"] += 1
                sor = None
                if sortie_sig and h >= p["obj"]:
                    p["arme"] = True                                  # objectif (MM50) atteint : il n'ordonne pas la vente, il arme seulement le signal
                if o <= p["stop"]:
                    sor = (o, "stop")
                elif p.get("vendre"):
                    sor = (o, "signal")                               # signal de vente de la veille : vente à l'ouverture
                elif p.get("bas_doji") and l <= p["bas_doji"]:
                    sor = (min(o, p["bas_doji"]), "bas du doji")      # test A : plus bas du doji de la veille touché (toujours au-dessus du stop)
                elif l <= p["stop"]:
                    sor = (p["stop"], "stop")
                elif not sortie_sig and o >= p["obj"]:
                    sor = (o, "objectif")
                elif not sortie_sig and h >= p["obj"]:
                    sor = (p["obj"], "objectif")
                elif p["n"] >= duree_max:
                    sor = (c, "durée")
                if sor:
                    f = fx(code, d)
                    net = p["qty"] * sor[0] / f * (1 - FRAIS_SIM)
                    cash += net
                    cout = p["qty"] * p["px"] / p["fx"]
                    pnl = net - cout - p["fr"]
                    trades.append({"c": code, "de": p["d"].strftime("%Y-%m-%d"), "ds": d.strftime("%Y-%m-%d"), "pe": round(p["px"], 4),
                                   "ps": round(sor[0], 4), "stop": round(p["stop"], 4), "obj": round(p["obj"], 4), "qty": p["qty"],
                                   "fe": round(p["fx"], 5), "fs": round(f, 5), "tp": round(p["tp"], 1), "r": round(p["r"], 2), "motif": sor[1], "pct": round(pnl / (cout + p["fr"]) * 100, 2), "eur": round(pnl, 2),
                                   "j": int(p["n"])})
                    del pos[code]
                elif sortie_sig == "bas_doji":
                    p["bas_doji"] = l if bool(analyses[code].doji.loc[d]) else None      # niveau valable à la séance suivante seulement
                elif sortie_sig == "mm20":
                    i = df.index.get_loc(d)                           # test D : clôture sous la MM20, celle de la veille étant au-dessus
                    veille, jour = df.Close.iloc[i - 20:i], df.Close.iloc[i - 19:i + 1]
                    if veille.iloc[-1] >= veille.mean() and c < jour.mean():
                        p["vendre"] = True
                elif sortie_sig:
                    ha = analyses[code]
                    i = ha.index.get_loc(d)
                    if i >= 1 and ha.index[i - 1] >= p["d"] and bool(ha.vente.iloc[i]):
                        if sortie_sig == "toujours" or p.get("arme"):
                            p["vendre"] = True                        # doji rouge puis bougie rouge : vente à l'ouverture suivante
        # mise à jour des derniers cours pour la valorisation
        for code in pos:
            df = donnees[code]
            if d in df.index:
                dernier_cours[code] = float(df.Close.loc[d])
        if actif:
            equity.append([d.strftime("%Y-%m-%d"), round(cash + valeur_positions(d), 2)])
        # 3) nouveaux signaux de cette séance : achat à l'ouverture de la suivante
        for code, sigs in signaux.items():
            if d in sigs and d in donnees[code].index:
                attente.append((code, d, sigs[d][0], sigs[d][1], sigs[d][2], 0))
    sortie["equity"] = equity
    sortie["trades"] = trades
    sortie["ignores"] = ignores[-80:]
    sortie["ouvertes"] = [{"c": code, "de": p["d"].strftime("%Y-%m-%d"), "pe": round(p["px"], 4), "stop": round(p["stop"], 4),
                           "obj": round(p["obj"], 4), "qty": p["qty"], "tp": round(p["tp"], 1), "r": round(p["r"], 2), "fe": round(p["fx"], 5), "eur": round(p["qty"] * (dernier_cours.get(code, p["px"]) / fx(code, d) - p["px"] / p["fx"]) - p["fr"], 2),
                           "now": round(dernier_cours.get(code, p["px"]), 4),
                           "pct": round((dernier_cours.get(code, p["px"]) / p["px"] - 1) * 100, 2), "j": int(p["n"])}
                          for code, p in pos.items()]
    sortie["cash"] = round(cash, 2)
    # synthèse par mois (rendement du simulateur, trades clôturés)
    base, mois_prec = CAPITAL_SIM, None
    par_mois = {}
    for dstr, v in equity:
        par_mois.setdefault(dstr[:7], []).append(v)
    for m, vals in par_mois.items():
        fin = vals[-1]
        deb = base
        sortie["mois"][m] = {"debut": round(deb, 2), "fin": fin, "ret": round((fin / deb - 1) * 100, 3)}
        base = fin
    return sortie


def resume_sim(sortie):
    """Bilan chiffré du simulateur : rendement, sans les 3 meilleurs, part des positions ouvertes, baisse maximale."""
    vals = [v for _, v in sortie["equity"]]
    tr = sortie["trades"]
    g = [t["pct"] for t in tr if t["pct"] > 0]
    p = [t["pct"] for t in tr if t["pct"] <= 0]
    pic, dd = CAPITAL_SIM, 0.0
    for v in vals:
        pic = max(pic, v)
        dd = min(dd, (v / pic - 1) * 100)
    ouv = sum(o.get("eur", 0.0) for o in sortie["ouvertes"]) / CAPITAL_SIM * 100
    tous = sorted([t["eur"] for t in tr] + [o.get("eur", 0.0) for o in sortie["ouvertes"]], reverse=True)
    top3 = sum(x for x in tous[:3] if x > 0) / CAPITAL_SIM * 100
    ret = round((vals[-1] / CAPITAL_SIM - 1) * 100, 2) if vals else 0.0
    return {"ouv": round(ouv, 2), "sans3": round(ret - top3, 2), "ret": ret, "n": len(tr), "gagnants": len(g),
            "gain": round(sum(g) / len(g), 2) if g else None, "perte": round(sum(p) / len(p), 2) if p else None, "dd": round(dd, 2)}


def _num(v, d=4):
    v = float(v)
    return round(v, d) if np.isfinite(v) else None


HORIZON_ANNONCES = 45     # jours : annonces affichées (résultats, détachement de dividende)


def _iso(v):
    try:
        if v is None:
            return None
        if hasattr(v, "date") and callable(v.date):
            v = v.date()
        return v.isoformat() if isinstance(v, dt.date) else str(v)[:10]
    except Exception:
        return None


def _evenement(code):
    """Prochaine publication de résultats et prochaine date de détachement de dividende selon Yahoo.
    None = information indisponible ; {} = rien d'annoncé."""
    try:
        import yfinance as yf
        cal = yf.Ticker(code).calendar
    except Exception:
        return None
    if not isinstance(cal, dict):
        return None
    auj = dt.date.today().isoformat()
    lim = (dt.date.today() + dt.timedelta(days=HORIZON_ANNONCES)).isoformat()      # la page n'affiche que ces jours-là
    res = cal.get("Earnings Date")
    res = list(res) if isinstance(res, (list, tuple)) else [res]
    res = sorted(x for x in (_iso(v) for v in res) if x and auj <= x <= lim)
    div = _iso(cal.get("Ex-Dividend Date"))
    div = div if div and auj <= div <= lim else None
    return {"res": res[0] if res else None, "div": div} if (res or div) else {}


def evenements(codes, demo=False, budget=200):
    """Annonces à venir, action par action (au mieux : s'arrête au bout de `budget` secondes).
    Renvoie ({code: {res, div}}, nombre d'actions pour lesquelles Yahoo a répondu)."""
    if demo:
        auj = dt.date.today()
        evt = {}
        for k, c in enumerate(codes):
            e = {}
            if k % 7 == 0:
                e["res"] = (auj + dt.timedelta(days=k % 30)).isoformat()
            if k % 5 == 0:
                e["div"] = (auj + dt.timedelta(days=(k * 3) % 40)).isoformat()
            if e:
                evt[c] = {"res": e.get("res"), "div": e.get("div")}
        return evt, len(codes)
    import time
    from concurrent.futures import ThreadPoolExecutor
    debut, evt, connus = time.time(), {}, 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i in range(0, len(codes), 30):
            if time.time() - debut > budget:
                break
            lot = codes[i:i + 30]
            for code, r in zip(lot, ex.map(_evenement, lot)):
                if r is None:
                    continue
                connus += 1
                if r:
                    evt[code] = r
    return evt, connus


INDICES = {"^GSPC": "S&P 500", "^IXIC": "Nasdaq", "^FCHI": "CAC 40"}


def indices_mensuels(demo):
    """Clôtures de fin de mois des grands indices (base : dernière clôture de 2026), pour comparer le portefeuille."""
    sortie = {}
    try:
        if demo:
            import numpy as np
            idx = pd.bdate_range("2026-11-02", dt.date.today())
            rng = np.random.default_rng(3)
            frames = {s: pd.Series(1000 * np.cumprod(1 + rng.normal(0.0004, 0.01, len(idx))), index=idx) for s in INDICES}
        else:
            import yfinance as yf
            df = yf.download(list(INDICES), period="2y", interval="1d", group_by="ticker", progress=False,
                             auto_adjust=False, threads=True)
            frames = {s: df[s]["Close"].dropna() for s in INDICES}
        for sym, nom in INDICES.items():
            s = frames.get(sym)
            if s is None or s.empty:
                continue
            if getattr(s.index, "tz", None) is not None:
                s = s.tz_localize(None)
            avant = s[s.index < pd.Timestamp("2027-01-01")]
            if avant.empty:
                continue
            mois = {}
            s27 = s[s.index >= pd.Timestamp("2027-01-01")]
            for (a, m), v in s27.groupby([s27.index.year, s27.index.month]).last().items():
                mois[f"{a}-{m:02d}"] = _num(v, 2)
            sortie[sym] = {"nom": nom, "base": _num(avant.iloc[-1], 2), "mois": mois, "date": f"{s.index[-1]:%d/%m/%Y}"}
    except Exception as e:
        DIAG["indices_erreur"] = str(e)[:100]
    DIAG["indices_n"] = len(sortie)
    return sortie


def simulation(donnees, analyses, taux, demo, essai=False):
    try:
        debut = (ESSAI_DEMO if essai else DEBUT_DEMO) if demo else (ESSAI_DEBUT if essai else None)
        s = simuler(donnees, analyses, taux, demo, debut)
        s["resume"] = resume_sim(s)
        cle = "essai_" if essai else "sim_"
        DIAG[cle + "trades"], DIAG[cle + "ouvertes"] = len(s["trades"]), len(s["ouvertes"])
        return s
    except Exception as e:                      # le simulateur ne doit jamais empêcher la page de se construire
        DIAG["sim_erreur" if not essai else "essai_erreur"] = f"{type(e).__name__}: {e}"[:160]
        return None


def resume_test_a(donnees, analyses, taux, demo):
    """Bilan du test A sur la période d'essai, affiché à côté des règles officielles."""
    try:
        s = simuler(donnees, analyses, taux, demo, ESSAI_DEMO if demo else ESSAI_DEBUT, TEST_A)
        r = resume_sim(s)
        r["courbe"] = s["equity"]
        DIAG["test_a_trades"] = r["n"]
        return r
    except Exception as e:
        DIAG["test_a_erreur"] = f"{type(e).__name__}: {e}"[:160]
        return None


def resume_test_c(donnees, analyses, taux, demo):
    """Bilan du test C : règles officielles sur la liste élargie, affiché à côté des règles officielles."""
    try:
        s = simuler(donnees, analyses, taux, demo, ESSAI_DEMO if demo else ESSAI_DEBUT)
        r = resume_sim(s)
        r["courbe"], r["actions"], r["base"] = s["equity"], len(donnees), sum(c in ZONES_SIM for c in donnees)
        r["ajoutees"] = sum(t["c"] not in ZONES_SIM for t in s["trades"])
        DIAG["test_c_trades"] = r["n"]
        return r
    except Exception as e:
        DIAG["test_c_erreur"] = f"{type(e).__name__}: {e}"[:160]
        return None


def resume_test_d(donnees, analyses, taux, demo):
    """Bilan du test D : vente sous la MM20, affiché à côté des règles officielles."""
    try:
        s = simuler(donnees, analyses, taux, demo, ESSAI_DEMO if demo else ESSAI_DEBUT, TEST_D)
        r = resume_sim(s)
        r["courbe"] = s["equity"]
        DIAG["test_d_trades"] = r["n"]
        return r
    except Exception as e:
        DIAG["test_d_erreur"] = f"{type(e).__name__}: {e}"[:160]
        return None


def signaux_test_b(donnees, debut, demo):
    """Pour chaque action : ouvertures, clôtures, ATR et signaux d'achat du test B depuis `debut`. Les plus hauts se cherchent dans
    tout l'historique Yahoo (la page elle-même n'en garde que 3 ans), avec prix de l'époque >= 15 et assez d'échanges."""
    sortie, codes = {}, list(donnees)
    if not demo:
        import yfinance as yf
    for groupe in _par_marche(codes):
        for i in range(0, len(groupe), 100):
            lot = groupe[i:i + 100]
            brut = None if demo else yf.download(lot, period="max", interval="1d", group_by="ticker", auto_adjust=False, actions=True, progress=False)
            for code in lot:
                if demo:
                    df = donnees[code].assign(Volume=1e6, Splits=0.0)
                else:
                    try:
                        df = brut[code].rename(columns={"Stock Splits": "Splits"})[["Open", "High", "Low", "Close", "Volume", "Splits"]]
                    except KeyError:
                        continue
                    df = df.dropna(subset=["Open", "High", "Low", "Close"])
                    df = df[df.index.date < dt.date.today()]
                    if df.empty:
                        continue
                    suite = donnees[code][donnees[code].index > df.index[-1]]      # séances rattrapées par telecharger()
                    if len(suite):
                        df = pd.concat([df, suite])
                c = df.Close
                veille = c.shift()
                ecart = pd.concat([df.High - df.Low, (df.High - veille).abs(), (df.Low - veille).abs()], axis=1).max(axis=1)
                atr = ecart.rolling(TEST_B["atr"]).mean()
                divisions = df.Splits.fillna(0).replace(0, 1.0)
                prix_epoque = c * (divisions[::-1].cumprod()[::-1] / divisions)      # prix affiché ce jour-là, avant les divisions suivantes
                echanges = (c * df.Volume).rolling(50, min_periods=30).mean()
                sig = (c >= c.cummax()) & (prix_epoque >= TEST_B["prix_min"]) & (echanges >= TEST_B["echanges_min"]) & atr.notna()
                garde = df.index >= debut - pd.Timedelta(days=15)
                if garde.any():
                    sortie[code] = pd.DataFrame({"o": df.Open, "c": c, "atr": atr, "sig": sig})[garde]
    return sortie


def simuler_test_b(cours, taux, demo, debut):
    """Rejoue le test B : achat à l'ouverture qui suit le signal, vente à l'ouverture qui suit une clôture sous le niveau suiveur
    (plus haut de « clôture moins 10 ATR » depuis le signal). Renvoie un portefeuille par tirage, au même format que simuler()."""
    dates = sorted({d for df in cours.values() for d in df.index})
    fx = taux_historique(demo, pd.DatetimeIndex(dates))
    if fx is None:
        fx = pd.Series(float(taux or 1.10), index=dates)
    seances = [d for d in dates if d >= debut]
    avant = [d for d in dates if d < debut]
    depart = avant[-1] if avant else seances[0]
    jours, achats = {}, {}
    for code, df in cours.items():
        f = 1.0 if code.endswith(".PA") else fx.reindex(df.index).values
        niveau = df.c - TEST_B["multiple"] * df.atr
        jours[code] = {d: x for d, x in zip(df.index, zip((df.o / f).tolist(), (df.c / f).tolist(), df.c.tolist(), niveau.tolist()))}
        for i in np.flatnonzero(df.sig.values[:-1]):
            if df.index[i] >= depart:
                achats.setdefault(df.index[i + 1], []).append((code, float(niveau.iloc[i])))
    portefeuilles = []
    for tirage in range(TEST_B["tirages"]):
        cash, pos, trades, equity = CAPITAL_SIM, {}, [], []
        for d in seances:
            total = cash + sum(p["qty"] * p["v"] for p in pos.values())
            for code in [c for c, p in pos.items() if p["vendre"] and d in jours[c]]:
                p = pos.pop(code)
                net = p["qty"] * jours[code][d][0] * (1 - FRAIS_SIM)
                cash += net
                trades.append({"c": code, "de": p["d"], "ds": d, "eur": net - p["cout"], "pct": (net / p["cout"] - 1) * 100})
            libres = [x for x in achats.get(d, []) if x[0] not in pos]
            libres.sort(key=lambda x: hashlib.md5(f"{tirage}|{x[0]}|{d:%Y-%m-%d}".encode()).digest())
            for code, niveau in libres[:TEST_B["places"] - len(pos)]:
                cout = min(total / TEST_B["places"], cash)
                if cout < 0.5 * total / TEST_B["places"]:
                    break
                cash -= cout
                px = jours[code][d][0]
                pos[code] = {"qty": cout / (1 + FRAIS_SIM) / px, "cout": cout, "v": px, "niveau": niveau, "vendre": False, "d": d}
            for code, p in pos.items():
                x = jours[code].get(d)
                if x:
                    p["v"], p["niveau"] = x[1], max(p["niveau"], x[3])
                    p["vendre"] = x[2] < p["niveau"]
            equity.append([d.strftime("%Y-%m-%d"), cash + sum(p["qty"] * p["v"] for p in pos.values())])
        ouvertes = [{"c": c, "de": p["d"], "eur": p["qty"] * p["v"] - p["cout"], "pct": (p["qty"] * p["v"] / p["cout"] - 1) * 100} for c, p in pos.items()]
        portefeuilles.append({"equity": equity, "trades": trades, "ouvertes": ouvertes})
    return portefeuilles


def moyenne_tirages(P):
    """Bilan moyen de plusieurs portefeuilles tirés au sort (tests B et E)."""
    R = [resume_sim(p) for p in P]
    moy = lambda v: round(float(np.mean(v)), 2)
    pct = [t["pct"] for p in P for t in p["trades"]]
    g, q = [x for x in pct if x > 0], [x for x in pct if x <= 0]
    r = {k: moy([x[k] for x in R]) for k in ("ret", "sans3", "ouv", "dd")}
    r.update(n=round(len(pct) / len(P), 1), gagnants=round(len(g) / len(P), 1), gain=moy(g) if g else None, perte=moy(q) if q else None,
             ouvertes=round(sum(len(p["ouvertes"]) for p in P) / len(P)), mini=min(x["ret"] for x in R), maxi=max(x["ret"] for x in R),
             courbe=[[e[0], round(float(np.mean([p["equity"][i][1] for p in P])), 2)] for i, e in enumerate(P[0]["equity"])])
    return r


def resume_test_b(donnees, taux, demo):
    """Bilan du test B sur la période d'essai : moyenne des tirages, affichée à côté des règles officielles."""
    try:
        debut = pd.Timestamp(ESSAI_DEMO if demo else ESSAI_DEBUT)
        cours = signaux_test_b(donnees, debut, demo)
        if len(cours) < 0.95 * len(donnees):
            raise ValueError(f"historique complet reçu pour {len(cours)} actions sur {len(donnees)}")
        P = simuler_test_b(cours, taux, demo, debut)
        r = moyenne_tirages(P)
        DIAG["test_b"] = f"{len(cours)} actions, {r['ret']:+.2f} % en moyenne ({r['mini']:+.2f} à {r['maxi']:+.2f} %), {r['n']} trade(s) clos, {r['ouvertes']} position(s) ouverte(s)"
        return r
    except Exception as e:
        DIAG["test_b_erreur"] = f"{type(e).__name__}: {e}"[:160]
        return None


def volumes_test_e(donnees, debut, demo):
    """Volumes quotidiens (la page n'en garde pas), alignés sur les cours déjà téléchargés."""
    if demo:
        return {c: pd.Series(1e6, index=df.index) for c, df in donnees.items()}
    import yfinance as yf
    sortie, depart = {}, (debut - pd.Timedelta(days=300)).strftime("%Y-%m-%d")      # au moins 126 séances avant le premier signal
    for groupe in _par_marche(list(donnees)):
        for i in range(0, len(groupe), 150):
            lot = groupe[i:i + 150]
            brut = yf.download(lot, start=depart, interval="1d", group_by="ticker", auto_adjust=False, progress=False)
            for code in lot:
                try:
                    v = brut[code]["Volume"].dropna()
                except KeyError:
                    continue
                if len(v):
                    sortie[code] = v.reindex(donnees[code].index).fillna(0.0)
    return sortie


def profil_volume(h, l, v):
    """Bas de la zone de valeur (VAL), prix le plus échangé (POC) et haut de la zone (VAH), ou None."""
    n, bas = TEST_E["tranches"], l.min()
    pas = (h.max() - bas) / n
    if pas <= 0 or v.sum() <= 0:
        return None
    x, y, k = ((l - bas) / pas)[:, None], ((h - bas) / pas)[:, None], np.arange(n)
    etendue = (y - x)[:, 0]
    plat = etendue < 1e-9
    part = np.clip(np.minimum(y, k + 1) - np.maximum(x, k), 0, None) / np.where(plat, 1, etendue)[:, None]
    z = (part * np.where(plat, 0, v)[:, None]).sum(axis=0)
    np.add.at(z, np.minimum(x[plat, 0].astype(int), n - 1), v[plat])
    q = g = d = int(z.argmax())
    cumul, but = z[q], TEST_E["zone"] * z.sum()
    while cumul < but and (g > 0 or d < n - 1):
        haut, bas_ = z[d + 1] if d < n - 1 else -1.0, z[g - 1] if g > 0 else -1.0
        if haut >= bas_:
            d, cumul = d + 1, cumul + haut
        else:
            g, cumul = g - 1, cumul + bas_
    return bas + g * pas, bas + (q + 0.5) * pas, bas + (d + 1) * pas


def trades_test_e(df, volume, debut):
    """Tous les trades possibles du test E sur une action, chacun pris seul : jour d'achat, prix, et ventes [(jour, prix, part)]."""
    o, h, l, c, v = (x.to_numpy(dtype=float) for x in (df.Open, df.High, df.Low, df.Close, volume))
    w, sous, n, sortie = TEST_E["profil"], TEST_E["sous"], len(df), []
    for k in range(max(w, int(df.index.searchsorted(debut)) - TEST_E["repli"] - 2), n - 2):
        if c[k] <= c[k - sous:k].max() or (v[k - w:k] > 0).sum() < 0.9 * w:
            continue
        niv = profil_volume(h[k - w:k], l[k - w:k], v[k - w:k])
        if niv is None or not (c[k - sous:k].max() < niv[0] < c[k] < niv[1]):
            continue
        val, poc, vah = niv
        r = None
        for i in range(k + 1, min(k + 1 + TEST_E["repli"], n)):
            if c[i] < val:
                break
            if c[i] < o[i]:
                r = i
                break
        if r is None or r + 1 >= n or df.index[r + 1] < debut:
            continue
        b, stop = r + 1, l[r + 1 - TEST_E["creux"]:r + 1].min() * (1 - STOP_MARGE)
        if not max(val, stop) < o[b] < poc:
            continue
        ventes, reste = [], 1.0
        for i in range(b, n):
            if l[i] <= stop:                                  # stop et objectif le même jour : le stop est supposé touché en premier
                ventes.append((i, min(stop, o[i]), reste))
                break
            if not ventes and h[i] >= poc:
                ventes.append((i, max(poc, o[i]), TEST_E["part_poc"]))
                reste -= TEST_E["part_poc"]
            if h[i] >= vah:
                ventes.append((i, max(vah, o[i]), reste))
                break
            if i - b == TEST_E["duree"] - 1:
                ventes.append((i, c[i], reste))
                break
        sortie.append((b, o[b], ventes))
    return sortie


def simuler_test_e(donnees, volumes, taux, demo, debut):
    """Rejoue le test E. Renvoie un portefeuille par tirage, au même format que simuler()."""
    dates = sorted({d for df in donnees.values() for d in df.index})
    fx = taux_historique(demo, pd.DatetimeIndex(dates))
    if fx is None:
        fx = pd.Series(float(taux or 1.10), index=dates)
    seances, achats, cours = [d for d in dates if d >= debut], {}, {}
    for code, v in volumes.items():
        df = donnees[code]
        f = np.ones(len(df)) if code.endswith(".PA") else fx.reindex(df.index).to_numpy()
        T = trades_test_e(df, v, debut)
        if T:
            cours[code] = dict(zip(df.index, (df.Close.to_numpy() / f).tolist()))
        for b, prix, ventes in T:
            jours = {}                                        # les deux moitiés peuvent être vendues le même jour
            for i, p, part in ventes:
                jours.setdefault(df.index[i], []).append((p / f[i], part))
            achats.setdefault(df.index[b], []).append((code, prix / f[b], jours,
                                                       sum(part for _, _, part in ventes) > 0.999))
    portefeuilles = []
    for tirage in range(TEST_E["tirages"]):
        cash, total, pos, trades, equity = CAPITAL_SIM, CAPITAL_SIM, {}, [], []
        for d in seances:
            for code, prix, ventes, fini in sorted(achats.get(d, []), key=lambda x: hashlib.md5(f"{tirage}|{x[0]}|{d:%Y-%m-%d}".encode()).digest()):
                cout = min(TEST_E["taille"] * total, cash)
                if code in pos or cout < 0.5 * TEST_E["taille"] * total:
                    continue
                cash -= cout
                pos[code] = {"qty": cout / (1 + FRAIS_SIM) / prix, "cout": cout, "v": prix, "ventes": ventes, "fini": max(ventes) if fini else None,
                             "part": 1.0, "recu": 0.0, "d": d}
            for code in list(pos):
                p = pos[code]
                p["v"] = cours[code].get(d, p["v"])
                if d in p["ventes"]:
                    for prix, part in p["ventes"][d]:
                        net = p["qty"] * part * prix * (1 - FRAIS_SIM)
                        cash, p["recu"], p["part"] = cash + net, p["recu"] + net, p["part"] - part
                    if d == p["fini"]:
                        trades.append({"c": code, "de": p["d"], "ds": d, "eur": p["recu"] - p["cout"], "pct": (p["recu"] / p["cout"] - 1) * 100})
                        del pos[code]
            total = cash + sum(p["qty"] * p["part"] * p["v"] for p in pos.values())
            equity.append([d.strftime("%Y-%m-%d"), total])
        ouvertes = [{"c": c, "de": p["d"], "eur": p["recu"] + p["qty"] * p["part"] * p["v"] - p["cout"]} for c, p in pos.items()]
        portefeuilles.append({"equity": equity, "trades": trades, "ouvertes": ouvertes})
    return portefeuilles


def resume_test_e(donnees, taux, demo):
    """Bilan du test E sur la période d'essai : moyenne des tirages, affichée à côté des règles officielles."""
    try:
        debut = pd.Timestamp(ESSAI_DEMO if demo else ESSAI_DEBUT)
        volumes = volumes_test_e(donnees, debut, demo)
        if len(volumes) < 0.95 * len(donnees):
            raise ValueError(f"volumes reçus pour {len(volumes)} actions sur {len(donnees)}")
        r = moyenne_tirages(simuler_test_e(donnees, volumes, taux, demo, debut))
        DIAG["test_e"] = f"{len(volumes)} actions, {r['ret']:+.2f} % en moyenne ({r['mini']:+.2f} à {r['maxi']:+.2f} %), {r['n']} trade(s) clos, {r['ouvertes']} position(s) ouverte(s)"
        return r
    except Exception as e:
        DIAG["test_e_erreur"] = f"{type(e).__name__}: {e}"[:160]
        return None


DEBUT_DEMO = (dt.date.today() - dt.timedelta(days=200)).isoformat()
ESSAI_DEMO = (dt.date.today() - dt.timedelta(days=100)).isoformat()      # en démonstration : démarre il y a 200 jours


def diagnostic_essai(donnees, analyses, demo):
    """Tous les doji journaliers de la période d'essai, par action : stop, tendance sur 6 mois, et si c'est un signal de la méthode
    de base (sinon, pourquoi non)."""
    try:
        debut = pd.Timestamp(ESSAI_DEMO if demo else ESSAI_DEBUT)
        dates = sorted({d for df in donnees.values() for d in df.index})
        avant_d = [d for d in dates if d < debut]
        depart = avant_d[-1] if avant_d else dates[0]
        n_tend = SEMAINES_TENDANCE * 5
        sortie = {}
        for code, a in analyses.items():
            df = donnees[code]
            idx = np.where((a.doji.values) & (a.index >= depart) & a.mm50.notna().values)[0]
            if not len(idx):
                continue
            t6 = tendance_6_mois(df, a.mm50)
            part = (df.Close > a.mm50).astype(float).rolling(n_tend).mean()
            lignes = []
            for i in idx:
                cl_ = float(df.Close.iloc[i])
                n = niveaux(cl_, float(df.Low.iloc[i]), float(a.mm50.iloc[i]))
                base = bool(a.signal.iloc[i])
                ne = df.index[i + 1].strftime("%Y-%m-%d") if i + 1 < len(df) else ""
                j = int(a.jours_sous.iloc[i])
                ecart, pj, mh = round(float(a.ecart.iloc[i]), 1), None, 0
                if j > 0:
                    av = i - j
                    p = part.iloc[av] if av >= 0 else np.nan
                    pj = None if p != p else round(float(p) * 100)
                    mh = int(bool(a.mm50.iloc[av] > a.mm50.iloc[av - n_tend])) if av - n_tend >= 0 else 0
                lignes.append([a.index[i].strftime("%Y-%m-%d"), round((cl_ - n["stop"]) / cl_ * 100, 2), int(bool(t6.iloc[i])), ne,
                               int(base), ecart, j, pj, mh])
            sortie[code] = lignes
        return sortie
    except Exception as e:
        DIAG["diag_erreur"] = f"{type(e).__name__}: {e}"[:160]
        return None


def construire_donnees(donnees, zones, demo, taux=None, changes=None):
    """Toutes les données affichées par la page (le calcul reste ici, l'affichage se fait dans le navigateur)."""
    signaux, repli, cours, histo, analyses = [], [], {}, [], {}
    for code, df in donnees.items():
        cours[code] = [_num(df.Close.iloc[-1]), _num(df.Close.iloc[-2]), f"{df.index[-1]:%d/%m}"]
        a = analyser(df)
        analyses[code] = a
        d = a.iloc[-1]
        # signaux des 4 séances précédentes et ce qui s'est passé depuis (stop ou objectif touché en premier)
        for i in range(max(0, len(df) - 5), len(df) - 1):
            if not a.alerte.iloc[i]:
                continue
            cl = df.Close.iloc[i]
            niv = niveaux(cl, df.Low.iloc[i], a.mm50.iloc[i])
            etat = "cours"
            for j in range(i + 1, len(df)):
                if df.Low.iloc[j] <= niv["stop"]:
                    etat = "stop"
                    break
                if df.High.iloc[j] >= niv["objectif"]:
                    etat = "objectif"
                    break
            histo.append({"c": code, "d": f"{df.index[i]:%Y-%m-%d}", "k": _num(cl), "stop": _num(niv["stop"]),
                          "obj": _num(niv["objectif"]), "now": _num(df.Close.iloc[-1]),
                          "since": _num((df.Close.iloc[-1] / cl - 1) * 100, 2), "etat": etat})
        if not d.repli:
            continue
        fiche = {"c": code, "p20": _num((df.Close.iloc[-1] / df.Close.iloc[-21] - 1) * 100, 2),
                 "ecart": _num(d.ecart, 2), "j": int(d.jours_sous), "h": _num(d.hausse_avant, 1)}
        if d.alerte:
            fiche["nv"] = bool(not a.alerte.iloc[-5:-1].any())
            n = niveaux(df.Close.iloc[-1], df.Low.iloc[-1], d.mm50)
            fiche.update({"stop": _num(n["stop"]), "omin": _num(n["ouv_min"]), "obj": _num(n["objectif"]), "risque": _num(n["risque_pct"], 2),
                          "gain": _num(n["gain_pct"], 2), "ratio": _num(n["ratio"], 2) or 0, "verdict": n["verdict"]})
            signaux.append(fiche)
        else:
            repli.append(fiche)
    codes_signal = {s["c"] for s in signaux}
    # ventes selon les règles officielles, pour toutes les actions (la page ne garde que celles du portefeuille) : [jour du doji, jour du signal]
    ventes, seances = {}, {}
    for codes in _par_marche(list(donnees)):
        seances[marche(codes[0])] = [f"{d:%Y-%m-%d}" for d in sorted({d for c in codes for d in donnees[c].index[-SEANCES_VENTE:]})[-SEANCES_VENTE:]]
    for code, a in analyses.items():
        i = np.flatnonzero(a.vente.values)
        i = i[i >= max(1, len(a) - SEANCES_VENTE)]
        if len(i):
            ventes[code] = [[f"{a.index[k - 1]:%Y-%m-%d}", f"{a.index[k]:%Y-%m-%d}"] for k in i]
    top = [{"c": c, "cours": _num(cl, 2), "perf": _num(p, 2), "date": f"{d:%d/%m}", "sig": c in codes_signal}
           for c, z, cl, p, d in classement_hausses(donnees, zones)]
    derniere = max(df.index[-1] for df in donnees.values())
    prioritaires = [s["c"] for s in signaux] + [r["c"] for r in repli] + [t["c"] for t in top]
    ordre = list(dict.fromkeys(prioritaires + sorted(donnees)))
    evt, evt_n = evenements(ordre, demo)
    DIAG["evt_n"], DIAG["evt_total"], DIAG["evt_avec"] = evt_n, len(ordre), len(evt)
    # simulateur et essais : toujours la liste d'origine (sauf test C), pour ne pas changer les règles officielles 2027
    d_sim, a_sim = {c: df for c, df in donnees.items() if c in ZONES_SIM}, {c: a for c, a in analyses.items() if c in ZONES_SIM}
    return {"ventes": ventes, "seances": seances, "duree_vente": REGLES_OFFICIELLES["duree_max"], "evt": evt, "evt_n": evt_n, "histo": histo, "maj": f"{dt.datetime.now(ZoneInfo('Europe/Paris')):%d/%m/%Y à %H:%M}", "seance": f"{derniere:%d/%m/%Y}",
            "demo": bool(demo), "n": len(donnees), "total": len(zones), "taux": _num(taux, 5) if taux else None, "tx": {d: _num(v, 5) for d, v in (changes or {}).items()}, "fx": CHANGES,
            "dv": {c: devise(c) for c in donnees if devise(c) != ("€" if c.endswith(".PA") else "$")}, "ordre": list(ACTIONS) + list(EUROPE), "sem": SEMAINES_TENDANCE,
            "indices": indices_mensuels(demo), "sim": simulation(d_sim, a_sim, taux, demo), "essai": simulation(d_sim, a_sim, taux, demo, True), "test_a": resume_test_a(d_sim, a_sim, taux, demo), "test_b": resume_test_b(d_sim, taux, demo), "test_c": resume_test_c(donnees, analyses, taux, demo), "test_d": resume_test_d(d_sim, a_sim, taux, demo), "test_e": resume_test_e(d_sim, taux, demo), "diag": diagnostic_essai(d_sim, a_sim, demo), "prt": URL_PRT, "noms": {c: NOMS.get(c, c) for c in donnees}, "zones": {c: zones[c] for c in donnees},
            "pea": {c: 3 if c in BOURSE_DIRECT else 1 if c in PEA else 2 for c in donnees if c in PEA or c in PEA_A_VERIFIER}, "ticks": {c: ticker_prt(c) for c in donnees}, "cours": cours, "signaux": signaux, "repli": repli, "top": top}


def construire_rapport(donnees, zones, demo, taux=None, changes=None):
    data = json.dumps(construire_donnees(donnees, zones, demo, taux, changes), ensure_ascii=False,
                      separators=(",", ":")).replace("<", "\\u003c")
    try:                                             # sans ce fichier, la page marche mais n'envoie pas la liste toute seule
        nacl = (Path(__file__).resolve().parent / "nacl-fast.min.js").read_text(encoding="utf-8")
    except OSError:
        nacl = ""
    try:                                             # police Archivo (licence libre OFL) ; sans ce fichier, la page prend celle de l'appareil
        octets = (Path(__file__).resolve().parent / "police-archivo.woff2").read_bytes()
        police = ('@font-face{font-family:Archivo;font-weight:100 900;font-display:swap;src:url(data:font/woff2;base64,'
                  + base64.b64encode(octets).decode() + ') format("woff2")}\n')
    except OSError:
        police = ""
    return (PAGE.replace("@@NACL@@", nacl).replace("@@POLICE@@", police).replace("@@ICONE@@", ICONE).replace("@@CSS@@", CSS)
            .replace("@@DATA@@", data).replace("@@JS@@", JS))


def main():
    demo = "--demo" in sys.argv
    zones = ZONES
    donnees = (donnees_demo if demo else telecharger)(list(zones))
    if not donnees:
        sys.exit("Aucune donnée reçue : vérifiez la connexion ou mettez yfinance à jour.")
    sortie = Path("tableau_de_bord.html").resolve()
    taux = taux_eurusd(demo)
    changes = taux_changes(demo, taux)
    sortie.write_text(construire_rapport(donnees, zones, demo, taux, changes), encoding="utf-8")
    print(f"Tableau de bord créé : {sortie}")
    manquants = sorted(c for c in zones if c not in donnees)
    print(f"VERIFICATION : {len(donnees)} actions analysées sur {len(zones)}"
          + (f" ; sans données ({len(manquants)}) : {', '.join(manquants[:40])}{' …' if len(manquants) > 40 else ''}" if manquants else ""))
    print("VERIFICATION : taux EUR/USD " + (f"{taux:.4f}" if taux else "indisponible (les équivalents en euros seront absents)"))
    print("VERIFICATION : autres taux de change : " + (", ".join(f"{d} {v:.4f}" for d, v in changes.items() if d != "$") or "indisponibles"))
    derniere = max(df.index[-1] for df in donnees.values())
    print(f"VERIFICATION : dernière séance {derniere:%d/%m/%Y}")
    print("VERIFICATION : indices pour la comparaison : " + (str(DIAG["indices_n"]) + " sur 3" if "indices_n" in DIAG else "voir ci-dessous") + (" ; erreur : " + DIAG["indices_erreur"] if "indices_erreur" in DIAG else ""))
    anciennes = sorted(c for c, df in donnees.items() if df.index[-1] < derniere)
    print(f"VERIFICATION : {len(anciennes)} action(s) dont la dernière bougie est plus ancienne"
          + (" : " + ", ".join(f"{c} ({donnees[c].index[-1]:%d/%m})" for c in anciennes[:25]) if anciennes else ""))
    if "sim_erreur" in DIAG:
        print("VERIFICATION : simulateur en erreur : " + DIAG["sim_erreur"])
    elif "sim_trades" in DIAG:
        print(f"VERIFICATION : simulateur : {DIAG['sim_trades']} trade(s) clos, {DIAG['sim_ouvertes']} position(s) ouverte(s)"
              + (" ; taux EUR/USD du jour utilisé faute d'historique" if DIAG.get("sim_fx_fixe") else ""))
    if "essai_erreur" in DIAG:
        print("VERIFICATION : essai sur le passé en erreur : " + DIAG["essai_erreur"])
    elif "essai_trades" in DIAG:
        print(f"VERIFICATION : essai sur le passé depuis {ESSAI_DEBUT} : {DIAG['essai_trades']} trade(s) clos, {DIAG['essai_ouvertes']} position(s) ouverte(s)")
    if "test_a_erreur" in DIAG:
        print("VERIFICATION : test A en erreur : " + DIAG["test_a_erreur"])
    elif "test_a_trades" in DIAG:
        print(f"VERIFICATION : test A depuis {ESSAI_DEBUT} : {DIAG['test_a_trades']} trade(s) clos")
    if "test_b_erreur" in DIAG:
        print("VERIFICATION : test B en erreur : " + DIAG["test_b_erreur"])
    elif "test_b" in DIAG:
        print(f"VERIFICATION : test B depuis {ESSAI_DEBUT} : {DIAG['test_b']}")
    if "test_c_erreur" in DIAG:
        print("VERIFICATION : test C en erreur : " + DIAG["test_c_erreur"])
    elif "test_c_trades" in DIAG:
        print(f"VERIFICATION : test C depuis {ESSAI_DEBUT} : {DIAG['test_c_trades']} trade(s) clos")
    if "test_d_erreur" in DIAG:
        print("VERIFICATION : test D en erreur : " + DIAG["test_d_erreur"])
    elif "test_d_trades" in DIAG:
        print(f"VERIFICATION : test D depuis {ESSAI_DEBUT} : {DIAG['test_d_trades']} trade(s) clos")
    if "test_e_erreur" in DIAG:
        print("VERIFICATION : test E en erreur : " + DIAG["test_e_erreur"])
    elif "test_e" in DIAG:
        print(f"VERIFICATION : test E depuis {ESSAI_DEBUT} : {DIAG['test_e']}")
    if "diag_erreur" in DIAG:
        print("VERIFICATION : détail par action en erreur : " + DIAG["diag_erreur"])
    print(f"VERIFICATION : date du serveur (UTC) {dt.datetime.now(dt.timezone.utc):%d/%m/%Y %H:%M}")
    if "retard_avant" in DIAG:
        print(f"VERIFICATION : rattrapage des bougies en retard : {DIAG['retard_avant']} avant, "
              f"{DIAG.get('retard_apres_jour', '?')} après nouvelle demande, {DIAG['retard_apres']} après reconstitution horaire "
              f"({DIAG.get('reconstruites', 0)} reconstituée(s))")
    if "evt_n" in DIAG:
        print(f"VERIFICATION : annonces (résultats, dividendes) : Yahoo a répondu pour {DIAG['evt_n']} actions sur {DIAG['evt_total']}, "
              f"{DIAG['evt_avec']} ont une annonce dans les {HORIZON_ANNONCES} prochains jours")
    for k, v in DIAG.items():
        if k.startswith("SJM_"):
            print(f"VERIFICATION : SJM téléchargé ({k[4:]}) : {v}")
    for c in ("SJM", "AAPL", "MSFT", "MC.PA"):
        if c in donnees:
            print(f"VERIFICATION : {c} clôture {donnees[c].Close.iloc[-1]:.2f} le {donnees[c].index[-1]:%d/%m/%Y}")
    if "--sans-ouvrir" not in sys.argv:
        webbrowser.open(sortie.as_uri())


if __name__ == "__main__":
    main()
