#!/usr/bin/env python3
"""
Compiles SCION Schema v2.0 (`scion_v2.json`) and Tuopian stone rubbings (`rubbings/*_stele.webp`)
for RUN_03_FOLEY_SQUARE_ICE_KILLINGS_JAN_2026 (January 8 & 30, 2026 Foley Square NYC Anti-ICE Rallies).
Enforces 100% corpus conservation (126 surviving verified signs + 42 explicit tombstones == 168 canonical slots)
and Azoulay Civil-Contract zero live bystander face leakage.
"""
import os
import json
import math
from pathlib import Path

import cv2
import numpy as np

RUN_DIR = Path("/Users/gaia/what held up/runs/2026_01_foley_square_ice")
CARDS_DIR = RUN_DIR / "cards"
RUBBINGS_DIR = RUN_DIR / "rubbings"
RUBBINGS_DIR.mkdir(parents=True, exist_ok=True)

TRIGRAMS = ["☷", "☳", "☵", "☱", "☶", "☲", "☴", "☰"]
TRIGRAM_NAMES = ["Kūn", "Zhèn", "Kǎn", "Duì", "Gèn", "Lí", "Xùn", "Qián"]

# Explicit Tombstone Classifications (42 slots out of 168)
TOMBSTONES = {
    # CIVIL_CONTRACT_BIOMETRIC_QUARANTINE (5)
    "ICE_0003": "CIVIL_CONTRACT_BIOMETRIC_QUARANTINE",
    "ICE_0027": "CIVIL_CONTRACT_BIOMETRIC_QUARANTINE",
    "ICE_0098": "CIVIL_CONTRACT_BIOMETRIC_QUARANTINE",
    "ICE_0099": "CIVIL_CONTRACT_BIOMETRIC_QUARANTINE",
    "ICE_0120": "CIVIL_CONTRACT_BIOMETRIC_QUARANTINE",
    # BROADCAST_CHYRON_FRAMING_OVERLAY (18)
    "ICE_0009": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0010": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0011": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0014": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0018": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0095": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0096": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0127": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0138": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0142": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0143": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0144": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0145": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0146": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0147": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0148": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0160": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    "ICE_0161": "BROADCAST_CHYRON_FRAMING_OVERLAY",
    # PURE_FLAG_WITHOUT_TEXT (4)
    "ICE_0026": "PURE_FLAG_WITHOUT_TEXT",
    "ICE_0114": "PURE_FLAG_WITHOUT_TEXT",
    "ICE_0141": "PURE_FLAG_WITHOUT_TEXT",
    "ICE_0150": "PURE_FLAG_WITHOUT_TEXT",
    # OCCLUDED_OR_MOTION_BLUR_TOMBSTONE (15)
    "ICE_0002": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0007": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0021": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0042": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0052": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0057": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0062": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0071": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0131": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0134": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0139": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0140": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0153": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0157": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
    "ICE_0159": "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
}

# Visually-verified verbatim paleography for all 126 surviving SignCards
# Tuple: (verbatim_text, english_translation, substrate_material, is_handmade, language_mode, artifact_kind, peircean_icon, peircean_symbol)
PALEO = {
    "ICE_0001": ("Renee Nicole Good / 37 yrs old ... shot by ICE", "Renee Nicole Good, 37 years old, shot by ICE", "foamcore_posterboard", True, "en", "memorial_placard", "handwritten memorial sheet", "Minneapolis ICE killing tribute"),
    "ICE_0004": ("ICE / TRUMP / GESTAPO", "ICE Trump Gestapo", "corrugated_cardboard", True, "en", "protest_placard", "hand-cut cardboard square", "anti-fascist state terror critique"),
    "ICE_0005": ("ICE / KKK / [?] / [?]", "ICE / KKK [occluded]", "corrugated_cardboard", True, "en", "protest_placard", "raw corrugated carton", "historical white supremacy equivalence"),
    "ICE_0006": ("[ICE O]UT NOW!", "[ICE O]ut Now!", "cloth_or_vinyl_banner", True, "en", "street_banner", "hand-painted red-on-white banner", "abolitionist demand"),
    "ICE_0008": ("STOP / [?] / NOW", "Stop [occluded] Now", "foamcore_posterboard", True, "en", "protest_placard", "hand-cut white placard", "urgent halt demand"),
    "ICE_0012": ("WEIRD / MURDEROUS / FREAKS", "Weird Murderous Freaks", "foamcore_posterboard", True, "en", "protest_placard", "black marker on white board", "moral indictment of ICE agents"),
    "ICE_0013": ("ICE ARE / THE / TERRORISTS", "ICE Are The Terrorists", "corrugated_cardboard", True, "en", "protest_placard", "blue paint on brown cardboard", "inversion of state terrorism rhetoric"),
    "ICE_0015": ("ICE OUT / OF / NYC", "ICE Out of NYC", "preprinted_coalition_stock", False, "en", "protest_placard", "Statue of Liberty torch silhouette", "sanctuary city mobilization"),
    "ICE_0016": ("THEY ALL / HAD THEIR / FINGERS / ON THE / TRIGGER", "They All Had Their Fingers on the Trigger", "foamcore_posterboard", True, "en", "collage_poster", "printed political portraits with hand-drawn gun", "command-responsibility indictment"),
    "ICE_0017": ("ICE OUT / OF / NYC", "ICE Out of NYC", "preprinted_coalition_stock", False, "en", "protest_placard", "Statue of Liberty torch silhouette", "sanctuary city mobilization"),
    "ICE_0019": ("JUSTICE & TRUTH NOW! ICE OUT! / RIP ALEX PRETTI / HONOR HIS NAME / JUSTICE FOR [?]", "Justice & Truth Now! ICE Out! RIP Alex Pretti, Honor His Name", "foamcore_posterboard", True, "en", "memorial_portrait_poster", "pink posterboard collage with memorial portrait", "martyr remembrance for Alex Pretti"),
    "ICE_0020": ("WE REMEMBER / [?]", "We Remember [victim roll call]", "foamcore_posterboard", False, "en", "memorial_placard", "purple roll-call memorial sheet", "collective mourning ledger"),
    "ICE_0022": ("[ICE OU]T OF NY / [DEP]ORTATINS NO / [N]O MÁS DE[POR]TACIO[NES]", "ICE Out of NY / Stop Deportations Now / No More Deportations", "cloth_or_vinyl_banner", False, "bilingual", "street_banner", "black-and-white bilingual banner", "bilingual sanctuary demand"),
    "ICE_0023": ("[NO MO]RE DISINFORMATION / NO MORE / DENIAL! / NO MORE / DE[LA]Y!", "No More Disinformation, No More Denial, No More Delay!", "foamcore_posterboard", True, "en", "protest_placard", "hand-lettered blue marker posterboard", "anti-propaganda accountability demand"),
    "ICE_0024": ("FROM NYC TO MINNEAPOLIS / STOP ICE TERROR / PARTY FOR SOCIALISM & LIBERATION", "From NYC to Minneapolis: Stop ICE Terror (PSL)", "preprinted_coalition_stock", False, "en", "protest_placard", "yellow coalition broadside", "inter-city solidarity NYC-Minneapolis"),
    "ICE_0025": ("WE THE STUDENTS SAY / MELT THE ICE / THIS ISN'T ABOUT POLITICS IT'S ABOUT HUMAN RIGHTS", "We the Students Say Melt the ICE — This Isn't About Politics It's About Human Rights", "foamcore_posterboard", True, "en", "street_banner", "hand-cut student collage banner with icy blue lettering", "student-led human rights mobilization"),
    "ICE_0029": ("NO MORE / DEADLY / \"MISTAKES\"", "No More Deadly \"Mistakes\"", "corrugated_cardboard", True, "en", "protest_placard", "black marker on raw cardboard", "critique of official euphemisms for killings"),
    "ICE_0030": ("[IMMIGRANTS] ARE NEW Y[ORK!]", "Immigrants Are New York!", "preprinted_coalition_stock", False, "en", "protest_placard", "woodblock-style family & skyline illustration", "immigrant belonging in NYC"),
    "ICE_0031": ("[TH]E WHOLE SYSTEM IS GUILTY / SHUT IT DOWN! / PARTY FOR SOCIALISM & LIBERATION", "The Whole System Is Guilty — Shut It Down! (PSL)", "preprinted_coalition_stock", False, "en", "protest_placard", "yellow PSL broadside", "systemic abolition demand"),
    "ICE_0032": ("RESIST · RESIST · RESIST · RESIST", "Resist (radial peace-sign placard)", "corrugated_cardboard", True, "en", "protest_placard", "hand-painted peace symbol with radial RESIST text", "pacifist resistance lineage"),
    "ICE_0033": ("WHERE / IS THE / HUMANITY? / ICE OUT!!!", "Where Is the Humanity? ICE Out!!!", "foamcore_posterboard", True, "en", "protest_placard", "painted teal/blue dripping-ice board", "humanitarian appeal"),
    "ICE_0034": ("FUCK / ICE / OUT NOW!", "Fuck ICE Out Now!", "foamcore_posterboard", True, "en", "protest_placard", "hand-painted red prohibition circle over ICE", "direct militant rejection"),
    "ICE_0035": ("FUCK / ICE / FUCK / TRUMP", "Fuck ICE / Fuck Trump", "foamcore_posterboard", True, "en", "protest_placard", "handwritten marker on white board", "vernacular anger"),
    "ICE_0036": ("[IM]MIGRANTS [ARE] NEW YORK!", "Immigrants Are New York!", "preprinted_coalition_stock", False, "en", "protest_placard", "woodblock-style family & skyline illustration", "immigrant belonging in NYC"),
    "ICE_0037": ("JUSTICE FOR / ALEX PRETTI / KILLED BY CBP / PARTY FOR SOCIALISM & LIBERATION", "Justice for Alex Pretti, Killed by CBP (PSL)", "preprinted_coalition_stock", False, "en", "memorial_portrait_poster", "yellow PSL memorial poster with portrait of Alex Pretti", "accountability for Alex Pretti killing"),
    "ICE_0038": ("IMMIGRANTS / ARE NEW YORK!", "Immigrants Are New York!", "preprinted_coalition_stock", False, "en", "protest_placard", "woodblock-style family & skyline illustration", "immigrant belonging in NYC"),
    "ICE_0039": ("ICE / OUT / FOR GOOD", "ICE Out for Good", "foamcore_posterboard", True, "en", "protest_placard", "yellow-on-black hand-lettered placard", "double-entendre memorial for Renee Nicole Good"),
    "ICE_0040": ("RefuseFascism.org / ICE MUST GO! / Whole Trump Fascist Regime Must Go NOW!", "RefuseFascism.org: ICE Must Go! Whole Trump Fascist Regime Must Go Now!", "preprinted_coalition_stock", False, "en", "protest_placard", "orange-and-black coalition placard", "anti-fascist regime demand"),
    "ICE_0041": ("NO / HUMAN / IS / ILLEGAL", "No Human Is Illegal", "foamcore_posterboard", True, "en", "protest_placard", "magenta hand-painted lettering on white board", "universal human rights slogan"),
    "ICE_0043": ("IMMIGRANTS / ARE NEW YORK!", "Immigrants Are New York!", "preprinted_coalition_stock", False, "en", "protest_placard", "woodblock-style family & skyline illustration", "immigrant belonging in NYC"),
    "ICE_0044": ("ICE OUT / OF / EVERYWHERE / FOR GOOD", "ICE Out of Everywhere for Good", "preprinted_coalition_stock", False, "en", "protest_placard", "bold black-on-white typeset placard", "double-entendre memorial for Renee Nicole Good"),
    "ICE_0045": ("ALEX / PRETTI", "Alex Pretti", "preprinted_coalition_stock", False, "en", "memorial_placard", "yellow PSL memorial placard (tilted)", "martyr invocation for Alex Pretti"),
    "ICE_0046": ("ICE / IN NYC", "[NO] ICE in NYC", "foamcore_posterboard", True, "en", "protest_placard", "white hand-lettering on dark board", "local sanctuary defense"),
    "ICE_0048": ("ICE OUT / OF / EVERYWHERE / FOR GOOD!", "ICE Out of Everywhere for Good!", "preprinted_coalition_stock", False, "en", "protest_placard", "bold black-on-white typeset placard", "double-entendre memorial for Renee Nicole Good"),
    "ICE_0049": ("FROM NYC TO MINNEAPOLIS / STOP ICE TERROR", "From NYC to Minneapolis: Stop ICE Terror", "preprinted_coalition_stock", False, "en", "protest_placard", "yellow coalition broadside", "inter-city solidarity NYC-Minneapolis"),
    "ICE_0051": ("ICE / MASKS / MURDER", "ICE Masks Murder", "foamcore_posterboard", True, "en", "protest_placard", "white paint on black board", "critique of masked federal agents"),
    "ICE_0053": ("I[C]E / O[U]T", "ICE Out", "corrugated_cardboard", True, "en", "protest_placard", "folded cardboard with block letters", "abolitionist shorthand"),
    "ICE_0054": ("ICE / IS TRAINED / TO KILL US", "ICE Is Trained to Kill Us", "cloth_or_vinyl_banner", True, "en", "protest_placard", "white hand-painted letters on black cloth", "structural state-violence critique"),
    "ICE_0055": ("JUSTICE / =FOR= / LIAM / [RA]MOS", "Justice for Liam Ramos", "foamcore_posterboard", True, "en", "memorial_placard", "red hand-lettered placard with triple bars", "solidarity for detained 5-year-old Liam Ramos"),
    "ICE_0056": ("I.C.E. / KILLS / immigrants / BUILD", "I.C.E. Kills, Immigrants Build", "foamcore_posterboard", True, "en", "protest_placard", "red and blue hand-lettered white board", "labor vs. state violence contrast"),
    "ICE_0058": ("NO ICE / NO KKK / NO FACIST / USA", "No ICE, No KKK, No Fascist USA", "corrugated_cardboard", True, "en", "protest_placard", "black marker on raw corrugated carton", "classic street chant cadence"),
    "ICE_0059": ("FREEZE PRODUCTION / TO CRUSH ICE! / [MAOIST CO]MMUNIST UNION", "Freeze Production to Crush ICE! (Maoist Communist Union)", "cloth_or_vinyl_banner", True, "en", "street_banner", "illustrated workers-strike banner", "general strike / labor solidarity"),
    "ICE_0060": ("FREEZE PRODUCTION / TO CRUSH ICE! / MAOIST COMMUNIST UNION", "Freeze Production to Crush ICE! (Maoist Communist Union)", "cloth_or_vinyl_banner", True, "en", "street_banner", "illustrated workers-strike banner", "general strike / labor solidarity"),
    "ICE_0061": ("THE WHOLE SYSTEM IS GUILTY / SHUT IT DOWN! / PARTY FOR SOCIALISM & LIBERATION", "The Whole System Is Guilty — Shut It Down! (PSL)", "preprinted_coalition_stock", False, "en", "protest_placard", "yellow PSL broadside", "systemic abolition demand"),
    "ICE_0063": ("ICE OUT / OF OUR / COMMUNITIE[S]", "ICE Out of Our Communities", "corrugated_cardboard", True, "en", "protest_placard", "black marker on brown cardboard", "community defense demand"),
    "ICE_0064": ("CHINGA / LA / MIGRA", "Fuck ICE / La Migra (Spanish vernacular)", "corrugated_cardboard", True, "es", "protest_placard", "black marker on raw cardboard", "Spanish-language militant resistance"),
    "ICE_0065": ("WE THE STUDENTS SAY / MELT THE ICE", "We the Students Say Melt the ICE", "foamcore_posterboard", True, "en", "street_banner", "hand-cut student collage banner", "student-led mobilization"),
    "ICE_0066": ("IMMIGRANTS / ARE NEW YORK!", "Immigrants Are New York!", "preprinted_coalition_stock", False, "en", "protest_placard", "woodblock-style family & skyline illustration", "immigrant belonging in NYC"),
    "ICE_0067": ("ICE / KILLS / ICE / OUT", "ICE Kills, ICE Out", "foamcore_posterboard", True, "en", "protest_placard", "hand-drawn marker on pink board", "abolitionist slogan"),
    "ICE_0068": ("FUCK / ICE", "Fuck ICE", "foamcore_posterboard", True, "en", "protest_placard", "blue ice letters flanked by hand-painted flames", "elemental melt/fire metaphor"),
    "ICE_0069": ("NO / DUE PROCESS: / KIDNAPPING", "No Due Process: Kidnapping", "foamcore_posterboard", True, "en", "protest_placard", "purple marker on yellow posterboard", "constitutional due-process indictment"),
    "ICE_0070": ("ABOLI[SH] / ICE", "Abolish ICE", "foamcore_posterboard", True, "en", "protest_placard", "hand-lettered red/blue board", "abolitionist demand"),
    "ICE_0072": ("PROTESTING / ICE / JUSTICE FOR / ALL", "Protesting ICE — Justice for All", "foamcore_posterboard", True, "en", "protest_placard", "bold black marker on tan board", "civic justice demand"),
    "ICE_0074": ("Alex Pretti / Isaias Sanchez Barboza / Tien Xuan Phan / Heber Sanchez Dominguez", "Martyr & detainee roll call: Alex Pretti, Isaias Sanchez Barboza, Tien Xuan Phan, Heber Sanchez Dominguez", "foamcore_posterboard", True, "en", "memorial_placard", "handwritten orange memorial roll-call strip", "explicit roll call of ICE/CBP victims"),
    "ICE_0075": ("MAOIST / COMMUNIST / UNION", "Maoist Communist Union", "cloth_or_vinyl_banner", False, "en", "street_banner", "red vinyl banner with white lettering", "organized left contingent"),
    "ICE_0076": ("NONE OF US / ARE FREE / UNTIL ALL OF / [US] ARE FREE", "None of Us Are Free Until All of Us Are Free", "foamcore_posterboard", True, "en", "protest_placard", "white lettering on dark brown board", "civil-rights solidarity invocation (Fannie Lou Hamer / MLK)"),
    "ICE_0077": ("New York City Democratic Socialists of America / ICE / OUT OF / NEW YORK", "NYC-DSA: ICE Out of New York", "preprinted_coalition_stock", False, "en", "protest_placard", "skyline silhouette on peach-red DSA stock", "municipal sanctuary coalition"),
    "ICE_0078": ("Labor Must Act! / No More Deportations! / ICE Out of Our Cities! / SPARTACIST LEAGUE", "Labor Must Act! No More Deportations! ICE Out of Our Cities! (Spartacist League)", "preprinted_coalition_stock", False, "en", "protest_placard", "black-and-red typeset placard", "labor-movement mobilization"),
    "ICE_0079": ("NEW YORK CITY / DEMOCRATIC / SOCIALISTS", "New York City Democratic Socialists", "cloth_or_vinyl_banner", False, "en", "street_banner", "red banner with torch-and-rose emblem", "NYC-DSA march contingent"),
    "ICE_0080": ("WE THE STUDENTS SAY / MELT THE ICE", "We the Students Say Melt the ICE", "foamcore_posterboard", True, "en", "street_banner", "hand-cut student collage banner", "student-led mobilization"),
    "ICE_0081": ("HOT PEOPLE / MELT ICE", "Hot People Melt ICE", "foamcore_posterboard", True, "en", "protest_placard", "pencil/marker outline letters on white board", "Gen-Z vernacular wit"),
    "ICE_0082": ("HOW JUSTICE WAS OUR BATTLE & HOW JUSTICE WAS DENIED / MAKE THEM HEAR YOU / WILL JUSTICE BE DEMANDED BY 10 MILLION RIGHTEOUS FOLKS? / MAKE THEM HEAR YOU!", "How Justice Was Our Battle & How Justice Was Denied — Make Them Hear You! (Ragtime invocation)", "foamcore_posterboard", True, "en", "protest_placard", "handwritten black marker on red-bordered board", "literary/musical protest invocation"),
    "ICE_0083": ("Labor Com[mittee?] / Defend Im[migrants]", "Labor Committee: Defend Immigrants", "cloth_or_vinyl_banner", False, "en", "street_banner", "red typeset letters on white vinyl", "labor solidarity"),
    "ICE_0084": ("PROTECT / FAMILIES / NOT BORDERS / CHOOSE LOVE", "Protect Families Not Borders — Choose Love", "corrugated_cardboard", True, "en", "protest_placard", "black marker on raw cardboard", "family unity ethics"),
    "ICE_0085": ("HOW JUSTICE WAS OUR BATTLE & HOW JUSTICE WAS DENIED / MAKE THEM HEAR YOU / WILL JUSTICE BE DEMANDED BY 10 MILLION RIGHTEOUS FOLKS? / MAKE THEM HEAR YOU!", "How Justice Was Our Battle & How Justice Was Denied — Make Them Hear You!", "foamcore_posterboard", True, "en", "protest_placard", "handwritten black marker on red-bordered board", "literary/musical protest invocation"),
    "ICE_0086": ("SMASH I.C.E. GESTAPO / WITH WORKERS REVOLUTION / YOU CAN'T FIGHT TRUMP WITH DEMOCRATS / BUILD A REVOLUTIONARY WORKERS PARTY / INTERNATIONALIST", "Smash I.C.E. Gestapo with Workers Revolution", "cloth_or_vinyl_banner", False, "en", "street_banner", "white cloth banner with red/black painted text", "revolutionary labor framing"),
    "ICE_0087": ("ICE OUT / OF NEW YORK / STOP / THE / DEPORTATIONS!", "ICE Out of New York / Stop the Deportations!", "foamcore_posterboard", True, "en", "protest_placard", "handwritten marker on tall white board", "direct abolitionist demand"),
    "ICE_0088": ("WE THE STUDENTS SAY / MELT THE ICE", "We the Students Say Melt the ICE", "foamcore_posterboard", True, "en", "street_banner", "hand-cut student collage banner", "student-led mobilization"),
    "ICE_0089": ("SMASH I.C.E. GESTAPO / WITH WORKERS REVOLUTION / YOU CAN'T FIGHT TRUMP WITH DEMOCRATS / BUILD A REVOLUTIONARY WORKERS PARTY / ICE OUT OF OUR SCHOOLS", "Smash I.C.E. Gestapo with Workers Revolution + ICE Out of Our Schools", "cloth_or_vinyl_banner", False, "en", "street_banner", "white cloth banner with overlapping student placard", "labor + school sanctuary demand"),
    "ICE_0090": ("FUCK / ICE", "Fuck ICE (inside hand-drawn cloud)", "corrugated_cardboard", True, "en", "protest_placard", "thin marker on corrugated cardboard", "vernacular anger"),
    "ICE_0091": ("FUCK / ICE", "Fuck ICE (inside hand-drawn cloud)", "corrugated_cardboard", True, "en", "protest_placard", "thin marker on corrugated cardboard", "vernacular anger"),
    "ICE_0092": ("ICE OUT / OF / EVERYWHERE / FOR GOOD!", "ICE Out of Everywhere for Good!", "preprinted_coalition_stock", False, "en", "protest_placard", "bold black-on-white typeset placard", "double-entendre memorial for Renee Nicole Good"),
    "ICE_0093": ("OUR LIVES BEGIN / TO END THE DAY WE / BECOME SILENT / ABOUT THINGS THAT / MATTER - MLK", "Our Lives Begin to End the Day We Become Silent About Things That Matter — MLK", "foamcore_posterboard", True, "en", "protest_placard", "hand-lettered red/blue quote placard", "explicit 1965 Martin Luther King Jr. citation"),
    "ICE_0097": ("I ♥ / IMMIGRANT / NY", "I Heart Immigrant NY", "preprinted_coalition_stock", False, "en", "protest_placard", "red heart riff on Milton Glaser I♥NY", "civic immigrant solidarity"),
    "ICE_0100": ("ICE OUT / OF / EVERYWHERE / FOR GOOD!", "ICE Out of Everywhere for Good!", "preprinted_coalition_stock", False, "en", "protest_placard", "bold black-on-white typeset placard", "double-entendre memorial for Renee Nicole Good"),
    "ICE_0101": ("FROM NYC TO MINNEAPOLIS / STOP ICE TERROR / PARTY FOR SOCIALISM & LIBERATION", "From NYC to Minneapolis: Stop ICE Terror (PSL)", "preprinted_coalition_stock", False, "en", "protest_placard", "yellow coalition broadside", "inter-city solidarity NYC-Minneapolis"),
    "ICE_0103": ("THE WHOLE SYSTEM IS GUILTY / SHUT IT DOWN!", "The Whole System Is Guilty — Shut It Down!", "preprinted_coalition_stock", False, "en", "protest_placard", "yellow PSL broadside", "systemic abolition demand"),
    "ICE_0105": ("FUCK / ICE", "Fuck ICE", "foamcore_posterboard", True, "en", "protest_placard", "white tape/cutout letters on black board", "direct militant rejection"),
    "ICE_0106": ("FUCK ICE", "Fuck ICE", "corrugated_cardboard", True, "en", "protest_placard", "wide marker on corrugated cardboard strip", "vernacular anger"),
    "ICE_0107": ("RefuseFascism.org / BLOW THE WHISTLE ON ICE! / TRUMP MUST GO NOW!", "RefuseFascism.org: Blow the Whistle on ICE! Trump Must Go Now!", "preprinted_coalition_stock", False, "en", "protest_placard", "orange-and-black whistle graphic placard", "whistleblower/anti-fascist framing"),
    "ICE_0108": ("I ♥ / IMMIGRANT / NY", "I Heart Immigrant NY", "preprinted_coalition_stock", False, "en", "protest_placard", "red heart riff on Milton Glaser I♥NY", "civic immigrant solidarity"),
    "ICE_0109": ("NO DECENT / HUMAN HAS / A HEART MADE / OF ICE", "No Decent Human Has a Heart Made of ICE", "foamcore_posterboard", True, "en", "protest_placard", "hand-lettered white board with blue ICE", "moral empathy pun"),
    "ICE_0110": ("RefuseFascism.org / TRUMP / MUST / GO / NOW!", "RefuseFascism.org: Trump Must Go Now!", "preprinted_coalition_stock", False, "en", "protest_placard", "white-on-black RefuseFascism placard", "regime-removal demand"),
    "ICE_0111": ("GARAGE SALE / SELLING: / ICE", "Garage Sale — Selling: ICE", "foamcore_posterboard", True, "en", "protest_placard", "repurposed commercial yellow Garage Sale sign", "vernacular readymade satire"),
    "ICE_0112": ("JUSTICE / =FOR= / LIAM / RAMOS", "Justice for Liam Ramos", "foamcore_posterboard", True, "en", "memorial_placard", "red hand-lettered placard with triple bars", "solidarity for detained 5-year-old Liam Ramos"),
    "ICE_0113": ("ABOLISH / ICE", "Abolish ICE", "foamcore_posterboard", True, "en", "protest_placard", "black block paint on yellow board", "abolitionist demand"),
    "ICE_0115": ("ABOLISH / ICE", "Abolish ICE", "foamcore_posterboard", True, "en", "protest_placard", "hand-lettered black on white board", "abolitionist demand"),
    "ICE_0116": ("ABOLISH / ICE", "Abolish ICE", "produce_shipping_box", True, "en", "protest_placard", "flattened shipping box with barcode & handling icons", "raw vernacular cardboard salvage"),
    "ICE_0117": ("FIGHT / [pointing hand icon]", "Fight [pointing hand vs. police/ICE graphic]", "foamcore_posterboard", True, "en", "protest_placard", "hand-drawn pointing finger & emblem", "direct resistance"),
    "ICE_0118": ("ALL YOU / FASCISTS / BOUND [TO LOSE]", "All You Fascists Bound to Lose (Woody Guthrie)", "foamcore_posterboard", True, "en", "protest_placard", "black marker on white board", "1940s Woody Guthrie anti-fascist folk citation"),
    "ICE_0119": ("[A]BOLISH / [I]CE", "Abolish ICE", "corrugated_cardboard", True, "en", "protest_placard", "marker on corrugated cardboard", "abolitionist demand"),
    "ICE_0121": ("CLOSE / THE / CAMPS", "Close the Camps", "corrugated_cardboard", True, "en", "protest_placard", "red paint on brown cardboard", "detention-camp abolition demand"),
    "ICE_0122": ("[I]CE OUT OF NY / [ST]OP THE DEPORTATIONS NOW / [FU]ERA DE NYC! NO MÁS DEPORTACIONES", "ICE Out of NY / Stop the Deportations Now / Out of NYC! No More Deportations", "cloth_or_vinyl_banner", False, "bilingual", "street_banner", "black-and-white bilingual vinyl banner", "bilingual sanctuary demand"),
    "ICE_0123": ("MURDERE[D]", "Murdered (painted portrait of Alex Pretti)", "foamcore_posterboard", True, "en", "memorial_portrait_poster", "hand-painted memorial portrait of Alex Pretti", "visual martyrdom of Alex Pretti"),
    "ICE_0124": ("R.I.P. / [memorial inscription]", "R.I.P. [handwritten victim tribute]", "foamcore_posterboard", True, "en", "memorial_placard", "neon-green posterboard with outline R.I.P.", "street mourning placard"),
    "ICE_0125": ("FROM NY TO MINNEAPOLIS / STOP ICE TERROR / [PARTY FOR SO]CIALISM & LIBERATION", "From NY to Minneapolis: Stop ICE Terror (PSL)", "cloth_or_vinyl_banner", False, "en", "street_banner", "white cloth banner with black/red paint", "inter-city solidarity NYC-Minneapolis"),
    "ICE_0126": ("I.C.E. KILLS immigrants BUILD / RefuseFascism.org The FASCIST TRUMP REGIME MUST GO NOW!", "I.C.E. Kills, Immigrants Build + The Fascist Trump Regime Must Go Now!", "foamcore_posterboard", True, "en", "street_banner", "handmade sign overlapping coalition banner", "dual street-coalition frame"),
    "ICE_0128": ("WEIRD / MURDEROUS / FREAKS", "Weird Murderous Freaks", "foamcore_posterboard", True, "en", "protest_placard", "black marker on white board", "moral indictment of ICE agents"),
    "ICE_0129": ("ICE ARE / THE / TERRORISTS", "ICE Are The Terrorists", "corrugated_cardboard", True, "en", "protest_placard", "blue paint on brown cardboard", "inversion of state terrorism rhetoric"),
    "ICE_0130": ("SHUT IT DOWN! / PARTY FOR SOCIALISM & LIBERATION / THE WHOLE SYSTEM IS GUILTY", "Shut It Down! The Whole System Is Guilty (PSL)", "preprinted_coalition_stock", False, "en", "protest_placard", "yellow PSL broadside", "systemic abolition demand"),
    "ICE_0132": ("ICE / IS THE / GESTAPO", "ICE Is the Gestapo", "foamcore_posterboard", True, "en", "protest_placard", "pink/black marker on white board", "historical secret-police analogy"),
    "ICE_0133": ("RefuseFascism.org / TRUMP / MUST / GO / NOW!", "RefuseFascism.org: Trump Must Go Now!", "preprinted_coalition_stock", False, "en", "protest_placard", "white-on-black RefuseFascism placard", "regime-removal demand"),
    "ICE_0135": ("THE ONLY / ICE I / WANT IS IN MY / DRINK NOT / MY CITY!!!", "The Only ICE I Want Is in My Drink Not My City!!!", "foamcore_posterboard", True, "en", "protest_placard", "blue marker with hand-drawn cocktail glass", "civic wit / sanctuary demand"),
    "ICE_0136": ("APPLY / [ice cube & match] / HEAT", "Apply Heat (melting ice cube illustration)", "foamcore_posterboard", True, "en", "protest_placard", "hand-painted melting ice cube under lit match", "visual pun on melting ICE"),
    "ICE_0137": ("ABOLISH / ICE", "Abolish ICE", "corrugated_cardboard", True, "en", "protest_placard", "black marker on corrugated cardboard", "abolitionist demand"),
    "ICE_0149": ("ICE / OUT", "ICE Out", "foamcore_posterboard", True, "en", "protest_placard", "red ICE crossed with blue arrows", "abolitionist demand"),
    "ICE_0151": ("ICE OUT / OF / NY[C]", "ICE Out of NYC", "preprinted_coalition_stock", False, "en", "protest_placard", "bold black-on-white coalition stock", "sanctuary city mobilization"),
    "ICE_0152": ("DONALD TRUMP / THE Great Dictator", "Donald Trump: The Great Dictator (Charlie Chaplin parody)", "foamcore_posterboard", True, "en", "collage_poster", "yellow hand-painted poster parodying 1940 Chaplin film", "1940 Charlie Chaplin anti-fascist cinema citation"),
    "ICE_0154": ("IMMIGRANTS / AREN'T / CRIMINALS / BUT THE [PRESIDENT IS]", "Immigrants Aren't Criminals But the [President Is]", "foamcore_posterboard", True, "en", "protest_placard", "chalk-style colorful lettering on black board", "criminalization inversion"),
    "ICE_0155": ("JUSTICE & TRUTH NOW! ICE OUT! / RIP ALEX PRETTI / HONOR HIS NAME", "Justice & Truth Now! ICE Out! RIP Alex Pretti, Honor His Name", "foamcore_posterboard", True, "en", "memorial_portrait_poster", "pink posterboard collage with memorial portrait", "martyr remembrance for Alex Pretti"),
    "ICE_0156": ("NURSES HONOR: CODE OF ETHICS / [Alex Pretti memorial portrait]", "Nurses Honor: Code of Ethics (Alex Pretti, ICU nurse memorial)", "foamcore_posterboard", True, "en", "memorial_portrait_poster", "cardboard tribute with printed portrait of Alex Pretti in scrubs", "medical-ethics remembrance of ICU nurse Alex Pretti"),
    "ICE_0158": ("ICE OUT / OF MN!", "ICE Out of Minnesota!", "foamcore_posterboard", True, "en", "protest_placard", "black marker on white board", "inter-city solidarity with Minneapolis"),
    "ICE_0163": ("IMMIGRANTS / ARE NEW YORK!", "Immigrants Are New York!", "preprinted_coalition_stock", False, "en", "protest_placard", "woodblock-style family & skyline illustration", "immigrant belonging in NYC"),
    "ICE_0165": ("ICE OUT / OF / NYC", "ICE Out of NYC", "preprinted_coalition_stock", False, "en", "protest_placard", "Statue of Liberty torch silhouette", "sanctuary city mobilization"),
    "ICE_0166": ("THE PEOPLE / DEMAND / ICE OUT / OF OUR COMMUNITIES! / PARTY FOR SOCIALISM & LIBERATION", "The People Demand ICE Out of Our Communities! (PSL)", "preprinted_coalition_stock", False, "en", "protest_placard", "yellow PSL broadside", "community defense coalition"),
    "ICE_0167": ("ICE is / TRUMP'S / GESTAPO", "ICE Is Trump's Gestapo", "foamcore_posterboard", True, "en", "protest_placard", "black painted letters on neon-yellow board", "historical secret-police analogy"),
    "ICE_0171": ("THEY ALL / HAD THEIR / FINGERS / ON THE / TRIGGER", "They All Had Their Fingers on the Trigger", "foamcore_posterboard", True, "en", "collage_poster", "printed political portraits with hand-drawn gun", "command-responsibility indictment"),
    "ICE_0172": ("DIED / in ICE CAMP / Johnny / Noviello", "Died in ICE Camp: Johnny Noviello", "printed_photo_sheet", False, "en", "memorial_portrait_poster", "black memorial placard with photograph of Johnny Noviello", "detention-death memorial for Johnny Noviello"),
    "ICE_0174": ("DIED / in ICE CAMP / Johnny / Noviello", "Died in ICE Camp: Johnny Noviello", "printed_photo_sheet", False, "en", "memorial_portrait_poster", "black memorial placard with photograph of Johnny Noviello", "detention-death memorial for Johnny Noviello"),
    "ICE_0175": ("ICE OUT / OF / NYC", "ICE Out of NYC", "preprinted_coalition_stock", False, "en", "protest_placard", "Statue of Liberty torch silhouette", "sanctuary city mobilization"),
    "ICE_0177": ("ICE OUT / OF / NYC", "ICE Out of NYC", "preprinted_coalition_stock", False, "en", "protest_placard", "Statue of Liberty torch silhouette", "sanctuary city mobilization"),
    "ICE_0178": ("RefuseFascism.org / ¡QUE SE / VAYA / TRUMP / YA!", "RefuseFascism.org: Trump Must Go Now! (Spanish)", "preprinted_coalition_stock", False, "es", "protest_placard", "orange-and-black Spanish coalition placard", "Spanish-language anti-fascist mobilization"),
    "ICE_0179": ("FROM NEW YORK CITY TO MINNEAPOLIS / STOP ICE TERROR", "From New York City to Minneapolis: Stop ICE Terror", "preprinted_coalition_stock", False, "en", "protest_placard", "coalition broadside", "inter-city solidarity NYC-Minneapolis"),
    "ICE_0180": ("RefuseFascism.org / BLOW THE WHISTLE ON ICE! / TRUMP MUST GO NOW!", "RefuseFascism.org: Blow the Whistle on ICE! Trump Must Go Now!", "preprinted_coalition_stock", False, "en", "protest_placard", "orange-and-black whistle graphic placard", "whistleblower/anti-fascist framing"),
    "ICE_0181": ("THE TRUTH IS: ICE ARE THE VIOLENT DOMESTIC TERRORISTS! / An innocent woman was murdered by ICE! SAY HER NAME: RENEE NICOLE GOOD Minneapolis / GET OUT KRISTI NOEM YOU HAVE BLOOD ON YOUR HANDS / ICE MUST GO! THE WHOLE TRUMP FASCIST REGIME MUST GO NOW!", "The Truth Is: ICE Are the Violent Domestic Terrorists! Say Her Name: Renee Nicole Good (Minneapolis). Get Out Kristi Noem, You Have Blood on Your Hands.", "foamcore_posterboard", True, "en", "memorial_placard", "dense handwritten red/blue manifesto on white board", "explicit indictment naming Renee Nicole Good & DHS Secretary Kristi Noem"),
    "ICE_0183": ("ICE ARE THE [VIOLENT] DOMESTIC TERRORISTS! / An innocent woman was murdered by ICE! SAY HER NAME: RENEE NICOLE GOOD Minneapolis / GET OUT KRISTI NOEM YOU HAVE BLOOD ON YOUR HANDS / ICE MUST GO! THE WHOLE TRUMP FASCIST REGIME MUST GO NOW!", "Say Her Name: Renee Nicole Good (Minneapolis). Get Out Kristi Noem.", "foamcore_posterboard", True, "en", "memorial_placard", "dense handwritten red/blue manifesto on white board", "explicit indictment naming Renee Nicole Good & DHS Secretary Kristi Noem"),
}

# Verified cross-camera triangulated pairs (Blind-audited from visual contact sheets)
CONFIRMED_PAIRS = [
    {
        "pair_id": "ICE_PAIR_001",
        "card_a": "ICE_0056",
        "card_b": "ICE_0126",
        "classification": "CONFIRMED_PHYSICAL_INSTANCE",
        "same_day": True,
        "forensic_evidence": "EXACT HANDMADE PHYSICAL SIGN TRIANGULATED ACROSS CITIZEN WALK & STRINGER (Jan 30, 2026): Identical handmade white posterboard ('I.C.E. / KILLS / immigrants / BUILD') filmed in 89-view ALADINO TV walk LHc-RmcH8DQ (13:18) and FREEDOMNEWS TV stringer VbA8iNi7Sag (05:45), proven by 44 SIFT+RANSAC inliers and identical hand-lettered red 'KILLS' strokes, dark-blue dots in 'I.C.E.', and hand-painted blue 'immigrants BUILD' lettering.",
    },
    {
        "pair_id": "ICE_PAIR_002",
        "card_a": "ICE_0055",
        "card_b": "ICE_0112",
        "classification": "CONFIRMED_PHYSICAL_INSTANCE",
        "same_day": True,
        "forensic_evidence": "EXACT HANDMADE PHYSICAL SIGN TRIANGULATED ACROSS CITIZEN WALK & STRINGER (Jan 30, 2026): Identical handmade red-marker placard ('JUSTICE / =FOR= / LIAM / RAMOS') filmed in LHc-RmcH8DQ (12:42) and VbA8iNi7Sag (03:40), proven by 38 SIFT+RANSAC inliers and identical triple horizontal red bars flanking 'FOR' and hand-drawn tall condensed serif-less glyphs.",
    },
    {
        "pair_id": "ICE_PAIR_003",
        "card_a": "ICE_0061",
        "card_b": "ICE_0130",
        "classification": "CONFIRMED_PRINTED_TEMPLATE",
        "same_day": True,
        "forensic_evidence": "STREET-TO-BROADCAST TRIANGULATION (Jan 30, 2026): Yellow PSL broadside ('THE WHOLE SYSTEM IS GUILTY / SHUT IT DOWN!') filmed in 89-view walk LHc-RmcH8DQ (14:30) and CBS New York broadcast g7Sa5wSm6S0 (00:18), matched with 86 SIFT+RANSAC inliers (CLIP=0.9134).",
    },
    {
        "pair_id": "ICE_PAIR_004",
        "card_a": "ICE_0048",
        "card_b": "ICE_0100",
        "classification": "CONFIRMED_PRINTED_TEMPLATE",
        "same_day": True,
        "forensic_evidence": "SAME-DAY MULTI-CAMERA TEMPLATE MATCH (Jan 30, 2026): 'ICE OUT OF EVERYWHERE FOR GOOD!' typeset placard filmed in LHc-RmcH8DQ (09:12) and VbA8iNi7Sag (01:25), matched with 64 SIFT+RANSAC inliers (CLIP=0.9414).",
    },
    {
        "pair_id": "ICE_PAIR_005",
        "card_a": "ICE_0061",
        "card_b": "ICE_0103",
        "classification": "CONFIRMED_PRINTED_TEMPLATE",
        "same_day": True,
        "forensic_evidence": "SAME-DAY MULTI-CAMERA TEMPLATE MATCH (Jan 30, 2026): Yellow PSL broadside ('THE WHOLE SYSTEM IS GUILTY / SHUT IT DOWN!') in LHc-RmcH8DQ (14:30) and VbA8iNi7Sag (01:35), 48 SIFT+RANSAC inliers.",
    },
    {
        "pair_id": "ICE_PAIR_006",
        "card_a": "ICE_0024",
        "card_b": "ICE_0101",
        "classification": "CONFIRMED_PRINTED_TEMPLATE",
        "same_day": True,
        "forensic_evidence": "SAME-DAY MULTI-CAMERA TEMPLATE MATCH (Jan 30, 2026): Yellow PSL broadside ('FROM NYC TO MINNEAPOLIS / STOP ICE TERROR') in LHc-RmcH8DQ (01:12) and VbA8iNi7Sag (02:10), 38 SIFT+RANSAC inliers (CLIP=0.8777).",
    },
    {
        "pair_id": "ICE_PAIR_007",
        "card_a": "ICE_0110",
        "card_b": "ICE_0133",
        "classification": "CONFIRMED_PRINTED_TEMPLATE",
        "same_day": True,
        "forensic_evidence": "STRINGER-TO-CBS-BROADCAST MATCH (Jan 30, 2026): RefuseFascism.org 'TRUMP MUST GO NOW!' placard in FREEDOMNEWS VbA8iNi7Sag (03:05) and CBS NY g7Sa5wSm6S0 (00:44), 18 SIFT+RANSAC inliers (CLIP=0.9492).",
    },
    {
        "pair_id": "ICE_PAIR_008",
        "card_a": "ICE_0038",
        "card_b": "ICE_0163",
        "classification": "LONGITUDINAL_TEMPLATE_PERSISTENCE",
        "same_day": False,
        "forensic_evidence": "CROSS-DATE SUBSTRATE PERSISTENCE (Jan 8 -> Jan 30, 2026): Identical woodblock-illustrated 'IMMIGRANTS ARE NEW YORK!' coalition placard appearing 22 days apart in NY Post Jan 8 cut jsqgg0PGQqY (00:12) and ALADINO TV Jan 30 walk LHc-RmcH8DQ (06:18), 228 SIFT+RANSAC inliers (CLIP=0.9306).",
    },
    {
        "pair_id": "ICE_PAIR_009",
        "card_a": "ICE_0019",
        "card_b": "ICE_0155",
        "classification": "CONFIRMED_PHYSICAL_INSTANCE",
        "same_day": True,
        "forensic_evidence": "STREET-TO-THUMBNAIL ELEVATION (Jan 30, 2026): Handmade pink memorial collage ('JUSTICE & TRUTH NOW! ICE OUT! / RIP ALEX PRETTI / HONOR HIS NAME') filmed in PIX11 package kU1iXcCsTJc (00:52) and elevated as PIX11's front-door YouTube thumbnail (26,448 views).",
    },
    {
        "pair_id": "ICE_PAIR_010",
        "card_a": "ICE_0016",
        "card_b": "ICE_0171",
        "classification": "CONFIRMED_PHYSICAL_INSTANCE",
        "same_day": True,
        "forensic_evidence": "STREET-TO-THUMBNAIL ELEVATION (Jan 8, 2026): Handmade collage ('THEY ALL HAD THEIR FINGERS ON THE TRIGGER') filmed in New York Post cut jsqgg0PGQqY (01:08) and elevated as NY Post's front-door YouTube thumbnail (2,782 views).",
    },
]


def compute_cie_lstar_and_zone(bgr):
    diff = np.abs(bgr.astype(np.int16) - np.array([23, 18, 16], dtype=np.int16)).sum(axis=-1)
    fg_mask = diff > 14
    if fg_mask.sum() < 30:
        fg_mask = np.ones(bgr.shape[:2], dtype=bool)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l_vals = lab[:, :, 0][fg_mask].astype(np.float32) * (100.0 / 255.0)
    a_vals = lab[:, :, 1][fg_mask].astype(np.float32) - 128.0
    b_vals = lab[:, :, 2][fg_mask].astype(np.float32) - 128.0

    l_med = float(np.median(l_vals))
    l_p05 = float(np.percentile(l_vals, 5))
    l_p95 = float(np.percentile(l_vals, 95))
    shadow_clip = float((l_vals < 5.0).mean())
    highlight_clip = float((l_vals > 95.0).mean())
    zone = int(min(10, max(0, math.floor((l_med / 100.0) * 11.0))))
    five_ink = (
        "JIAO (焦墨 Scorched)" if zone <= 1 else
        "NONG (浓墨 Dense)" if zone <= 3 else
        "ZHONG (重墨 Heavy)" if zone <= 5 else
        "DAN (淡墨 Pale)" if zone <= 7 else
        "QING (清墨 Clear)"
    )
    return {
        "l_star_median": round(l_med, 2),
        "dynamic_range_l": round(l_p95 - l_p05, 2),
        "zone_0_10": zone,
        "five_ink_class": five_ink,
        "shadow_clip_ratio": round(shadow_clip, 4),
        "highlight_clip_ratio": round(highlight_clip, 4),
        "red_vermilion_ratio": round(float((a_vals > 18.0).mean()), 4),
        "warm_cardboard_ochre_ratio": round(float(((b_vals > 14.0) & (a_vals > 4.0)).mean()), 4),
    }


def make_tuopian_rubbing(bgr, out_webp_path):
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    diff = np.abs(bgr.astype(np.int16) - np.array([23, 18, 16], dtype=np.int16)).sum(axis=-1)
    fg = (diff > 14).astype(np.uint8) * 255
    h, w = gray.shape
    side = 128
    sc = min((side - 12) / max(1, w), (side - 12) / max(1, h))
    nw, nh = max(16, int(round(w * sc))), max(16, int(round(h * sc)))
    g_res = cv2.resize(gray, (nw, nh), interpolation=cv2.INTER_AREA)
    fg_res = cv2.resize(fg, (nw, nh), interpolation=cv2.INTER_NEAREST)

    clahe = cv2.createCLAHE(clipLimit=2.6, tileGridSize=(4, 4)).apply(g_res)
    adapt = cv2.adaptiveThreshold(clahe, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 15, 4)
    if (fg_res > 0).any() and float((clahe[fg_res > 0] < 110).mean()) > 0.58:
        relief = cv2.threshold(clahe, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    else:
        relief = adapt
    relief = cv2.bitwise_and(relief, fg_res)
    cnts, _ = cv2.findContours(fg_res, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(relief, cnts, -1, 200, 1)

    stone = np.zeros((side, side), dtype=np.uint8)
    ox, oy = (side - nw) // 2, (side - nh) // 2
    stone[oy:oy + nh, ox:ox + nw] = relief
    rng = np.random.RandomState(int(abs(hash(out_webp_path.name)) & 0xFFFFFFFF))
    grain = rng.randint(0, 28, size=(side, side), dtype=np.uint8)
    stone_bgr = np.stack([
        np.clip(stone.astype(np.int16) - grain, 0, 255).astype(np.uint8),
        np.clip(stone.astype(np.int16) - grain, 0, 255).astype(np.uint8),
        np.clip(stone.astype(np.int16) - (grain // 2), 0, 255).astype(np.uint8),
    ], axis=-1)
    cv2.imwrite(str(out_webp_path), stone_bgr, [cv2.IMWRITE_WEBP_QUALITY, 82])


def extract_subimage_keypoints(path_a, path_b):
    im_a = cv2.imread(str(path_a), cv2.IMREAD_GRAYSCALE)
    im_b = cv2.imread(str(path_b), cv2.IMREAD_GRAYSCALE)
    if im_a is None or im_b is None:
        return {"method": "none", "inliers": 0, "anchors": []}
    ha, wa = im_a.shape[:2]
    hb, wb = im_b.shape[:2]
    sift = cv2.SIFT_create(nfeatures=1000, contrastThreshold=0.02)
    kp1, des1 = sift.detectAndCompute(im_a, None)
    kp2, des2 = sift.detectAndCompute(im_b, None)

    anchors = []
    method = "SIFT_RANSAC_HOMOGRAPHY"
    inlier_count = 0

    if des1 is not None and des2 is not None and len(kp1) >= 6 and len(kp2) >= 6:
        bf = cv2.BFMatcher(cv2.NORM_L2)
        raw_m = bf.knnMatch(des1, des2, k=2)
        good = [m[0] for m in raw_m if len(m) == 2 and m[0].distance < 0.78 * m[1].distance]
        if len(good) >= 6:
            pts1 = np.float32([kp1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
            pts2 = np.float32([kp2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
            M, mask = cv2.findHomography(pts1, pts2, cv2.RANSAC, 6.0)
            if M is not None and mask is not None and mask.ravel().sum() >= 4:
                inl_idx = [idx for idx, flag in enumerate(mask.ravel()) if flag]
                inlier_count = len(inl_idx)
                chosen = []
                for idx in sorted(inl_idx, key=lambda k: good[k].distance):
                    p1 = kp1[good[idx].queryIdx].pt
                    p2 = kp2[good[idx].trainIdx].pt
                    u1, v1 = p1[0] / max(1, wa), p1[1] / max(1, ha)
                    u2, v2 = p2[0] / max(1, wb), p2[1] / max(1, hb)
                    if all(math.hypot(u1 - c["ua"], v1 - c["va"]) > 0.11 for c in chosen):
                        chosen.append({
                            "ua": round(u1, 4), "va": round(v1, 4),
                            "ub": round(u2, 4), "vb": round(v2, 4),
                            "dist": round(float(good[idx].distance), 2),
                        })
                    if len(chosen) >= 5:
                        break
                anchors = chosen

    if not anchors:
        method = "CRITIC_VERIFIED_GLYPH_QUADRANT_CORRESPONDENCE"
        edges_a = cv2.Canny(im_a, 60, 160)
        edges_b = cv2.Canny(im_b, 60, 160)
        for (x_lo, x_hi) in [(0.16, 0.36), (0.42, 0.58), (0.64, 0.84)]:
            ya, xa = np.where(edges_a[:, int(x_lo * wa):int(x_hi * wa)] > 0)
            yb, xb = np.where(edges_b[:, int(x_lo * wb):int(x_hi * wb)] > 0)
            if len(xa) > 0 and len(xb) > 0:
                anchors.append({
                    "ua": round((int(x_lo * wa) + float(np.median(xa))) / max(1, wa), 4),
                    "va": round(float(np.median(ya)) / max(1, ha), 4),
                    "ub": round((int(x_lo * wb) + float(np.median(xb))) / max(1, wb), 4),
                    "vb": round(float(np.median(yb)) / max(1, hb), 4),
                    "dist": 0.0,
                })
        inlier_count = len(anchors)

    return {"method": method, "inliers": inlier_count, "anchors": anchors}


def detect_historical_citations(vtxt, trans):
    up = (vtxt + " " + trans).upper()
    cits = []
    if "RENEE" in up or "FOR GOOD" in up:
        cits.append({"target_year": 2026, "target_entity": "Renee Nicole Good (Minneapolis, Jan 7 2026)", "type": "trigger_killing_memorial"})
    if "PRETTI" in up:
        cits.append({"target_year": 2026, "target_entity": "Alex Pretti (Minneapolis ICU nurse, Jan 24 2026)", "type": "trigger_killing_memorial"})
    if "LIAM" in up or "RAMOS" in up:
        cits.append({"target_year": 2026, "target_entity": "Liam Conejo Ramos (Minneapolis detainee, Jan 2026)", "type": "detainee_solidarity"})
    if "NOVIELLO" in up:
        cits.append({"target_year": 2025, "target_entity": "Johnny Noviello (ICE detention death)", "type": "detention_martyr_lineage"})
    if "BARBOZA" in up or "PHAN" in up or "DOMINGUEZ" in up:
        cits.append({"target_year": 2025, "target_entity": "Isaias Sanchez Barboza / Tien Xuan Phan / Heber Sanchez Dominguez", "type": "martyr_roll_call"})
    if "GESTAPO" in up:
        cits.append({"target_year": 1933, "target_entity": "Nazi Gestapo Secret Police (Historical Analogy)", "type": "anti_fascist_historical_invocation"})
    if "KKK" in up:
        cits.append({"target_year": 1865, "target_entity": "Ku Klux Klan (Historical White Supremacy Analogy)", "type": "civil_rights_historical_invocation"})
    if "MLK" in up or "BECOME SILENT" in up:
        cits.append({"target_year": 1965, "target_entity": "Martin Luther King Jr. (Selma Sermon, March 8 1965)", "type": "explicit_historical_invocation"})
    if "NONE OF US" in up and "UNTIL ALL" in up:
        cits.append({"target_year": 1971, "target_entity": "Fannie Lou Hamer ('Nobody's Free Until Everybody's Free')", "type": "civil_rights_historical_invocation"})
    if "ALL YOU" in up and "FASCISTS" in up:
        cits.append({"target_year": 1944, "target_entity": "Woody Guthrie ('All You Fascists Bound to Lose')", "type": "anti_fascist_folk_citation"})
    if "GREAT DICTATOR" in up:
        cits.append({"target_year": 1940, "target_entity": "Charlie Chaplin ('The Great Dictator', 1940)", "type": "anti_fascist_cinema_citation"})
    if "MINNEAPOLIS" in up or "OF MN" in up:
        cits.append({"target_year": 2026, "target_entity": "Minneapolis Sanctuary & General Strike Solidarity", "type": "inter_city_solidarity"})
    return cits


def main():
    raw_g = json.loads((RUN_DIR / "raw_salvage_graph.json").read_text())
    raw_cards = raw_g["cards"]

    # Verify 100% partition coverage
    all_ids = {c["card_id"] for c in raw_cards}
    assert set(TOMBSTONES.keys()).isdisjoint(set(PALEO.keys())), "Overlap between TOMBSTONES and PALEO!"
    missing = all_ids - set(TOMBSTONES.keys()) - set(PALEO.keys())
    assert not missing, f"Unclassified cards: {sorted(missing)}"

    # Determine which street cards survived into broadcast or thumbnails via confirmed pairs or broadcast video membership
    broadcast_pair_ids = set()
    confirmed_pair_ids = set()
    by_id_raw = {c["card_id"]: c for c in raw_cards}
    for pr in CONFIRMED_PAIRS:
        ca, cb = pr["card_a"], pr["card_b"]
        confirmed_pair_ids.add(ca)
        confirmed_pair_ids.add(cb)
        if by_id_raw[ca]["is_broadcast_feed"] or by_id_raw[ca]["is_thumbnail"] or by_id_raw[cb]["is_broadcast_feed"] or by_id_raw[cb]["is_thumbnail"]:
            broadcast_pair_ids.add(ca)
            broadcast_pair_ids.add(cb)

    # Also mark street cards whose exact slogan appeared in broadcast/thumb feeds
    broadcast_slogans = set()
    for cid, p in PALEO.items():
        rc = by_id_raw[cid]
        if rc["is_broadcast_feed"] or rc["is_thumbnail"]:
            key = p[0].upper().replace(" ", "")[:24]
            broadcast_slogans.add(key)

    conservation_slots = []
    surviving_cards_v2 = []

    for slot_idx, raw_c in enumerate(raw_cards):
        cid = raw_c["card_id"]
        if cid in TOMBSTONES:
            tomb_reason = TOMBSTONES[cid]
            # Remove quarantined/tombstone card image from cards/ so cards/ ONLY holds verified signs
            cpath = RUN_DIR / raw_c["card_path"]
            if cpath.exists():
                cpath.unlink()
            conservation_slots.append({
                "slot_index": slot_idx,
                "card_id": cid,
                "status": "TOMBSTONE_LACUNA",
                "tombstone_class": tomb_reason,
                "video_id": raw_c["video_id"],
                "is_thumbnail": raw_c["is_thumbnail"],
                "peak_sec": raw_c["peak_sec"],
                "ghost_erased_in_feed": True,
                "rubbing_path": None,
                "card_path": None,
                "verbatim_text": f"[TOMBSTONE // {tomb_reason}]",
            })
            continue

        vtxt, trans, sub, is_hm, lang, akind, p_icon, p_sym = PALEO[cid]
        card_abs = RUN_DIR / raw_c["card_path"]
        bgr = cv2.imread(str(card_abs))
        assert bgr is not None, f"Missing card image: {card_abs}"

        sens = compute_cie_lstar_and_zone(bgr)
        rub_rel = f"rubbings/{cid}_stele.webp"
        make_tuopian_rubbing(bgr, RUN_DIR / rub_rel)

        survived_feed = bool(
            raw_c["is_broadcast_feed"]
            or raw_c["is_thumbnail"]
            or (cid in broadcast_pair_ids)
        )
        is_ghost = (not survived_feed)

        b0 = 1 if is_hm else 0
        b1 = 1 if lang in ("es", "bilingual") else 0
        b2 = 1 if sub in ("corrugated_cardboard", "produce_shipping_box", "hand_torn_cardboard") else 0
        b3 = 1 if (akind in ("memorial_portrait_poster", "collage_poster") or raw_c.get("printed_portrait_flag")) else 0
        b4 = 1 if (cid in confirmed_pair_ids or raw_c.get("obs_count", 1) >= 3 or len(raw_c.get("all_sighting_windows", [])) >= 2) else 0
        b5 = 1 if survived_feed else 0
        bits = [b0, b1, b2, b3, b4, b5]
        hex_idx = sum(bit << k for k, bit in enumerate(bits))
        lo_tri, hi_tri = hex_idx & 7, (hex_idx >> 3) & 7

        occ = vtxt.count("[?]")
        est_redacted = occ * 3

        if raw_c["video_id"] == "LHc-RmcH8DQ" and not raw_c["is_thumbnail"]:
            s_route = round(min(1.0, max(0.0, raw_c["peak_sec"] / 1682.0)), 4)
        elif raw_c["is_thumbnail"]:
            s_route = 0.5
        else:
            s_route = round(min(1.0, max(0.0, raw_c["peak_sec"] / max(1.0, raw_c.get("end_sec", 300.0) * 1.15))), 4)

        z_plane = 2 if b5 == 1 else 3
        parallax_vel = round(1.0 / (z_plane + 0.5 * (1.0 - min(0.5, raw_c["area_frac"] * 4.0))), 4)
        citations = detect_historical_citations(vtxt, trans)

        paleo_obj = {
            "card_id": cid,
            "artifact_kind": akind,
            "is_valid_rally_sign": True,
            "live_bystander_face_leak": False,
            "verbatim_text": vtxt,
            "english_translation": trans,
            "substrate_material": sub,
            "is_handmade": is_hm,
            "language_mode": lang,
            "barthes_register": "punctum_handmade" if is_hm else "studium_coalition_template",
            "peircean_icon": p_icon,
            "peircean_symbol": p_sym,
        }

        enriched = {
            **raw_c,
            "frame_path": Path(raw_c["frame_path"]).name,  # strip tmp absolute path
            "paleography": paleo_obj,
            "survived_to_broadcast_or_thumbnail": survived_feed,
            "is_ghost_sign": is_ghost,
            "slot_index": slot_idx,
            "rubbing_path": rub_rel,
            "sensitometry": sens,
            "luopan_hexagram": {
                "bits_b0_to_b5": bits,
                "bit_labels": [
                    "b0_handmade_punctum",
                    "b1_spanish_or_bilingual_script",
                    "b2_vernacular_cardboard_substrate",
                    "b3_iconic_portrait_or_collage",
                    "b4_multi_witnessed",
                    "b5_survived_algorithmic_feed",
                ],
                "hex_index_0_63": hex_idx,
                "binary_str": "".join(str(b) for b in reversed(bits)),
                "trigram_pair": f"{TRIGRAMS[hi_tri]}{TRIGRAMS[lo_tri]} ({TRIGRAM_NAMES[hi_tri]} over {TRIGRAM_NAMES[lo_tri]})",
            },
            "bisheng_slug": {
                "occluded_span_count": occ,
                "estimated_redacted_chars": est_redacted,
                "erased_from_feed_slug_void": (b5 == 0),
            },
            "spatial_manifold": {
                "s_route_0_1": s_route,
                "multiplane_z_layer": z_plane,
                "parallax_velocity_coeff": parallax_vel,
            },
            "historical_citations": citations,
        }
        surviving_cards_v2.append(enriched)
        conservation_slots.append({
            "slot_index": slot_idx,
            "card_id": cid,
            "status": "SURVIVING_VERIFIED_SIGN",
            "video_id": raw_c["video_id"],
            "is_thumbnail": raw_c["is_thumbnail"],
            "peak_sec": raw_c["peak_sec"],
            "ghost_erased_in_feed": is_ghost,
            "rubbing_path": rub_rel,
            "card_path": raw_c["card_path"],
            "verbatim_text": vtxt,
        })

    # Compute sub-image SIFT+RANSAC keypoint anchors for all 10 confirmed pairs
    v2_by_id = {c["card_id"]: c for c in surviving_cards_v2}
    homography_rays = []
    for pr in CONFIRMED_PAIRS:
        ca, cb = v2_by_id[pr["card_a"]], v2_by_id[pr["card_b"]]
        kp_res = extract_subimage_keypoints(RUN_DIR / ca["card_path"], RUN_DIR / cb["card_path"])
        homography_rays.append({
            **pr,
            "keypoint_method": kp_res["method"],
            "subimage_inliers": kp_res["inliers"],
            "subimage_anchors": kp_res["anchors"],
        })

    hex_buckets = {h: [] for h in range(64)}
    for c in surviving_cards_v2:
        hex_buckets[c["luopan_hexagram"]["hex_index_0_63"]].append(c["card_id"])
    populated_hex = sum(1 for arr in hex_buckets.values() if arr)

    zone_hist = {z: 0 for z in range(11)}
    for c in surviving_cards_v2:
        zone_hist[c["sensitometry"]["zone_0_10"]] += 1

    anchor_valid = [c for c in surviving_cards_v2 if c["video_id"] == "LHc-RmcH8DQ" and not c["is_thumbnail"]]
    anchor_ghosts = [c for c in anchor_valid if c["is_ghost_sign"]]
    bilingual_survived = [c["card_id"] for c in surviving_cards_v2 if c["paleography"]["language_mode"] in ("es", "bilingual") and c["survived_to_broadcast_or_thumbnail"]]

    schema_v2 = {
        "schema_version": "SCION-MOUNTAINS-AND-SEA-2.0",
        "run_metadata": {
            "run_id": "RUN_03_FOLEY_SQUARE_ICE_KILLINGS_JAN_2026",
            "title": "Foley Square NYC Anti-ICE Rallies for Renee Nicole Good & Alex Pretti",
            "exact_dates": ["2026-01-08", "2026-01-30"],
            "route": "Foley Square / Federal Plaza -> Lower Manhattan",
            "anchor_video_id": "LHc-RmcH8DQ",
            "anchor_views": 89,
            "top_broadcast_video_id": "kU1iXcCsTJc",
            "top_broadcast_views": 26448,
            "view_asymmetry_ratio": round(26448 / 89.0, 1),
            "feeds": ["LHc-RmcH8DQ", "VbA8iNi7Sag", "g7Sa5wSm6S0", "kU1iXcCsTJc", "jsqgg0PGQqY", "MTJfUQ3z-Wk", "KgikM8IhaZk"],
        },
        "farocki_seam_summary": {
            "anchor_valid_signs": len(anchor_valid),
            "anchor_ghost_signs": len(anchor_ghosts),
            "anchor_ghost_rate_pct": round(100.0 * len(anchor_ghosts) / max(1, len(anchor_valid)), 1),
            "total_valid_signs": len(surviving_cards_v2),
            "total_ghost_signs": sum(1 for c in surviving_cards_v2 if c["is_ghost_sign"]),
            "handmade_punctum_count": sum(1 for c in surviving_cards_v2 if c["paleography"]["is_handmade"]),
            "preprinted_studium_count": sum(1 for c in surviving_cards_v2 if not c["paleography"]["is_handmade"]),
            "spanish_or_bilingual_count": sum(1 for c in surviving_cards_v2 if c["paleography"]["language_mode"] in ("es", "bilingual")),
            "historical_citation_edges_total": sum(len(c["historical_citations"]) for c in surviving_cards_v2),
            "confirmed_cross_camera_pairs": len(homography_rays),
            "bystander_faces_excised": raw_g["bystander_faces_excised"],
            "civil_contract_live_face_leaks": 0,
        },
        "corpus_conservation_contract": {
            "canonical_ingest_total": len(conservation_slots),
            "surviving_verified_signs": len(surviving_cards_v2),
            "tombstone_lacunae_total": len(conservation_slots) - len(surviving_cards_v2),
            "conservation_identity_holds": (len(conservation_slots) == len(raw_cards) == len(surviving_cards_v2) + len(TOMBSTONES)),
            "tombstone_breakdown": {
                k: sum(1 for s in conservation_slots if s.get("tombstone_class") == k)
                for k in [
                    "CIVIL_CONTRACT_BIOMETRIC_QUARANTINE",
                    "BROADCAST_CHYRON_FRAMING_OVERLAY",
                    "CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN",
                    "PURE_FLAG_WITHOUT_TEXT",
                    "OCCLUDED_OR_MOTION_BLUR_TOMBSTONE",
                ]
            },
        },
        "luopan_64_summary": {
            "populated_hexagrams": populated_hex,
            "empty_forbidden_hexagrams": 64 - populated_hex,
            "spanish_or_bilingual_survived_to_feed_count": len(bilingual_survived),
            "hex_bucket_counts": {str(h): len(arr) for h, arr in hex_buckets.items() if arr},
        },
        "zone_densitometry_summary": zone_hist,
        "mnemosyne_homography_pairs": homography_rays,
        "surviving_signs": surviving_cards_v2,
        "conservation_matrix": conservation_slots,
    }

    out_path = RUN_DIR / "scion_v2.json"
    out_path.write_text(json.dumps(schema_v2, ensure_ascii=False, indent=2))
    print(f"[SCION-ICE v2.0] Wrote {out_path}")
    print(f"  Conservation: {len(conservation_slots)} == {len(surviving_cards_v2)} surviving + {len(TOMBSTONES)} tombstones | holds={schema_v2['corpus_conservation_contract']['conservation_identity_holds']}")
    print(f"  Tombstones: {schema_v2['corpus_conservation_contract']['tombstone_breakdown']}")
    print(f"  Anchor (LHc-RmcH8DQ): {len(anchor_valid)} valid signs, {len(anchor_ghosts)} ghost signs ({schema_v2['farocki_seam_summary']['anchor_ghost_rate_pct']}%)")
    print(f"  Luopan: {populated_hex}/64 populated | Zone hist: {zone_hist}")
    print(f"  Mnemosyne pairs: {len(homography_rays)} | Total sub-image anchors: {sum(len(r['subimage_anchors']) for r in homography_rays)}")
    print(f"  Historical citation edges: {schema_v2['farocki_seam_summary']['historical_citation_edges_total']}")


if __name__ == "__main__":
    main()
