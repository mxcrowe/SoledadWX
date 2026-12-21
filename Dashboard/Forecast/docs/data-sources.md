# Free forecast data for Mt Soledad — as checked

Probed by Fathom on 2026-12-20 for 32.8192 N, 117.2406 W. Every source below answered at no cost and with no key. "Checked" means a real request returned real data for our spot; anything else is marked.

| Source | What it gives | Checked | Notes |
|---|---|---|---|
| **NWS API** (`api.weather.gov`) | Point forecast (7-day periods), hourly forecast, the raw gridpoint fields, and the San Diego Area Forecast Discussion (AFD) text | ✅ points, forecast, AFD | Our grid cell comes from `/points/{lat},{lon}`. The AFD is forecaster reasoning in plain text, ideal context for an agent. The baseline to beat. |
| **Open-Meteo forecast API** | Many models at our point, hourly, in one call: ECMWF IFS 0.25°, GFS, NBM (National Blend), GEM (Canada), ICON (Germany), and more | ✅ all six requested returned 48/48 hours | `ncep_hrrr_conus` returned values identical to GFS: probably a fallback, not real HRRR. Treat as suspect until checked. |
| **Open-Meteo Historical Forecast API** | Archived model forecasts for past dates | ✅ GFS back to 2018 (2016 empty) | Lets the scoreboard start with years of history instead of from zero. Depth varies by model. |
| **Open-Meteo Previous Runs API** | What a model said 1, 2, 3… days before a given hour | ✅ | Gives skill by lead time directly. |
| **Open-Meteo Ensemble API** | Ensemble members (e.g. ECMWF 51 members) | ✅ | Gives honest uncertainty: spread, rain probability. |
| **Open-Meteo Seasonal API** | Weeks-to-months outlook | ✅ 45 days requested | The long-range question. Skill at this range is low; score it before trusting it. |
| **ECMWF Open Data** (`data.ecmwf.int`) | The European model's open GRIB files | ✅ index page | Raw GRIB, needs decoding. Open-Meteo already serves it as JSON, so we use it directly only if needed. |
| **NOAA RRFS** (AWS `noaa-rrfs-pds`) | The new Rapid Refresh Forecast System, convection-allowing, successor to HRRR | ✅ bucket lists | Raw GRIB2 on AWS Open Data. The way to get real high-resolution short-range data if Open-Meteo's HRRR is a fallback. |
| **NOAA NBM** (AWS `noaa-nbm-grib2-pds`) | National Blend of Models, including probabilistic fields | ✅ bucket lists | Also through Open-Meteo as `ncep_nbm_conus`. |
| **NOAA CPC outlooks** | 6–10 day and 8–14 day temperature and precipitation outlooks, monthly and seasonal | ✅ page loads | Probabilities by region (above, near, below normal). Good for a long-range line on the page. |

## Tonight's sample (20 Dec, a first glance)

All six models put the next two nights' low near **42 °F** (39.4–43.8), as does NWS. Fathom's hilltop call was **46–49 °F**. The scoring on Tuesday will show whether the hill really sits above the cold pooling the grid models can't resolve.
