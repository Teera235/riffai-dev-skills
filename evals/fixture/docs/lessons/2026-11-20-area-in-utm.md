---
area: geo
tags: [area, crs]
applies_when: computing area or distance from lon/lat geometries
enforced_by: none
---
# Compute area in a projected UTM CRS, never in degrees
**What happened:** plot areas were computed with shapely on EPSG:4326 coordinates and came out as 1e-5 "square degrees".
**Why:** degrees are not a length unit; area must be computed after projecting to the local UTM zone (Bangkok: EPSG:32647).
**Do instead:** reproject with pyproj to EPSG:32647 (or the zone of the plot) before shapely .area; divide m² by 10,000 for hectares.
**Evidence:** fixture lesson.
