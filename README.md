# cheez-gods

**Country Hadal EEZ and Global Ocean Depth Statistics**

cheez-gods is a menu-driven command line Python program that calculates ocean depth statistics within Exclusive Economic Zones (EEZs). Users choose to filter by territory or sovereign nation, pick any number of countries (or all), and set a depth threshold for the "area under threshold" calculation. Results include each EEZ's maximum depth, area-weighted average depth, area deeper than the threshold, EEZ area, percent of the EEZ below the threshold, and deep sea area per capita. Results can be exported as a CSV and/or shapefile and viewed as plots.

## Quick start

Run `cg_main.py` and choose an option from the menu.

- **View existing results:** the repository includes results for every EEZ by territory deeper than 6000 m (`data/output/ALL_EEZS_BY_TERRITORY.csv`). Choose "Plot global hadal data" to make plots from it. No downloads needed.
- **Calculate your own:** to try other countries or depth thresholds, you must download the GEBCO and EEZ data yourself (below).

See [DEPENDENCIES.md](DEPENDENCIES.md) for the Python packages to install.

## Data to download

Place the files in a `data/` folder (not included in the repository because of size).

**Global ocean depth (GEBCO)**
1. Go to https://www.gebco.net/data-products/gridded-bathymetry-data#global
2. Choose **GEBCO_2026 Grid (sub-ice topo/bathy)**, Data GeoTiff.
3. This is a huge download and might fail several times or take hours.
4. Unzip it, then run `raster_prep.py` to combine the tiles into one GeoTIFF.
5. Save it as `data/gebco_2026_sub_ice_topo_geotiff/gebco_merged.tif`.

**Exclusive Economic Zones (Marine Regions)**
1. Go to https://marineregions.org/downloads.php
2. Download the World EEZ v12 shapefile.
3. Save it as `data/World_EEZ/eez_v12.shp` (with its companion files).

**Population data (PRB)**
1. Go to https://wpds.prb.org/2026
2. Save the CSV as `data/wpds_census_2026/prb-wpds-2026-flat-en.csv`.

## Methods

- Only the 200 nautical mile EEZ polygons are used. Overlapping claims and joint regimes are excluded.
- Only ocean cells (below sea level) inside each EEZ are counted.
- **Average depth is area-weighted.** GEBCO cells are equal in degrees but shrink toward the poles, so each cell is weighted by its real ground area instead of counting every cell equally.
- **Area under threshold** is found by turning cells deeper than the threshold into polygons, clipping them to the EEZ boundary, and measuring the result geodesically (WGS84 ellipsoid).

## Citation

Perks, S. (2026). *cheez-gods: Country Hadal EEZ and Global Ocean Depth Statistics* [Computer software]. https://github.com/sean-perks/cheez-gods

If you use the code or results, please also cite the source data:

- GEBCO Bathymetric Compilation Group 2026 (2026). The GEBCO_2026 Grid - a continuous terrain model for oceans and land at 15 arc-second intervals. doi:10.5285/4f68d5c7-45eb-f999-e063-7086abc036fa
- Flanders Marine Institute (2023). Maritime Boundaries Geodatabase: Maritime Boundaries and Exclusive Economic Zones (200NM), version 12. Available online at https://www.marineregions.org/. https://doi.org/10.14284/632
- Kaneda, T., Patierno, K., and Arora, S. (2026). *2026 World Population Data Sheet*. Washington, DC: Population Reference Bureau. https://wpds.prb.org/2026

## License

Code is released under the [MIT License](LICENSE). Results (CSV and shapefiles) are released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Free to use, share, and adapt with attribution.
