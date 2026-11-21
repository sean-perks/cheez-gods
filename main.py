import rasterio
from rasterstats import zonal_stats
from rasterio.plot import show

import geopandas as gpd
from GisTools import GisTools
import numpy as np


sources = """
data:
https://download.gebco.net/
https://marineregions.org/downloads.php

methods:
https://www.python-remote-sensing.com/core-raster-fundamentals-stac-mapping/zonal-statistics-and-vector-raster-integration/computing-zonal-statistics-with-rasterstats/
https://pythonhosted.org/rasterstats/

"""
def deep_frac_cells(x):
    # x is a masked array of cell values inside the polygon
    v = x.compressed()
    v = v[v < 0]
    return int((v < -6000).sum())

def cheez():
    pass


if __name__ == "__main__":
    print("""
                          *
                Welcome to CHEEZ GODS
    Country Hadal EEZ and Global Ocean Depth Statistics
                          *

    """)

    eez_filepath = r"data/World_EEZ_v12_20231025/eez_v12.shp"
    gebco_filepath = r"data/GEBCO_21_Nov_2026_d1389aeb1b19/gebco_2026_sub_ice_n-24.0_s-60.0_w150.0_e200.0_geotiff.tif"
    eez_gdf = gpd.read_file(eez_filepath)
    print(eez_gdf.columns)

    eez_200nm = eez_gdf[
        eez_gdf["POL_TYPE"] == "200NM"
        ].copy()

    eez_200nm = eez_200nm[[
        "MRGID_EEZ",
        "GEONAME",
        "TERRITORY1",
        "SOVEREIGN1",
        "ISO_SOV1",
        "AREA_KM2",
        "geometry"
    ]].copy()
    nz = eez_200nm[eez_200nm["SOVEREIGN1"] == "New Zealand"]
    GisTools.plot_gdf([nz])

    src = rasterio.open(gebco_filepath)
    show(src)
    print(src.crs)
    print(nz.crs)
    stats = zonal_stats(
        nz, gebco_filepath,
        stats=["count", "min", "max", "mean", "median", "std"],
        add_stats={"deep_cells": deep_frac_cells},
        nodata=None,
        all_touched=False,
    )
    """
    stats = zonal_stats(
        eez_gdf,
        gebco_filepath,
        stats=["count", "min", "max", "mean", "median", "std"],
        nodata=-9999,
        all_touched=False
    )
    """

    stats_df = gpd.GeoDataFrame(stats)


    nz = nz.join(stats_df)
    print(nz.columns)
    nz = nz.drop('geometry', axis=1)
    nz.to_csv(r"data/output/test_nz.csv", index=False)

    print("done")

