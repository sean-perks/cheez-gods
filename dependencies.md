# Dependencies

cheez-gods is a Python command line program. This lists the third-party packages it
imports and how to install them.

## Recommended setup (conda)

GDAL (`osgeo`) and rasterio are much easier to install with conda than with pip,
especially on Windows. Using the `conda-forge` channel avoids most binary problems.

```
conda create -n gis -c conda-forge python=3.11 gdal rasterio geopandas shapely pyproj numpy pandas matplotlib dask python-levenshtein rasterstats
conda activate gis
```

## Third-party packages

| Package | Import name | Used for |
|---|---|---|
| numpy | `numpy` | Array math on raster windows, masked arrays, area weighting |
| pandas | `pandas` | Tables, CSV reading and writing |
| geopandas | `geopandas` | Reading the EEZ shapefile, filtering, exploding multipart polygons, writing shapefiles |
| shapely | `shapely` | Polygon geometry: `shape`, `unary_union`, `orient`, `Point` |
| rasterio | `rasterio` | Reading the GEBCO raster, `rasterio.mask.mask` clipping, `shapes` (raster to polygons), `merge` (joining GEBCO tiles) |
| pyproj | `pyproj` | Geodesic (ellipsoid) polygon areas via `Geod` / `crs.get_geod()` |
| GDAL | `osgeo.gdal` | Raster preparation (`raster_prep.py`) |
| matplotlib | `matplotlib` | Plots and colour maps |
| python-Levenshtein | `Levenshtein` | Spell checking and fuzzy matching of country names |


## Standard library (nothing to install)

`os`, `sys`, `datetime`, `pprint`, `random`, `tkinter`

`tkinter` is used for the folder and file picker dialogs. It ships with Python on
Windows and macOS. On some Linux distributions it needs a separate package
(for example `sudo apt install python3-tk`).

## Local modules (part of this repo)

`GisTools`, `SpellCheck`, `census`, `plot_tools`,
`ColorTools`, `input_validation`

## Data (not installed by pip)

These are too large for the repository. Download them yourself:

- World EEZ v12 shapefile: https://marineregions.org/downloads.php
  Place it in `data/World_EEZ/`.
- GEBCO global bathymetry raster (GeoTIFF): https://www.gebco.net/data-products/gridded-bathymetry-data
  Merge the tiles with `raster_prep.py` and place the result in
  `data/gebco_2026_sub_ice_topo_geotiff/gebco_merged.tif`.

The wpp 2024 census csv is included in the repository, but mayb be found:
- World Population Prospects 2024, (CSV): https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/WPP2024_Demographic_Indicators_Medium.csv.gz
  Place it in `data/wpp_census_2024/`.
