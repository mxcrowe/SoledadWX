# Station site history — Mt Soledad

Dated changes to the station and its surroundings: instruments, mounting, trees, structures. Real climate stations keep this record because a change in exposure can look exactly like a change in the weather. Michael's memory of the site is data that exists nowhere else, so it is written down here as it comes.

Newest at the bottom. Each entry: **date · what changed · what it could affect in the Archive · what the data shows.**

## The instruments

| Period | Station | Notes |
|---|---|---|
| 2009-09-06 → 2018-08-28 | Zephyr (Fine Offset clone), logged by Cumulus | Wind logged in knots (converted to mph on 24 Jul 2026). Humidity calibrated (`calibrate_zephyr_humidity.py`). |
| 2018-09 → 2020-04 | No local logger survives | The same roof's data comes from Weather Underground (KCALAJOL6). |
| 2020-04-19 → | Ambient WS-1002-WiFi | Logged by EasyWeatherIP (MDB) until it died on 2025-08-16; on Ambient's cloud from the same day; live WebSocket from 2026-07-06. |

## The surroundings (as of December 2026)

- **Chimney**, due south of the station; not tall enough to show in the solar record (noon is smooth).
- **Large eucalyptus trees**, due east, in the neighbour's yard. They will shade very early sun; the best suspect for the winter-morning solar dip (below).
- **Pine, south-west of the station**, close, and almost looming over it. Laced out on 10 Dec 2026.
- **Pine, north-east corner of the yard**, very large, taller than the roof and the station. Died; removed on 9 Dec 2026.

## Log

**2026-07-08 · Roof inspection (Michael).** The anemometer cups sit above the solar cell and flicker-shadow it at high sun (the main cause of the midday solar shortfall). The cell is not level: it faces due south, tilted. The lens was cleaned; it was not dirty. *Affects:* solar is relative only, never true absolute GHI; solar in Records carries an asterisk.

**2026-11-16 · Rain gauge blockage.** The gauge caught 0.06 of 0.78 in. *Affects:* rain on 16 Nov; corrected in the Archive with a quality period and neighbour rain (`fix_rain_2026_11_16.py`).

**2026-11-19 · A guy wire broke** on the mast; re-rigging since, with PC-7 epoxy anchors in the roof tile. Two of three wires on by 1 Dec. *Affects:* mast sway can fake rain tips and shake the wind readings. Check the rain record once the third wire is on.

**2026-12-09 · North-east pine removed.** *Could affect:* wind from the NE quarter, which is the Santa Ana direction. The tree stood upwind in exactly that direction and was taller than the station. *Data so far (21 Dec):* no change in NE-quarter wind or its gust factor (1.30 before, 1.29 after), but the offshore days since were gentle (mean 4–5 mph). **The real test is the next strong Santa Ana**: compare its wind and gust factor with past Santa Ana days.

**2026-12-10 · South-west pine laced out** (primary lacing). *Could affect:* solar on winter afternoons, when the low sun passes behind the pine. *Data (21 Dec):* the winter-afternoon shading is unchanged. Clear-day own/clear-sky ratio at sun bearing 225–230° was 0.34 on 9 Dec and 0.33–0.40 on 10–19 Dec. The low winter sun's path crosses the trunk and main limbs. Look again in spring and autumn, when the sun passes higher through the crown.

## Known shading of the solar sensor (from clear days)

- **Winter afternoons, the SW pine:** shading begins near bearing 215° and is deep from 225° to sunset, with the crown about 20–23° above the sensor. Not present in summer, when the sun passes these bearings 40–60° up.
- **Winter mornings, bearing 129–146° (SE), sun 10–25° up:** readings 0.25–0.30 of clear sky from 08:00 to 09:30, recovering by 10:00. The source is unknown; the eucalyptus to the east is the best suspect.
- **High sun, all year:** the anemometer cups (2026-07-08 above).
