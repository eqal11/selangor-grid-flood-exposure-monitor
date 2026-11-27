# Data quality report

Generated 2026-11-27T09:49:39.164918+00:00 from real geofabrik OSM data.

| Measure | Count |
|---|---:|
| raw | 7440 |
| invalid fixed | 0 |
| identity duplicates removed | 0 |
| exact geometry duplicates removed | 0 |
| clean | 7440 |
| outside removed | 0 |
| substations | 1454 |
| lines | 512 |
| towers | 5474 |
| rivers | 4217 |
| source | geofabrik |
| unassigned substations | 6 |
| missing substation name | 1033 |
| missing substation voltage | 1327 |
| missing substation operator | 704 |

| District | Substations | Missing name | Missing/invalid voltage | Missing operator |
|---|---:|---:|---:|---:|
| Gombak | 65 | 40 | 60 | 24 |
| Hulu Langat | 235 | 161 | 223 | 103 |
| Hulu Selangor | 48 | 41 | 39 | 22 |
| Klang | 159 | 134 | 145 | 122 |
| Kuala Langat | 45 | 34 | 36 | 26 |
| Kuala Selangor | 167 | 128 | 164 | 0 |
| Petaling | 620 | 410 | 556 | 357 |
| Sabak Bernam | 4 | 4 | 4 | 1 |
| Sepang | 105 | 76 | 94 | 46 |
| Unassigned | 6 | 5 | 6 | 3 |

Invalid geometries are repaired using GEOS make_valid. Stable OSM IDs and exact normalised geometries are deduplicated. Nearby but different assets are retained: proximity is not proof of duplication. Original footprints and OSM IDs are preserved. Unnamed assets display their OSM ID; operator is never assumed to be TNB. Clipped district boundaries can leave boundary gaps; Unassigned is an explicit category. OSM mapping density is not ground-truth inventory completeness.
