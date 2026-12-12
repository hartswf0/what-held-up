# WHERE ARE THE SIGNS? — June 2020 George Floyd Brooklyn Bridge Crossings

**Primary Anchor Walk:** `8y9osVz-_QI` (GaddahRa KOG, `38:49`, `78` views, June 21, 2020) — Brooklyn / Cadman Plaza (`s_route = 0.0`) → Brooklyn Bridge Promenade → City Hall / Foley Square (`s_route = 1.0`)  
**Multi-Date Sibling & Broadcast Feeds:** `cksoCaodVOE` (Bloomberg News, June 4, 2020, `34:03`, `8,473` views), `Sm0LT2IhDTc` (社區正義之聲 / Voice of Community Justice NY, June 4, 2020, `01:06`, `9` views — same-day multi-cam twin with `cksoCaodVOE`), `4414k6Krd8w` (Mr. NYC Subway, June 1, 2020, `12:55`, `1,087` views), `QOF5hCV7lvE` (NBC New York, June 9, 2020, first `15:00` sampled, `39,398` views — `505.1×` view asymmetry vs anchor) + 5 Rank-2 YouTube thumbnails  
**Playable Essay Film Cut:** [`essay_cut_floyd_2020.mp4`](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/essay_cut_floyd_2020.mp4) (`1280x720`, `30fps`, real June 2020 Brooklyn Bridge street audio)  
**SCION Schema v2.0 Data:** [`scion_v2.json`](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/scion_v2.json)

## Farocki Seam & Corpus Conservation Summary
- **100% Corpus Conservation Identity:** `174` canonical slots = `56` verified protest signs + `118` explicit tombstones (`2` biometric quarantine purged, `45` broadcast chyrons/overlays, `39` civic bridge/street infrastructure, `4` pure flags/banners without text, `28` occluded/motion-blur).
- **Anchor Walk (`8y9osVz-_QI`, 78 views) Verified Signs:** `35` (plus `21` across sibling/broadcast feeds & thumbnails = `56` total).
- **Street-Only 'Ghost Signs' (Erased from NBC NY Broadcast & Thumbnails):** `94.3%` (`33/35`) of signs carried across the bridge in the 78-view June 21 citizen walk never appeared in broadcast edits or platform thumbnails (`78.6%` across the full 5-feed corpus).
- **Handmade Punctum Signs:** `42` (`75.0%`) | **Bilingual / Chinese-Script Signs:** `0` (`0.0%`).
- **Date-Locked Cross-Camera Triangulation:** `8` verified pairs (`3` same-date `CONFIRMED_PHYSICAL_INSTANCE`, `5` cross-date `SHARED_SLOGAN_OR_TEMPLATE` / `CONFIRMED_PRINTED_TEMPLATE`). Strict calendar date-lock enforced across June 1, June 4, June 9, and June 21, 2020.
- **Azoulay Civil-Contract Biometric Audit:** `0` live bystander face leakage; `100%` exterior polygon zeroing to archival slate `(23, 18, 16)`; `2` biometric-quarantined detections purged from disk; `12` border bystander faces excised.

## Pipeline Stress-Test Metrics (Same-Place Brooklyn Bridge Baseline)
- **Frames Sampled:** `681` (incl. 5 `maxresdefault` thumbnails)
- **GroundingDINO-Tiny Raw Detections:** `1485` (`399.1s` on Apple MPS)
- **SAM-ViT-Base Success vs Fallback:** `99.43%` success (`1/174` box fallbacks, `136.7s` on MPS)
- **CLIP-ViT-B/16 + SIFT/RANSAC Runtime:** `23.2s` | **Total Salvage Runtime:** `559.3s`
- **Observed Failure Modes:**
  - Aerial Broadcast Resolution Collapse (NBC NY QOF5hCV7lvE): 15 minutes of Chopper 4 helicopter footage rendered 100% of individual handheld signs illegible; 20/24 detections were 'Chopper 4 Over New York City Protests' lower-third chyrons, leaving only 1 roadway-spanning 'SAY THEIR NAMES' banner (SC20_0157) while the YouTube thumbnail used street-level cardboard close-ups (SC20_0003, SC20_0004).
  - Persistent Broadcast Watermark Bug (Bloomberg QuickTake cksoCaodVOE): The circular 'Q/T' corner watermark triggered 23 false-positive placard detections (BROADCAST_CHYRON_FRAMING_OVERLAY), including 1 translucent face overlap (SC20_0107) quarantined under Azoulay Civil Contract.
  - Brooklyn Bridge Infrastructure False Positives: Highway overhead signs (FDR Dr, Centre St, Chambers St, Park Row), 'NO LOCKS YES LOX' pedestrian notices, Roebling bronze plaques, and steel trusses triggered 39 CIVIC_INFRASTRUCTURE_NON_PROTEST_SIGN tombstones.
  - Printed 2D Memorial Portrait vs Live Bystander Disambiguation: Haar cascade flagged 2 printed 2D memorial posters of Ahmaud Arbery and George Floyd (SC20_0124, SC20_0127 in Sm0LT2IhDTc) as faces; visual + locator audit confirmed 0 live bystanders while correctly quarantining live-bystander fallback SC20_0144 (4414k6Krd8w).
  - Multi-Date Calendar Lock Required: June 1, June 4, June 9, and June 21, 2020 feeds share recurring slogans ('BLACK LIVES MATTER', 'I CAN'T BREATHE', 'JUSTICE FOR GEORGE FLOYD', 'SAY THEIR NAMES'); strict date-lock prevented cross-date false CONFIRMED_PHYSICAL_INSTANCE claims.

## Chronological Sign Timeline in Primary Anchor Walk `8y9osVz-_QI` (June 21, 2020, `00:00` → `38:49`)

| Peak | `s_route` | Card | Verbatim Text | Substrate | Zone | Held Up In Feed? |
| :---: | :---: | :--- | :--- | :--- | :---: | :--- |
| `03:12` | `0.082` | [SC20_0011](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0011.webp) | WE ARE / BLACK / EXCELLENCE | preprinted coalition stock | Z5 | **Ghost Sign (Street Only)** |
| `04:00` | `0.103` | [SC20_0012](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0012.webp) | NO JUSTICE / NO P[EA]CE | corrugated cardboard | Z4 | **Ghost Sign (Street Only)** |
| `04:00` | `0.103` | [SC20_0014](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0014.webp) | [NO JU]STICE / [Peace Symbol] | foamcore posterboard | Z7 | **Ghost Sign (Street Only)** |
| `04:12` | `0.108` | [SC20_0015](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0015.webp) | NO JUSTICE / NO PEACE | corrugated cardboard | Z5 | **Ghost Sign (Street Only)** |
| `04:36` | `0.118` | [SC20_0016](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0016.webp) | NO JUSTICE / NO PEACE | corrugated cardboard | Z4 | **Ghost Sign (Street Only)** |
| `05:00` | `0.129` | [SC20_0017](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0017.webp) | I AM / BLACK / HISTORY / BLACK LIVES MATTER | preprinted coalition stock | Z6 | **Ghost Sign (Street Only)** |
| `05:00` | `0.129` | [SC20_0018](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0018.webp) | I AM BLACK HISTORY / BLACK LIVES MATTER | preprinted coalition stock | Z8 | **Ghost Sign (Street Only)** |
| `05:12` | `0.134` | [SC20_0019](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0019.webp) | WE ARE / 1 CHECK / UNTIL... / JUSTICE / IS / SERVED! | foamcore posterboard | Z6 | **Ghost Sign (Street Only)** |
| `07:12` | `0.185` | [SC20_0023](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0023.webp) | NO [JU]STICE / N[O PEA]CE | corrugated cardboard | Z3 | **Ghost Sign (Street Only)** |
| `08:48` | `0.227` | [SC20_0026](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0026.webp) | [NO JUSTI]CE / [NO PEA]CE | corrugated cardboard | Z5 | **Ghost Sign (Street Only)** |
| `08:48` | `0.227` | [SC20_0027](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0027.webp) | DEFUND / NYPD | foamcore posterboard | Z3 | **Ghost Sign (Street Only)** |
| `09:00` | `0.232` | [SC20_0028](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0028.webp) | NO JUSTICE / NO PEACE | corrugated cardboard | Z4 | **Ghost Sign (Street Only)** |
| `10:00` | `0.258` | [SC20_0030](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0030.webp) | NO JUSTICE / NO PEACE | corrugated cardboard | Z4 | **Ghost Sign (Street Only)** |
| `12:36` | `0.325` | [SC20_0033](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0033.webp) | Register / to / VOTE / here | foamcore posterboard | Z3 | **Ghost Sign (Street Only)** |
| `15:48` | `0.407` | [SC20_0036](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0036.webp) | BLACK / LIVES / MATTER | corrugated cardboard | Z6 | Broadcast / Thumb Survivor |
| `16:00` | `0.412` | [SC20_0037](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0037.webp) | NO JUSTICE / N[O PEAC]E | corrugated cardboard | Z2 | **Ghost Sign (Street Only)** |
| `16:12` | `0.417` | [SC20_0038](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0038.webp) | I CAN'T / BREATHE | foamcore posterboard | Z4 | **Ghost Sign (Street Only)** |
| `16:36` | `0.428` | [SC20_0040](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0040.webp) | STOP / [VIOLENC]E | foamcore posterboard | Z5 | **Ghost Sign (Street Only)** |
| `16:36` | `0.428` | [SC20_0041](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0041.webp) | BLA[CK LIVES MATTER] | foamcore posterboard | Z4 | **Ghost Sign (Street Only)** |
| `17:00` | `0.438` | [SC20_0042](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0042.webp) | DEFUND THE / POLICE | foamcore posterboard | Z2 | **Ghost Sign (Street Only)** |
| `17:24` | `0.448` | [SC20_0044](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0044.webp) | BL[ACK] / LIV[ES] / MA[TTER] | hand torn cardboard | Z2 | **Ghost Sign (Street Only)** |
| `18:12` | `0.469` | [SC20_0045](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0045.webp) | ACAB. / #DEFUND THE / POLICE / KEEP OUR POWER ON. | foamcore posterboard | Z3 | **Ghost Sign (Street Only)** |
| `21:36` | `0.556` | [SC20_0051](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0051.webp) | I CAN'T / BREATHE | foamcore posterboard | Z6 | **Ghost Sign (Street Only)** |
| `26:24` | `0.680` | [SC20_0058](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0058.webp) | [Raised Fist] / B.L.M. | foamcore posterboard | Z6 | **Ghost Sign (Street Only)** |
| `26:36` | `0.685` | [SC20_0059](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0059.webp) | [Raised Fist] / B.L.M. | foamcore posterboard | Z5 | **Ghost Sign (Street Only)** |
| `27:24` | `0.706` | [SC20_0060](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0060.webp) | BLACK LIVES / MATTER | cloth or vinyl banner | Z4 | **Ghost Sign (Street Only)** |
| `27:48` | `0.716` | [SC20_0064](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0064.webp) | No Justice! / NO Peace! / Dis[arm] [Po]lice! / Ref[orm] [?]! | foamcore posterboard | Z10 | **Ghost Sign (Street Only)** |
| `28:24` | `0.732` | [SC20_0065](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0065.webp) | DEFUND THE / POLICE | foamcore posterboard | Z3 | **Ghost Sign (Street Only)** |
| `29:24` | `0.757` | [SC20_0066](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0066.webp) | BLACK LI[VES] / [MATTER] | foamcore posterboard | Z7 | **Ghost Sign (Street Only)** |
| `29:36` | `0.763` | [SC20_0067](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0067.webp) | BLACK [LIVES MATTER] | foamcore posterboard | Z6 | **Ghost Sign (Street Only)** |
| `34:36` | `0.891` | [SC20_0071](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0071.webp) | WE ARE / BLACK / EXCELLENCE | preprinted coalition stock | Z6 | **Ghost Sign (Street Only)** |
| `35:36` | `0.917` | [SC20_0072](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0072.webp) | GET / OFF / OUR / [NECKS] | corrugated cardboard | Z4 | **Ghost Sign (Street Only)** |
| `38:12` | `0.984` | [SC20_0074](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0074.webp) | BLACK / LIVES [Fist] / MATTER | foamcore posterboard | Z4 | **Ghost Sign (Street Only)** |
| `38:12` | `0.984` | [SC20_0075](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0075.webp) | [NO] JUSTICE NO PEACE | foamcore posterboard | Z5 | **Ghost Sign (Street Only)** |
| `38:24` | `0.989` | [SC20_0076](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0076.webp) | JUSTICE / FOR / GEORGE / FLOYD | preprinted coalition stock | Z10 | Broadcast / Thumb Survivor |

## Sibling Feeds, NBC NY Broadcast & Rank-2 Thumbnails (`21` Cards)

| Feed (Date) | Peak / Thumb | `s_route` | Card | Verbatim Text | Substrate | Zone |
| :--- | :---: | :---: | :--- | :--- | :--- | :---: |
| `8y9osVz-_QI` (2020-06-21) | `THUMB` | `0.500` | [SC20_0001](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0001.webp) | [?]certain / that IGNOR[ANCE] / POWER / [m]ost / [en]emy / [c]an have | corrugated cardboard | Z9 |
| `8y9osVz-_QI` (2020-06-21) | `THUMB` | `0.500` | [SC20_0002](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0002.webp) | PROTESTS = DEMANDS / BLACK LIVES MATTER / DEMANDS = CHANGE | foamcore posterboard | Z4 |
| `QOF5hCV7lvE` (2020-06-09) | `THUMB` | `0.500` | [SC20_0003](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0003.webp) | BLACK LIVES / MATTER | corrugated cardboard | Z5 |
| `QOF5hCV7lvE` (2020-06-09) | `THUMB` | `0.500` | [SC20_0004](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0004.webp) | NYPD / GODDAM / 'FOR GODS SAKES JOIN ME' / -NINA SIMONE | corrugated cardboard | Z6 |
| `Sm0LT2IhDTc` (2020-06-04) | `THUMB` | `0.500` | [SC20_0006](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0006.webp) | NOT / ONE / MORE | foamcore posterboard | Z2 |
| `cksoCaodVOE` (2020-06-04) | `THUMB` | `0.500` | [SC20_0007](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0007.webp) | SAY THEIR NAMES / [3-column martyr roll call] / AND EVERYONE ELSE WHO HAS SUFFERED AT THE HANDS OF SYSTEMIC LAW ENFORCEMENT / [BLACK] LIVES MATTER | preprinted coalition stock | Z6 |
| `cksoCaodVOE` (2020-06-04) | `05:48` | `0.170` | [SC20_0082](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0082.webp) | JUSTICE FOR / [GEO]RGE FLOYD | foamcore posterboard | Z7 |
| `cksoCaodVOE` (2020-06-04) | `09:12` | `0.270` | [SC20_0086](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0086.webp) | JUSTICE FOR / GEORGE FLOYD | foamcore posterboard | Z9 |
| `Sm0LT2IhDTc` (2020-06-04) | `00:20` | `0.884` | [SC20_0115](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0115.webp) | [BLACK] LIVES [MATTER] | hand torn cardboard | Z5 |
| `Sm0LT2IhDTc` (2020-06-04) | `00:32` | `0.899` | [SC20_0118](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0118.webp) | This time it's [?] / You had enough time / your decision · Change will come | foamcore posterboard | Z9 |
| `Sm0LT2IhDTc` (2020-06-04) | `00:40` | `0.908` | [SC20_0120](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0120.webp) | NOT / ONE / MORE | foamcore posterboard | Z4 |
| `Sm0LT2IhDTc` (2020-06-04) | `00:58` | `0.930` | [SC20_0123](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0123.webp) | AHMAUD AR[BERY] / WE ALL BLEED THE SAME COLOR | preprinted coalition stock | Z8 |
| `Sm0LT2IhDTc` (2020-06-04) | `01:00` | `0.933` | [SC20_0124](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0124.webp) | SAY HIS NAME / NO JUSTICE / BLACK LIVES MATTER / NO PEACE / AHMAUD ARBERY / GEORGE FLOYD / WE ALL BLEED THE SAME COLOR / I CAN'T BREATHE | foamcore posterboard | Z3 |
| `Sm0LT2IhDTc` (2020-06-04) | `01:00` | `0.933` | [SC20_0125](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0125.webp) | I CAN'T BREATHE (x5) | preprinted coalition stock | Z4 |
| `Sm0LT2IhDTc` (2020-06-04) | `01:02` | `0.935` | [SC20_0126](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0126.webp) | I CAN'T BREATHE (x5) | preprinted coalition stock | Z3 |
| `Sm0LT2IhDTc` (2020-06-04) | `01:02` | `0.935` | [SC20_0127](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0127.webp) | [George Floyd Memorial Portrait] | preprinted coalition stock | Z3 |
| `Sm0LT2IhDTc` (2020-06-04) | `01:04` | `0.938` | [SC20_0128](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0128.webp) | BLACK / LIVES / MATTER | preprinted coalition stock | Z9 |
| `4414k6Krd8w` (2020-06-01) | `03:18` | `0.256` | [SC20_0139](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0139.webp) | NLG NYC / SAVE THESE IN CASE OF ARREST / LEGAL AID NYC / 212-679-6018 | corrugated cardboard | Z6 |
| `4414k6Krd8w` (2020-06-01) | `04:42` | `0.364` | [SC20_0141](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0141.webp) | Protect Our People / #Black Lives Matter! | foamcore posterboard | Z9 |
| `4414k6Krd8w` (2020-06-01) | `10:12` | `0.791` | [SC20_0145](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0145.webp) | I [CAN'T] / BREATHE! | corrugated cardboard | Z6 |
| `QOF5hCV7lvE` (2020-06-09) | `05:54` | `0.393` | [SC20_0157](file:///Users/gaia/what%20held%20up/runs/2020_06_brooklyn_bridge_floyd/cards/SC20_0157.webp) | SAY THEIR NAMES | cloth or vinyl banner | Z3 |

## Date-Locked Cross-Camera Pairs (`mnemosyne_homography_pairs`)

| Pair ID | Cards | Dates | Classification | SIFT Inliers | Forensic Evidence |
| :--- | :--- | :---: | :--- | :---: | :--- |
| `PAIR20_001` | `SC20_0006` ↔ `SC20_0120` | `2020-06-04` / `2020-06-04` | `CONFIRMED_PHYSICAL_INSTANCE` | `64` | SAME-DATE STREET-TO-THUMBNAIL EXACT MATCH (2020-06-04, Sm0LT2IhDTc thumbnail vs 00:40): Identical white-on-black bordered 'NOT ONE MORE' placard taped at Manhattan Living Memorial Grove exit. |
| `PAIR20_002` | `SC20_0082` ↔ `SC20_0086` | `2020-06-04` / `2020-06-04` | `CONFIRMED_PHYSICAL_INSTANCE` | `7` | SAME-DATE PHYSICAL BANNER CONTINUITY (2020-06-04, cksoCaodVOE 05:48 vs 09:12): Identical yellow-highlighted hand-lettered 'JUSTICE FOR GEORGE FLOYD' banner advancing across Brooklyn Bridge roadway. |
| `PAIR20_003` | `SC20_0017` ↔ `SC20_0018` | `2020-06-21` / `2020-06-21` | `CONFIRMED_PHYSICAL_INSTANCE` | `48` | SAME-DATE MULTI-ANGLE MATCH (2020-06-21, 8y9osVz-_QI 05:00): Identical Pan-African 'I AM BLACK HISTORY / BLACK LIVES MATTER' poster with red-gold-green Africa silhouette. |
| `PAIR20_004` | `SC20_0076` ↔ `SC20_0086` | `2020-06-21` / `2020-06-04` | `SHARED_SLOGAN_OR_TEMPLATE` | `8` | CROSS-DATE SHARED SLOGAN (2020-06-21 8y9osVz-_QI vs 2020-06-04 cksoCaodVOE): 'JUSTICE FOR GEORGE FLOYD' recurring across distinct June 2020 Brooklyn Bridge crossings — date-locked as SHARED_SLOGAN_OR_TEMPLATE. |
| `PAIR20_005` | `SC20_0036` ↔ `SC20_0003` | `2020-06-21` / `2020-06-09` | `SHARED_SLOGAN_OR_TEMPLATE` | `11` | CROSS-DATE SHARED SUBSTRATE & SLOGAN (2020-06-21 8y9osVz-_QI vs 2020-06-09 QOF5hCV7lvE thumbnail): Flattened corrugated cardboard with bold black marker 'BLACK LIVES MATTER' — date-locked as SHARED_SLOGAN_OR_TEMPLATE. |
| `PAIR20_006` | `SC20_0051` ↔ `SC20_0126` | `2020-06-21` / `2020-06-04` | `SHARED_SLOGAN_OR_TEMPLATE` | `8` | CROSS-DATE SHARED SLOGAN (2020-06-21 8y9osVz-_QI vs 2020-06-04 Sm0LT2IhDTc): 'I CAN'T BREATHE' recurring from handmade hollow block letters to stacked 5-line black-and-white memorial stencil — date-locked as SHARED_SLOGAN_OR_TEMPLATE. |
| `PAIR20_007` | `SC20_0007` ↔ `SC20_0157` | `2020-06-04` / `2020-06-09` | `SHARED_SLOGAN_OR_TEMPLATE` | `3` | CROSS-DATE SHARED SLOGAN (2020-06-04 cksoCaodVOE thumbnail vs 2020-06-09 QOF5hCV7lvE Chopper 4 aerial): 'SAY THEIR NAMES' scaling from handheld 3-column roll-call poster to roadway-spanning aerial-legible bridge banner — date-locked as SHARED_SLOGAN_OR_TEMPLATE. |
| `PAIR20_008` | `SC20_0038` ↔ `SC20_0145` | `2020-06-21` / `2020-06-01` | `SHARED_SLOGAN_OR_TEMPLATE` | `2` | CROSS-DATE SHARED SLOGAN (2020-06-21 8y9osVz-_QI vs 2020-06-01 4414k6Krd8w): Handmade 'I CAN'T BREATHE' placards spanning 20 days of June 2020 Brooklyn Bridge marches — date-locked as SHARED_SLOGAN_OR_TEMPLATE. |
