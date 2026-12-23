#!/usr/bin/env python3
"""Scanner Heikin Ashi : action en tendance haussière depuis des semaines, repassée sous la MM50
(repli, en journalier), qui forme une bougie doji = signal d'achat à court terme.

Installation : pip install yfinance pandas
Utilisation  : python scanner_heikin_ashi.py          (cours réels, Yahoo Finance)
               python scanner_heikin_ashi.py --demo   (données FICTIVES, pour essayer)
Résultat     : tableau_de_bord.html (à ouvrir dans un navigateur)
"""
import sys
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
    """Ajoute à chaque séance les conditions de la stratégie :
    1) tendance haussière pendant plusieurs semaines (cours au-dessus de la MM50, MM50 qui monte) ;
    2) puis le cours repasse sous la MM50 (repli) ;
    3) signal = bougie Heikin Ashi doji pendant ce repli."""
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
    return ha


def niveaux(cours, plus_bas, mm50):
    """Stop sous le plus bas du doji, objectif = retour sur la MM50, rapport gain/risque.
    Les niveaux se calculent sur la clôture du signal ; l'achat réel se fera à un prix un peu différent."""
    stop = plus_bas * (1 - STOP_MARGE)
    risque, gain = cours - stop, mm50 - cours
    ratio = gain / risque if risque > 0 else float("nan")
    verdict = ("favorable" if ratio >= 2 else "moyen" if ratio >= 1 else "défavorable") if ratio == ratio else "?"
    return {"stop": stop, "objectif": mm50, "risque_pct": risque / cours * 100,
            "gain_pct": gain / cours * 100, "ratio": ratio, "verdict": verdict}


def devise(code):
    """Devise de cotation affichée par Yahoo (et par ProRealTime) : € pour Paris, $ pour les actions américaines."""
    return "€" if code.endswith(".PA") else "$"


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
    """Ticker à coller dans la recherche de ProRealTime (le suffixe .PA de Yahoo est retiré)."""
    return code.removesuffix(".PA")


CSS = """
:root{--bg:#f3f5f8;--surface:#fff;--line:#e1e6ec;--text:#141c26;--muted:#5b6978;--accent:#1d5bd6;
--up:#0f8a5f;--down:#c8382b;--warn:#a85f00;--chip:#e9eef5;--shadow:0 1px 2px rgba(20,28,38,.06)}
@media (prefers-color-scheme:dark){:root{--bg:#0e1319;--surface:#161d26;--line:#26313d;--text:#e7ecf2;
--muted:#92a0b2;--accent:#79a8ff;--up:#35c48f;--down:#f0705f;--warn:#f0b04a;--chip:#1f2935;--shadow:none}}
*{box-sizing:border-box}html{color-scheme:light dark;scroll-behavior:smooth;scroll-padding-top:70px}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;-webkit-text-size-adjust:100%}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:1180px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left));padding-right:max(16px,env(safe-area-inset-right))}
.top{padding-top:env(safe-area-inset-top)}.top .wrap{padding-top:14px;padding-bottom:4px}
.titre{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 14px}
h1{font-size:20px;margin:0;letter-spacing:-.01em}.maj{color:var(--muted);font-size:13px}
.outils{margin-top:10px}
#q{width:100%;min-width:0;font:inherit;padding:8px 12px;border:1px solid var(--line);border-radius:10px;background:var(--surface);color:var(--text)}
#q:focus-visible,.btn:focus-visible,.nav a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.barre{position:sticky;top:0;z-index:10;background:var(--bg);border-bottom:1px solid var(--line);padding-top:max(8px,env(safe-area-inset-top));padding-bottom:8px}
.nav{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.nav a{white-space:nowrap;padding:6px 12px;border-radius:999px;background:var(--chip);color:var(--text);font-size:14px}
.nav a b{font-variant-numeric:tabular-nums}.nav a:hover{text-decoration:none;background:var(--line)}
main{padding-top:6px;padding-bottom:40px}
section{margin-top:26px}h2{font-size:17px;margin:0 0 4px;display:flex;align-items:center;gap:8px}
.cnt{font-size:12px;font-weight:600;padding:2px 8px;border-radius:999px;background:var(--chip);color:var(--muted)}
.aide{color:var(--muted);font-size:13px;margin:0 0 12px}
.grille{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:12px}
.carte{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px;box-shadow:var(--shadow);min-width:0}
.entete{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
.nom{font-weight:650;font-size:16px;color:var(--text)}.nom:hover{color:var(--accent)}
.tick{font:600 12px ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--muted);margin-left:6px}
.badge{font-size:11px;font-weight:600;padding:2px 8px;border-radius:999px;background:var(--chip);color:var(--muted);white-space:nowrap}
.badge.sig{background:color-mix(in srgb,var(--up) 16%,transparent);color:var(--up)}
.prix{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 10px;margin:8px 0 2px}
.prix b{font-size:22px;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.pill{font-size:13px;font-weight:600;font-variant-numeric:tabular-nums;color:var(--up)}.pill.neg{color:var(--down)}
.date{color:var(--muted);font-size:12px}.manque{margin:6px 0 0;font-size:13px;color:var(--warn)}
svg{display:block;margin:8px 0 10px}.up{stroke:var(--up);fill:var(--up)}.dn{stroke:var(--down);fill:var(--down)}.dj{stroke:#e8890c;fill:#e8890c}
.m50{fill:none;stroke-width:1.6;stroke:#3b82f6}
.actions{display:flex;flex-wrap:wrap;gap:6px}
.btn{font:inherit;font-size:13px;font-weight:550;padding:6px 10px;border:1px solid var(--line);border-radius:9px;background:var(--surface);color:var(--text);cursor:pointer;min-height:34px;display:inline-flex;align-items:center}
.btn:hover{background:var(--chip);text-decoration:none}.btn.prt{color:var(--accent)}
.liste{list-style:none;margin:0;padding:0;background:var(--surface);border:1px solid var(--line);border-radius:14px;overflow:hidden;box-shadow:var(--shadow)}
.ligne{display:grid;grid-template-columns:26px minmax(0,1fr) auto;gap:8px 12px;align-items:center;padding:12px 14px;border-top:1px solid var(--line)}
.ligne:first-child{border-top:0}.rang{color:var(--muted);font-variant-numeric:tabular-nums;font-weight:600}
.ligne .id{min-width:0;display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px}
h3{font-size:14px;margin:18px 0 8px;display:flex;align-items:center;gap:8px;color:var(--muted)}
[hidden]{display:none!important}
.eur{color:var(--muted)}.achat{flex-basis:100%;margin-top:6px}.achat .form{display:flex;flex-wrap:wrap;gap:8px;align-items:flex-end;margin-top:8px}
.lbl{display:flex;flex-direction:column;font-size:12px;color:var(--muted);gap:3px}.u{padding-bottom:8px;color:var(--muted)}
.achat input,.achat select{font:inherit;padding:7px 9px;border:1px solid var(--line);border-radius:10px;background:var(--surface);color:var(--text);width:104px;max-width:100%;box-sizing:border-box}.achat .taux{width:86px}
.achat select{width:auto}.res{font-size:13px;margin-top:6px}.res small{color:var(--muted)}
.niv{flex-basis:100%;font-size:13px}.rr{white-space:nowrap;font-weight:700;padding:1px 8px;border-radius:999px;background:var(--chip)}.rr.ok{color:var(--up)}.rr.ko{color:var(--down)}.rr.mid{color:var(--warn)}.rr.msg{white-space:normal;display:inline-block;border-radius:10px}
.detail{flex-basis:100%;font-size:12px;color:var(--warn)}
.nums{white-space:nowrap;text-align:right;font-variant-numeric:tabular-nums}.nums b{display:block}.ligne .actions{grid-column:1 / -1}
@media (min-width:760px){.ligne{grid-template-columns:30px minmax(0,1fr) 120px auto}.ligne .actions{grid-column:auto}}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}
.stat{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px}
.stat b{display:block;font-size:20px;font-variant-numeric:tabular-nums}.stat span{color:var(--muted);font-size:13px}
.vide{background:var(--surface);border:1px dashed var(--line);border-radius:14px;padding:18px;color:var(--muted)}
.demo{background:color-mix(in srgb,var(--warn) 22%,transparent);color:var(--text);padding:10px 14px;border-radius:10px;font-weight:600;margin:12px 0 0}
footer{color:var(--muted);font-size:12px;padding:10px 0 40px}
[hidden]{display:none!important}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""

JS = """
document.addEventListener('click',function(e){
  var b=e.target.closest('button.copier');if(!b)return;
  var t=b.dataset.ticker,txt=b.textContent;
  function ok(){b.textContent='Copié ✓';setTimeout(function(){b.textContent=txt},1500)}
  if(navigator.clipboard){navigator.clipboard.writeText(t).then(ok,function(){window.prompt('Copiez le ticker :',t)})}
  else{window.prompt('Copiez le ticker :',t)}
});
var q=document.getElementById('q');
q.addEventListener('input',function(){
  var v=q.value.trim().toLowerCase();
  document.querySelectorAll('[data-s]').forEach(function(el){el.hidden=v&&el.dataset.s.indexOf(v)<0});
});
"""


JS_ACHATS = r"""
(function(){
var CLE="achats_heikin_ashi_v1";
function lire(){try{return JSON.parse(localStorage.getItem(CLE)||"{}")}catch(e){return {}}}
function ecrire(o){try{localStorage.setItem(CLE,JSON.stringify(o));return true}catch(e){return false}}
function f2(v){return Number(v).toFixed(2)}
function esc(s){var d=document.createElement("div");d.textContent=s;return d.innerHTML}
function verdict(r){return r>=2?["favorable","ok"]:(r>=1?["moyen","mid"]:["défavorable","ko"])}
function eur(v,dev,tx){tx=tx||window.TAUX;return(dev==="$"&&tx)?" (≈ "+f2(v/tx)+" €)":""}
function jj(iso){return iso?iso.slice(8,10)+"/"+iso.slice(5,7):""}
function rr(cl,txt){return '<span class="rr '+cl+'">'+txt+'</span>'}
function texte(a){
  var t="Acheté à <b>"+f2(a.achat)+" "+a.dev+"</b>"+eur(a.achat,a.dev,a.taux)+". ";
  if(a.achat<=a.stop)return t+rr("ko msg","Ton prix est au niveau du stop ou en dessous : le stop est déjà atteint.");
  if(a.achat>=a.obj)return t+rr("mid msg","Ton prix est au niveau de l'objectif ou au-dessus : il ne reste plus de gain visé.");
  var risque=(a.achat-a.stop)/a.achat*100,gain=(a.obj-a.achat)/a.achat*100,r=gain/risque,v=verdict(r);
  return t+"Stop <b>"+f2(a.stop)+" "+a.dev+"</b> (−"+risque.toFixed(1)+" %) · Objectif <b>"+f2(a.obj)+" "+a.dev+"</b> (+"+gain.toFixed(1)+" %) · Gain/risque "+rr(v[1],r.toFixed(1)+" · "+v[0]);
}
function majBloc(bloc,s){
  var res=bloc.querySelector(".res");
  if(!s){res.innerHTML="";bloc.querySelector(".ouvrir").textContent="J'ai acheté cette action";return}
  res.innerHTML=texte(s)+"<br><small>Les niveaux du stop et de l'objectif ne changent pas : seuls les pourcentages et le rapport sont recalculés à ton prix.</small>";
  bloc.querySelector(".ouvrir").textContent="Modifier mon achat";
  var px=bloc.querySelector(".px");if(px&&s.saisi)px.value=s.saisi;
  var d=bloc.querySelector(".dev");if(d&&s.devSaisie)d.value=s.devSaisie;
}
function valider(bloc){
  var D=bloc.dataset,res=bloc.querySelector(".res"),px=parseFloat(String(bloc.querySelector(".px").value).replace(",","."));
  if(!(px>0)){res.textContent="Entre le prix payé (un nombre positif).";return}
  var sel=bloc.querySelector(".dev"),devSaisie=sel?sel.value:D.dev,taux=null,nat=px;
  if(sel&&devSaisie==="€"&&D.dev==="$"){
    taux=parseFloat(String(bloc.querySelector(".taux").value).replace(",","."));
    if(!(taux>0)){res.textContent="Entre un taux EUR/USD valide (par exemple 1.08).";return}
    nat=px*taux;
  }
  var a={code:D.code,nom:D.nom,tick:D.tick,dev:D.dev,achat:nat,saisi:px,devSaisie:devSaisie,taux:taux,stop:+D.stop,obj:+D.obj,date:(new Date()).toISOString().slice(0,10)};
  var o=lire();o[D.code]=a;var ok=ecrire(o);
  majBloc(bloc,a);
  if(!ok)res.innerHTML+="<br><b>Impossible d'enregistrer sur cet appareil</b> (navigation privée ?).";
  rendre();
}
function ligneAchat(c,a){
  var k=(window.COURS||{})[c],suite="";
  if(k){
    var cl=k[0],evo=(cl/a.achat-1)*100,st;
    if(cl<=a.stop)st=rr("ko","Stop atteint à la clôture");
    else if(cl>=a.obj)st=rr("ok","Objectif atteint à la clôture");
    else st="Stop à "+((cl-a.stop)/cl*100).toFixed(1)+" % sous le cours · objectif à +"+((a.obj-cl)/cl*100).toFixed(1)+" %";
    suite='<span class="niv">Dernier cours <b>'+f2(cl)+" "+a.dev+"</b>"+eur(cl,a.dev)+" (clôture du "+k[1]+") : <b>"+(evo>=0?"+":"−")+Math.abs(evo).toFixed(1)+' %</b> depuis ton achat</span><span class="niv">'+st+"</span>";
  }
  return '<li class="ligne"><span class="rang">•</span><div class="id"><a class="nom" href="https://fr.finance.yahoo.com/quote/'+encodeURIComponent(c)+'" target="_blank" rel="noopener">'+esc(a.nom)+'</a><span class="tick">'+esc(a.tick)+"</span>"
    +'<span class="detail">Acheté à '+f2(a.achat)+" "+a.dev+eur(a.achat,a.dev,a.taux)+" le "+jj(a.date)+" · stop "+f2(a.stop)+" "+a.dev+" · objectif "+f2(a.obj)+" "+a.dev+"</span>"+suite+"</div>"
    +'<div class="nums"></div><div class="actions"><button type="button" class="btn copier" data-ticker="'+esc(a.tick)+'">Copier le ticker</button> <button type="button" class="btn retirer" data-code="'+esc(c)+'">Retirer</button></div></li>';
}
function rendre(){
  var o=lire(),codes=Object.keys(o),sec=document.getElementById("achats"),nav=document.getElementById("nav-achats");
  sec.hidden=!codes.length;nav.hidden=!codes.length;
  document.getElementById("nb-achats").textContent=codes.length;document.getElementById("nb-nav").textContent=codes.length;
  document.getElementById("liste-achats").innerHTML=codes.map(function(c){return ligneAchat(c,o[c])}).join("");
}
document.addEventListener("click",function(e){
  var b=e.target.closest("button");if(!b)return;
  var bloc=b.closest(".achat");
  if(bloc&&b.classList.contains("ouvrir")){var f=bloc.querySelector(".form");f.hidden=!f.hidden;return}
  if(bloc&&b.classList.contains("valider")){valider(bloc);return}
  if(b.classList.contains("retirer")){
    var o=lire();delete o[b.dataset.code];ecrire(o);
    var x=document.querySelector('.achat[data-code="'+b.dataset.code+'"]');if(x)majBloc(x,null);
    rendre();
  }
});
document.querySelectorAll(".achat").forEach(function(b){var s=lire()[b.dataset.code];if(s)majBloc(b,s)});
rendre();
})();
"""


def construire_rapport(donnees, zones, demo, taux=None):
    signaux, surveiller, passes = [], [], []
    for code, df in donnees.items():
        a = analyser(df)
        dernier = a.iloc[-1]
        perf20 = (df.Close.iloc[-1] / df.Close.iloc[-21] - 1) * 100
        ligne = (code, zones[code], df.Close.iloc[-1], perf20, df.index[-1].date(), a)
        if dernier.signal:
            signaux.append(ligne)
        elif dernier.repli:
            surveiller.append(ligne)
        # test historique : achat à la clôture du lendemain, revente HORIZON_TEST séances après
        for i in np.flatnonzero(a.signal.values):
            if i + 1 + HORIZON_TEST < len(df):
                passes.append(df.Close.iloc[i + 1 + HORIZON_TEST] / df.Close.iloc[i + 1] - 1)

    nb_surveiller = len(surveiller)
    top = classement_hausses(donnees, zones)
    codes_signal = {x[0] for x in signaux}

    def recherche(code):
        return html.escape(f"{NOMS.get(code, code)} {code} {ticker_prt(code)}".lower(), quote=True)

    def actions(code):
        nom = html.escape(NOMS.get(code, code))
        yahoo = "https://fr.finance.yahoo.com/quote/" + quote(code)
        prt = (f'<a class="btn prt" href="{html.escape(URL_PRT, quote=True)}" target="_blank" '
               f'rel="noopener">ProRealTime ↗</a>' if URL_PRT else "")
        return (f'<div class="actions"><a class="btn" href="{yahoo}" target="_blank" rel="noopener" '
                f'aria-label="Cours détaillé de {nom}">Cours ↗</a>{prt}'
                f'<button type="button" class="btn copier" data-ticker="{html.escape(ticker_prt(code), quote=True)}" '
                f'title="Copie {html.escape(ticker_prt(code))} à coller dans la recherche ProRealTime">'
                f'Copier le ticker</button></div>')

    def pill(perf, suffixe=""):
        return f'<span class="pill{" neg" if perf < 0 else ""}">{perf:+.1f} %{suffixe}</span>'

    def ligne_top(rang, l):
        code, zone, cours, perf, date = l
        nom = html.escape(NOMS.get(code, code))
        signal = '<span class="badge sig">Doji en repli</span>' if code in codes_signal else ""
        return (f'<li class="ligne" data-s="{recherche(code)}"><span class="rang">{rang}</span>'
                f'<div class="id"><a class="nom" href="https://fr.finance.yahoo.com/quote/{quote(code)}" target="_blank" '
                f'rel="noopener">{nom}</a><span class="tick">{html.escape(ticker_prt(code))}</span>'
                f'<span class="badge">{zone}</span>{signal}</div>'
                f'<div class="nums"><b>{cours:.2f} {devise(code)}</b>{pill(perf)}</div>{actions(code)}</li>')

    def indice(zone):
        return "Euronext Paris" if "Euronext" in zone else ("S&P 500" if "S&P" in zone else "Nasdaq")

    def achat_html(code, n, dv):
        """Petit formulaire : prix réellement payé (en € ou en $) -> stop/objectif/gain-risque recalculés."""
        choix = ""
        if dv == "$" and taux:
            choix = ('<select class="dev" aria-label="Devise du prix payé"><option value="€">€</option>'
                     '<option value="$">$</option></select>'
                     f'<label class="lbl">Taux (1 € = … $)<input class="taux" type="number" step="any" '
                     f'inputmode="decimal" value="{taux:.4f}"></label>')
        else:
            choix = f'<span class="u">{dv}</span>'
        return (f'<div class="achat" data-code="{html.escape(code, quote=True)}" '
                f'data-nom="{html.escape(NOMS.get(code, code), quote=True)}" '
                f'data-tick="{html.escape(ticker_prt(code), quote=True)}" data-dev="{dv}" '
                f'data-stop="{n["stop"]:.4f}" data-obj="{n["objectif"]:.4f}">'
                f'<button type="button" class="btn ouvrir">J\'ai acheté cette action</button>'
                f'<div class="form" hidden><label class="lbl">Prix payé par action'
                f'<input class="px" type="number" step="any" inputmode="decimal" placeholder="ex. 120.50"></label>{choix}'
                f'<button type="button" class="btn valider">Calculer et enregistrer</button></div>'
                f'<div class="res" aria-live="polite"></div></div>')

    def ligne_action(rang, x, avec_niveaux=False):
        code, zone, cours, perf, date, a = x
        d = a.iloc[-1]
        nom = html.escape(NOMS.get(code, code))
        niv = ""
        if avec_niveaux:
            n = niveaux(cours, donnees[code].Low.iloc[-1], d.mm50)
            cl = {"favorable": "ok", "moyen": "mid", "défavorable": "ko"}.get(n["verdict"], "mid")
            dv = devise(code)
            niv = (f'<span class="niv">Stop <b>{n["stop"]:.2f} {dv}</b> (−{n["risque_pct"]:.1f} %) · '
                   f'Objectif <b>{n["objectif"]:.2f} {dv}</b> (+{n["gain_pct"]:.1f} %) · '
                   f'Gain/risque <span class="rr {cl}">{n["ratio"]:.1f} · {n["verdict"]}</span></span>')
            if taux and dv == "$":
                niv += (f'<span class="niv eur">En euros (1 € = {taux:.4f} $) : cours ≈ {cours/taux:.2f} € · '
                        f'stop ≈ {n["stop"]/taux:.2f} € · objectif ≈ {n["objectif"]/taux:.2f} €</span>')
            niv += achat_html(code, n, dv)
        return (f'<li class="ligne" data-s="{recherche(code)}"><span class="rang">{rang}</span>'
                f'<div class="id"><a class="nom" href="https://fr.finance.yahoo.com/quote/{quote(code)}" target="_blank" '
                f'rel="noopener">{nom}</a><span class="tick">{html.escape(ticker_prt(code))}</span>'
                f'{"<span class=badge>" + zone + "</span>" if "+" in zone else ""}'
                f'<span class="detail">Sous la MM50 depuis {int(d.jours_sous)} séance(s) ({d.ecart:+.1f} %)</span>{niv}</div>'
                f'<div class="nums"><b>{cours:.2f} {devise(code)}</b>{pill(perf)}</div>{actions(code)}</li>')

    def bloc_liste(liste, vide, avec_niveaux=False):
        """Liste par indice boursier ; dans chaque indice, les plus fortes baisses sur 20 séances d'abord."""
        if not liste:
            return f'<div class="vide">{vide}</div>'
        morceaux = []
        for nom_indice in ("Euronext Paris", "S&P 500", "Nasdaq"):
            groupe = sorted((x for x in liste if indice(x[1]) == nom_indice), key=lambda x: x[3])
            if groupe:
                lignes = "".join(ligne_action(i, x, avec_niveaux) for i, x in enumerate(groupe, 1))
                morceaux.append(f'<h3>{nom_indice} <span class="cnt">{len(groupe)}</span></h3>'
                                f'<ol class="liste">{lignes}</ol>')
        return "".join(morceaux)

    if passes:
        p = np.array(passes)
        stats = "".join(f'<div class="stat"><b>{v}</b><span>{l}</span></div>' for v, l in (
            (len(p), "signaux passés"), (f"{np.mean(p > 0):.0%}", f"en hausse après {HORIZON_TEST} séances"),
            (f"{p.mean():+.2%}", "performance moyenne"), (f"{np.median(p):+.2%}", "médiane"),
            (f"{p.min():+.1%}", "pire cas")))
        test = f'<div class="stats">{stats}</div><p class="aide" style="margin-top:10px">Achat à la clôture suivant le signal, revente {HORIZON_TEST} séances plus tard, hors frais.</p>'
    else:
        test = '<div class="vide">Aucun signal passé exploitable.</div>'

    cours_json = json.dumps({c: [round(float(df.Close.iloc[-1]), 4), f"{df.index[-1]:%d/%m}"]
                             for c, df in donnees.items()}).replace("<", "\\u003c")
    taux_json = json.dumps(taux)
    alerte = '<div class="demo">MODE DÉMO : cours FICTIFS, ne pas utiliser pour investir.</div>' if demo else ""
    maj = dt.datetime.now(ZoneInfo("Europe/Paris"))
    bloc_top = (f'<ol class="liste" style="margin:0;padding:0">' + "".join(ligne_top(i, l) for i, l in enumerate(top, 1)) + '</ol>') \
        if top else '<div class="vide">Classement indisponible.</div>'
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark"><title>Scanner Heikin Ashi</title><style>{CSS}</style></head><body>
<header class="top"><div class="wrap">
<div class="titre"><h1>Scanner Heikin Ashi</h1>
<span class="maj">{len(donnees)} actions analysées · mis à jour le {maj:%d/%m/%Y à %H:%M} (Paris)</span></div>
<div class="outils"><input id="q" type="search" placeholder="Filtrer les actions affichées (nom ou ticker)" aria-label="Filtrer les actions affichées"></div></div></header>
<div class="barre"><div class="wrap"><nav class="nav" aria-label="Sections"><a href="#achats" id="nav-achats" hidden>Mes achats <b id="nb-nav">0</b></a><a href="#signaux">Signaux <b>{len(signaux)}</b></a>
<a href="#surveiller">En repli <b>{nb_surveiller}</b></a><a href="#hausses">Hausses de la veille</a>
<a href="#test">Test passé</a></nav></div></div>
<main class="wrap">{alerte}
<section id="achats" hidden><h2>Mes achats <span class="cnt" id="nb-achats">0</span></h2>
<p class="aide">Enregistrés sur cet appareil uniquement (dans le navigateur de ce téléphone ou de cet ordinateur).
Le dernier cours est la clôture de la dernière séance, pas un cours en direct. Les cours sont en devise de cotation
(les mêmes qu'affiche ProRealTime) : $ pour les actions américaines, € pour Paris.</p><ol class="liste" id="liste-achats"></ol></section>
<section id="signaux"><h2>Signaux : doji pendant le repli <span class="cnt">{len(signaux)}</span></h2>
<p class="aide">Action en tendance haussière depuis plusieurs semaines, repassée sous la MM50, avec une bougie Heikin Ashi doji à la dernière séance.
Classées par indice, puis par baisse sur 20 séances (la plus forte en premier) ; le pourcentage affiché est la variation sur ces 20 séances.<br>Stop = 0,5 % sous le plus bas du doji · objectif = retour sur la MM50 · gain/risque = gain visé ÷ perte maximale (favorable à partir de 2, défavorable sous 1). Repère de calcul, pas une prévision.</p>
{bloc_liste(signaux, "Aucun doji pendant un repli à la dernière séance.", True)}</section>
<section id="surveiller"><h2>En repli sous la MM50 <span class="cnt">{nb_surveiller}</span></h2>
<p class="aide">Même situation, mais sans doji pour l'instant : un doji peut apparaître les prochains jours.
Classées par indice, puis par baisse sur 20 séances.</p>
{bloc_liste(surveiller, "Aucune action en repli sous la MM50 aujourd'hui.")}</section>
<section id="hausses"><h2>Plus fortes hausses de la veille <span class="cnt">top {NB_TOP}</span></h2>
<p class="aide">Dernière séance terminée de chacune des {len(donnees)} actions analysées.</p>{bloc_top}</section>
<section id="test"><h2>Test sur le passé</h2>{test}</section>
</main><footer class="wrap">Outil d'aide à l'analyse, pas un conseil en investissement. Le passé ne préjuge pas de l'avenir.
L'éligibilité au PEA est à vérifier auprès de votre courtier.</footer>
<script>window.COURS={cours_json};window.TAUX={taux_json};</script>
<script>{JS}{JS_ACHATS}</script></body></html>"""


def main():
    demo = "--demo" in sys.argv
    zones = ZONES
    donnees = (donnees_demo if demo else telecharger)(list(zones))
    if not donnees:
        sys.exit("Aucune donnée reçue : vérifiez la connexion ou mettez yfinance à jour.")
    sortie = Path("tableau_de_bord.html").resolve()
    taux = taux_eurusd(demo)
    sortie.write_text(construire_rapport(donnees, zones, demo, taux), encoding="utf-8")
    print(f"Tableau de bord créé : {sortie}")
    if "--sans-ouvrir" not in sys.argv:
        webbrowser.open(sortie.as_uri())


if __name__ == "__main__":
    main()
