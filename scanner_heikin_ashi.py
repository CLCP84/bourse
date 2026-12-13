#!/usr/bin/env python3
"""Scanner Heikin Ashi : doji puis 2 bougies vertes + MM20 croisant la MM50 à la hausse.

Installation : pip install yfinance pandas
Utilisation  : python scanner_heikin_ashi.py          (cours réels, Yahoo Finance)
               python scanner_heikin_ashi.py --demo   (données FICTIVES, pour essayer)
Résultat     : tableau_de_bord.html (à ouvrir dans un navigateur)
"""
import sys
import html
from urllib.parse import quote, quote_plus
import datetime as dt
import json
import urllib.request
from zoneinfo import ZoneInfo
import webbrowser
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------- RÉGLAGES (modifiables) ----------------
SEUIL_DOJI = 0.10        # corps HA <= 10 % de l'amplitude de la bougie
FENETRE_CROISEMENT = 5   # croisement MM20/MM50 datant de 5 séances au plus
HORIZON_TEST = 20        # test historique : performance 20 séances après le signal
HISTORIQUE = "3y"
NB_TOP = 10              # nombre d'actions dans le classement des plus fortes hausses de la veille
NB_VALEURS_ACTUS = 12    # nombre d'actions dont on affiche les actualités
NB_TITRES = 4            # titres affichés par action
AGE_MAX_ACTU_H = 72      # on ne garde que les actualités des 72 dernières heures
URL_PRT = "https://www.prorealtime.com/fr/web"             # adresse de votre ProRealTime Web (ex. https://...) ; vide = bouton masqué
TRADUIRE_EN_FRANCAIS = True   # traduction automatique des titres d'actualités

# Liste de départ (codes Yahoo Finance). Ajoutez ou retirez librement.
ACTIONS = {
    "Euronext Paris": "AC.PA AI.PA AIR.PA ALO.PA MT.PA CS.PA BNP.PA EN.PA CAP.PA CA.PA ACA.PA BN.PA DSY.PA EDEN.PA ENGI.PA EL.PA ERF.PA RMS.PA KER.PA LR.PA OR.PA MC.PA ML.PA ORA.PA RI.PA PUB.PA RNO.PA SAF.PA SGO.PA SAN.PA SU.PA GLE.PA STLAP.PA STMPA.PA HO.PA TTE.PA URW.PA VIE.PA DG.PA BVI.PA ENX.PA FGR.PA ADP.PA AF.PA AKE.PA AMUN.PA AYV.PA BIM.PA BOL.PA COFA.PA COV.PA AM.PA DEC.PA DIM.PA ELIS.PA ERA.PA ETL.PA EXA.PA FDJU.PA FRVIA.PA GFC.PA GTT.PA ICAD.PA IDL.PA IPN.PA IPS.PA LI.PA MF.PA MMT.PA NEX.PA NK.PA NXI.PA OVH.PA QDT.PA RCO.PA RUI.PA RXL.PA SCR.PA SESG.PA SK.PA SOI.PA SOP.PA SPIE.PA SW.PA TEP.PA TFI.PA TKO.PA TRI.PA UBI.PA VK.PA VRLA.PA WLN.PA ATO.PA CLARI.PA MERY.PA BEN.PA VIRP.PA ALTA.PA",
    "S&P 500": "MMM AOS ABT ABBV ACN ADBE AMD AFL A APD ABNB AKAM ALB ARE ALGN ALLE LNT ALL GOOGL GOOG MO AMZN AMCR AEE AEP AXP AIG AMT AWK AMP AME AMGN APH ADI AON APA APO AAPL AMAT APP APTV ACGL ADM ARES ANET AJG AIZ T ATO ADSK ADP AZO AVY AXON BKR BALL BAC BAX BDX BRK-B BBY BIIB BLK BX XYZ BE BNY BA BKNG BSX BMY AVGO BR BRO BF-B BG BXP CHRW CDNS CPT COF CAH CCL CARR CVNA CASY CAT CBOE CBRE CDW COR CNC CNP CF CRL SCHW CHTR CVX CMG CB CHD CIEN CI CINF CTAS CSCO C CFG CLX CME CMS KO CTSH COHR COIN CL CMCSA FIX COP ED STZ CEG COO CPRT GLW CPAY CSGP COST CRH CRWD CCI CSX CMI CVS DHR DRI DDOG DVA DECK DE DELL DAL DVN DXCM FANG DLR DG DLTR D DPZ DASH DOV DOW DHI DTE DUK DD ETN EBAY ECHO ECL EIX EW ELV EME EMR ETR EOG EQT EFX EQIX ERIE ESS EL EG EVRG P ES EXC EXE EXPE EXPD EXR XOM FFIV FDS FICO FAST FRT FDX FDXF FERG FIS FITB FSLR FE FISV FLEX F FTNT FTV FOXA FOX BEN FCX GRMN IT GE GEHC GEV GEN GNRC GD GIS GM GPC GILD GPN GL GDDY GS HAL HIG HAS HCA DOC HSIC HSY HPE HLT HD HONA HON HRL HST HWM HPQ HUBB HUM HBAN HII IBM IEX IDXX ITW ILMN INCY IR PODD INTC IBKR ICE IFF IP INTU ISRG IVZ INVH IQV IRM JBHT JBL JKHY J JNJ JCI JPM KDP KEY KEYS KMB KIM KMI KKR KLAC KHC KR LHX LH LRCX LVS LDOS LEN LII LLY LIN LYV LMT L LOW LULU LITE LYB MTB MPC MAR MRSH MLM MRVL MAS MA MKC MCD MCK MDT MRK META MET MTD MGM MCHP MU MSFT MAA MRNA MDLZ MPWR MNST MCO MS MOS MSI MSCI NDAQ NTAP NFLX NEM NWSA NWS NEE NKE NI NDSN NSC NTRS NOC NCLH NRG NUE NVDA NVR NXPI ORLY OXY OKTA ODFL OMC ON OKE ORCL OTIS PCAR PKG PLTR PANW PH PAYX PYPL PNR PEP PFE PCG PM PSX PNW PNC PPG PPL PFG PG PGR PLD PRU PTC PEG PSA PHM Q QCOM PWR DGX RL RJF RDDT O REG REGN RF RSG RMD RVTY HOOD RKT ROK ROL ROP ROST RCL RTX SPGI CRM SNDK SBAC SLB STX SRE NOW SN SHW SPG SKYD SWKS SJM SW SNA SOLV SO LUV SWK SBUX STT STLD STE SYK SMCI SYF SNPS SYY TMUS TROW TTWO TPR TRGP TGT TEL TDY TER TSLA TXN TPL TXT TMO TJX TKO TSCO TT TDG TRV TRMB TFC TWLO TYL TSN USB UBER UDR ULTA UNP UAL UPS URI UNH UHS VLO VEEV VTR VLTO VRSN VRSK VZ VRTX VRT VTRS VICI V VST VMRK VMC VYLR WRB GWW WAB WMT DIS WM WAT WEC WFC WELL WST WDC WY WSM WMB WTW WDAY WYNN XEL XYL YUM ZBRA ZBH ZTS",
    "Nasdaq": "AAPL MSFT NVDA AMZN META GOOGL TSLA AVGO COST NFLX ASML TMUS CSCO PEP LIN ADBE AMD AZN TXN QCOM INTU ISRG PDD AMGN BKNG HON AMAT ADP VRTX CMCSA PANW GILD ADI MU LRCX SBUX MELI KLAC REGN CRWD INTC CDNS SNPS CTAS MDLZ MAR PYPL ORLY ABNB MRVL CEG CSX FTNT DASH WDAY ADSK NXPI ROP CPRT PCAR AEP KDP FANG DDOG ODFL MNST FAST ROST PAYX TTD EA XEL VRSK KHC EXC LULU CCEP IDXX CTSH GEHC TEAM DXCM ON CDW GFS TTWO BIIB ZS MDB CSGP ARM APP PLTR AXON MSTR SHOP MCHP CHTR",
}

# Chaque code avec sa ou ses places (ex. "S&P 500 + Nasdaq" quand il est dans les deux)
ZONES = {}
for _zone, _liste in ACTIONS.items():
    for _code in _liste.split():
        ZONES[_code] = f"{ZONES[_code]} + {_zone}" if _code in ZONES else _zone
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


def analyser(df):
    """Ajoute à chaque séance les conditions de la stratégie."""
    ha = heikin_ashi(df)
    amplitude = ha.h - ha.l
    doji = (amplitude > 0) & ((ha.c - ha.o).abs() <= SEUIL_DOJI * amplitude)
    verte = (ha.c > ha.o) & ~doji
    # doji, puis 1re verte, puis 2e verte (= séance du signal)
    motif = doji.shift(2, fill_value=False) & verte.shift(1, fill_value=False) & verte

    mm20 = df.Close.rolling(20).mean()
    mm50 = df.Close.rolling(50).mean()
    croise = (mm20 > mm50) & (mm20.shift(1) <= mm50.shift(1))
    recent = croise.astype(int).rolling(FENETRE_CROISEMENT, min_periods=1).max() == 1
    monte = (df.Close > mm20) & (df.Close > df.Close.shift(20))

    ha["mm20"], ha["mm50"] = mm20, mm50
    ha["motif"] = motif
    ha["croisement"] = recent & (mm20 > mm50)
    ha["monte"] = monte
    ha["signal"] = ha.motif & ha.croisement & ha.monte
    return ha


def telecharger(codes):
    try:
        import yfinance as yf
    except ImportError:
        sys.exit("Module manquant : pip install yfinance pandas")
    donnees = {}
    for i in range(0, len(codes), 150):          # par lots, pour ne pas surcharger Yahoo
        lot = codes[i:i + 150]
        brut = yf.download(lot, period=HISTORIQUE, interval="1d", group_by="ticker",
                           auto_adjust=True, progress=False)
        for code in lot:
            try:
                df = brut[code][["Open", "High", "Low", "Close"]].dropna()
            except KeyError:
                continue
            # on ignore la bougie du jour, possiblement inachevée
            df = df[df.index.date < dt.date.today()]
            if len(df) >= 70:
                donnees[code] = df
    return donnees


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


def graphique(a, n=60):
    """Graphique SVG : bougies Heikin Ashi, MM20 (orange), MM50 (bleu)."""
    d = a.tail(n)
    bas = np.nanmin([d.l.min(), d.mm50.min()])
    haut = np.nanmax([d.h.max(), d.mm50.max()])
    y = lambda v: 150 - (v - bas) / ((haut - bas) or 1) * 140
    s = ['<svg viewBox="0 0 360 160" width="100%">']
    for i, r in enumerate(d.itertuples()):
        x = i * 6 + 3
        coul = "#1a9e5c" if r.c > r.o else "#d64545"
        s.append(f'<line x1="{x}" x2="{x}" y1="{y(r.h):.1f}" y2="{y(r.l):.1f}" stroke="{coul}"/>')
        s.append(f'<rect x="{x-2}" width="4" y="{y(max(r.o, r.c)):.1f}" '
                 f'height="{max(abs(y(r.o)-y(r.c)), 1):.1f}" fill="{coul}"/>')
    for col, coul in (("mm20", "#e8890c"), ("mm50", "#2f6fdb")):
        pts = " ".join(f"{i*6+3},{y(v):.1f}" for i, v in enumerate(d[col]) if not np.isnan(v))
        s.append(f'<polyline points="{pts}" fill="none" stroke="{coul}" stroke-width="1.5"/>')
    return "".join(s) + "</svg>"


_cache_traduction = {}
_echecs_traduction = [0]


def traduire(texte):
    """Traduit un titre en français (service gratuit de Google Translate). Échec : titre d'origine."""
    if not TRADUIRE_EN_FRANCAIS or _echecs_traduction[0] >= 3:
        return texte
    if texte in _cache_traduction:
        return _cache_traduction[texte]
    try:
        url = ("https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=fr&dt=t&q="
               + quote_plus(texte))
        requete = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(requete, timeout=10) as r:
            donnees = json.loads(r.read().decode("utf-8"))
        fr = "".join(seg[0] for seg in donnees[0] if seg and seg[0]).strip()
        _echecs_traduction[0] = 0
    except Exception:
        _echecs_traduction[0] += 1
        return texte
    _cache_traduction[texte] = fr or texte
    return _cache_traduction[texte]


def boutons_prt(nom):
    """Bouton pour copier le nom (à coller dans la recherche de ProRealTime) et lien vers ProRealTime."""
    lien = (f'<a class="voir" href="{html.escape(URL_PRT, quote=True)}" target="_blank" rel="noopener">'
            f'Ouvrir ProRealTime ↗</a> ' if URL_PRT else "")
    return (f'{lien}<button type="button" class="copier" data-nom="{html.escape(nom, quote=True)}">'
            f'Copier le nom</button>')


def lire_actu(n):
    """Extrait titre, lien, source et date d'une actualité Yahoo (ancien et nouveau format)."""
    c = n.get("content") if isinstance(n.get("content"), dict) else n
    titre = c.get("title")
    lien = None
    for cle in ("canonicalUrl", "clickThroughUrl"):
        if isinstance(c.get(cle), dict) and c[cle].get("url"):
            lien = c[cle]["url"]
            break
    lien = lien or c.get("link")
    fournisseur = c.get("provider")
    source = fournisseur.get("displayName") if isinstance(fournisseur, dict) else c.get("publisher")
    brut = c.get("pubDate") or c.get("providerPublishTime")
    try:
        if isinstance(brut, (int, float)):
            date = dt.datetime.fromtimestamp(brut, tz=dt.timezone.utc)
        else:
            date = dt.datetime.fromisoformat(str(brut).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        date = None
    if not titre or not lien or not str(lien).startswith(("http://", "https://")):
        return None
    return {"titre": titre, "lien": lien, "source": source or "Yahoo Finance", "date": date}


def titres_yahoo(code):
    """Actualités Yahoo Finance récentes pour une action. En cas d'échec : liste vide."""
    try:
        import yfinance as yf
        bruts = yf.Ticker(code).news or []
    except Exception:
        return []
    limite = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=AGE_MAX_ACTU_H)
    resultat = []
    for n in bruts:
        try:
            a = lire_actu(n)
        except Exception:
            a = None
        if a and (a["date"] is None or a["date"] >= limite):
            resultat.append(a)
    return resultat


def liens_recherche(nom, code):
    """Liens de recherche d'actualités sur les sites demandés (simples liens, rien n'est copié)."""
    def google(site):
        return "https://www.google.com/search?tbm=nws&hl=fr&q=" + quote_plus(f"site:{site} {nom}")
    return [("Yahoo Finance", "https://fr.finance.yahoo.com/quote/" + quote(code) + "/news"),
            ("Investing.com", google("investing.com")),
            ("Bourse Direct", google("boursedirect.fr"))]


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


def construire_rapport(donnees, zones, demo):
    signaux, surveiller, passes = [], [], []
    for code, df in donnees.items():
        a = analyser(df)
        dernier = a.iloc[-1]
        perf20 = (df.Close.iloc[-1] / df.Close.iloc[-21] - 1) * 100
        ligne = (code, zones[code], df.Close.iloc[-1], perf20, df.index[-1].date(), a)
        if dernier.signal:
            signaux.append(ligne)
        elif dernier.monte and (dernier.croisement or (dernier.motif and dernier.mm20 > dernier.mm50)):
            manque = "motif Heikin Ashi" if dernier.croisement else "croisement récent"
            surveiller.append(ligne + (manque,))
        # test historique : achat à la clôture du lendemain, revente HORIZON_TEST séances après
        for i in np.flatnonzero(a.signal.values):
            if i + 1 + HORIZON_TEST < len(df):
                passes.append(df.Close.iloc[i + 1 + HORIZON_TEST] / df.Close.iloc[i + 1] - 1)

    signaux.sort(key=lambda x: -x[3])
    surveiller.sort(key=lambda x: -x[3])

    top = classement_hausses(donnees, zones)
    codes_actus = list(dict.fromkeys([l[0] for l in top] + [x[0] for x in signaux]))
    actus = {}
    if not demo:
        for code in codes_actus:
            titres = titres_yahoo(code)
            if titres:
                actus[code] = sorted(titres, key=lambda a: a["date"] or dt.datetime.min.replace(tzinfo=dt.timezone.utc),
                                     reverse=True)
    # les actions qui font le plus parler en premier
    classees = sorted(actus, key=lambda c: -len(actus[c]))[:NB_VALEURS_ACTUS]

    def ligne_top(rang, l):
        code, zone, cours, perf, date = l
        nom = html.escape(NOMS.get(code, code))
        lien = "https://fr.finance.yahoo.com/quote/" + quote(code)
        signal = " ✔ signal complet" if any(x[0] == code for x in signaux) else ""
        return (f'<tr><td>{rang}</td><td><a href="{lien}" target="_blank" rel="noopener"><b>{nom}</b></a> '
                f'<small>({html.escape(code)})</small></td><td>{zone}</td>'
                f'<td class="n">{cours:.2f}</td><td class="n hausse">{perf:+.2f} %</td>'
                f'<td>{date:%d/%m}</td><td><small>{signal}</small></td><td>{boutons_prt(NOMS.get(code, code))}</td></tr>')

    bloc_top = ('<div class="tab"><table><tr><th>#</th><th>Action</th><th>Marché</th><th>Clôture</th>'
                '<th>Hausse</th><th>Séance</th><th></th><th>ProRealTime</th></tr>'
                + "".join(ligne_top(i, l) for i, l in enumerate(top, 1)) + '</table></div>') if top else \
        "<p>Classement indisponible.</p>"

    def carte_actus(code):
        nom = NOMS.get(code, code)
        items = "".join(
            f'<li><a href="{html.escape(a["lien"], quote=True)}" target="_blank" rel="noopener" '
            f'title="Titre d\'origine : {html.escape(a["titre"], quote=True)}">{html.escape(traduire(a["titre"]))}</a> '
            f'<small>{html.escape(str(a["source"]))}'
            f'{" · " + a["date"].astimezone(ZoneInfo("Europe/Paris")).strftime("%d/%m %H:%M") if a["date"] else ""}</small></li>'
            for a in actus[code][:NB_TITRES])
        liens = " · ".join(f'<a href="{html.escape(u, quote=True)}" target="_blank" rel="noopener">{s}</a>'
                           for s, u in liens_recherche(nom, code))
        return (f'<div class="carte"><b>{html.escape(nom)}</b> <small>({html.escape(code)}) · '
                f'{len(actus[code])} article(s)</small><ul>{items}</ul>'
                f'<small>Plus d\'actualités : {liens}</small></div>')

    if demo:
        bloc_actus = "<p>Actualités indisponibles en mode démo.</p>"
    elif classees:
        bloc_actus = '<div class="g">' + "".join(carte_actus(c) for c in classees) + "</div>"
    else:
        bloc_actus = "<p>Aucune actualité récente trouvée sur Yahoo Finance pour ces actions.</p>"

    def carte(x):
        code, zone, cours, perf, date, a = x[:6]
        note = f"<br><em>Manque : {x[6]}</em>" if len(x) > 6 else ""
        nom = html.escape(NOMS.get(code, code))
        lien = "https://fr.finance.yahoo.com/quote/" + quote(code)
        return (f'<div class="carte"><a href="{lien}" target="_blank" rel="noopener"><b>{nom}</b></a> '
                f'<small>({html.escape(code)})</small> · {zone}<br>'
                f'Clôture {cours:.2f} ({date:%d/%m/%Y}) · 20 séances : {perf:+.1f} %{note}'
                f'{graphique(a)}'
                f'<a class="voir" href="{lien}" target="_blank" rel="noopener">Voir le cours détaillé ↗</a><br>'
                f'{boutons_prt(NOMS.get(code, code))}</div>')

    if passes:
        p = np.array(passes)
        test = (f"{len(p)} signaux passés. Après {HORIZON_TEST} séances : {np.mean(p > 0):.0%} "
                f"en hausse, performance moyenne {p.mean():+.2%}, médiane {np.median(p):+.2%}, "
                f"pire cas {p.min():+.1%} (hors frais).")
    else:
        test = "Aucun signal passé exploitable."

    alerte = '<p class="demo">MODE DÉMO : cours FICTIFS, ne pas utiliser pour investir.</p>' if demo else ""
    vide = "<p>Aucune action aujourd'hui.</p>"
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Scanner Heikin Ashi</title>
<style>body{{font-family:system-ui,sans-serif;margin:16px;background:#f6f7f9;color:#1c2430}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}}
.carte{{background:#fff;border:1px solid #dde1e7;border-radius:8px;padding:12px}}
a{{color:#2f6fdb;text-decoration:none}}a:hover{{text-decoration:underline}}
.voir{{display:inline-block;margin-top:6px;font-size:14px}}
.demo{{background:#ffe3a3;padding:10px;font-weight:bold}}
.tab{{overflow-x:auto;background:#fff;border:1px solid #dde1e7;border-radius:8px}}
table{{border-collapse:collapse;width:100%}}th,td{{padding:8px 10px;text-align:left;border-bottom:1px solid #eef0f3;white-space:nowrap}}
th{{font-size:13px;color:#5b6675}}td:last-child{{white-space:normal;min-width:150px}}.n{{text-align:right;font-variant-numeric:tabular-nums}}.hausse{{color:#1a9e5c;font-weight:600}}
button.copier{{font:inherit;font-size:13px;margin-top:6px;padding:3px 8px;border:1px solid #c9d0da;border-radius:6px;background:#fff;cursor:pointer}}
ul{{padding-left:18px;margin:8px 0}}li{{margin-bottom:6px}}</style></head><body>
<h1>Scanner Heikin Ashi</h1>{alerte}
<p>{len(donnees)} actions analysées sur {len(zones)} · généré le {dt.datetime.now(ZoneInfo('Europe/Paris')):%d/%m/%Y %H:%M} (heure de Paris)<br>
Bougies : Heikin Ashi · <span style="color:#e8890c">MM20</span> · <span style="color:#2f6fdb">MM50</span></p>
<h2>Signaux complets ({len(signaux)})</h2><div class="g">{"".join(map(carte, signaux)) or vide}</div>
<h2>À surveiller ({len(surveiller)})</h2><div class="g">{"".join(map(carte, surveiller)) or vide}</div>
<h2>Plus fortes hausses de la veille (top {NB_TOP})</h2>
<p><small>Dernière séance terminée de chacune des {len(donnees)} actions analysées.</small></p>{bloc_top}
<h2>Actualités des valeurs en vue</h2>
<p><small>Titres Yahoo Finance des 72 dernières heures, traduits automatiquement en français (le titre d'origine s'affiche au survol), pour les plus fortes hausses et les signaux complets,
classés par nombre d'articles. Liens de recherche vers Investing.com et Bourse Direct sous chaque action.</small></p>{bloc_actus}
<h2>Test sur le passé</h2><p>{test}</p>
<p><small>Outil d'aide à l'analyse, pas un conseil en investissement. Le passé ne préjuge pas de l'avenir.
L'éligibilité au PEA est à vérifier auprès de votre courtier.</small></p>
<script>document.addEventListener('click',function(e){{var b=e.target.closest('button.copier');if(!b)return;
var n=b.dataset.nom;function ok(){{b.textContent='Copié ✓';setTimeout(function(){{b.textContent='Copier le nom'}},1500)}}
if(navigator.clipboard){{navigator.clipboard.writeText(n).then(ok,function(){{window.prompt('Copiez le nom :',n)}})}}
else{{window.prompt('Copiez le nom :',n)}}}});</script></body></html>"""


def main():
    demo = "--demo" in sys.argv
    zones = ZONES
    donnees = (donnees_demo if demo else telecharger)(list(zones))
    if not donnees:
        sys.exit("Aucune donnée reçue : vérifiez la connexion ou mettez yfinance à jour.")
    sortie = Path("tableau_de_bord.html").resolve()
    sortie.write_text(construire_rapport(donnees, zones, demo), encoding="utf-8")
    print(f"Tableau de bord créé : {sortie}")
    if "--sans-ouvrir" not in sys.argv:
        webbrowser.open(sortie.as_uri())


if __name__ == "__main__":
    main()
