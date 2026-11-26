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
    gebco_filepath = r"data/gebco_2026_sub_ice_topo_geotiff/gebco_merged.tif"
    eez_gdf = gpd.read_file(eez_filepath)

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

    country_list = ["Ireland", "ScotLand", "United Kingdom", "New Zealand", "Japan"]
    c_gdf = eez_200nm[eez_200nm["TERRITORY1"].isin(country_list)]
    GisTools.plot_gdf([c_gdf])
    print("Reading data...")
    data, meta = GisTools.read_raster(gebco_filepath, clip_gdf=c_gdf)

    NODATA = -99999
    arr = data.astype("float32").filled(np.nan)  # masked cells become NaN
    # or keep the dtype: arr = data.filled(NODATA)

    print("Runnin zonal stats..")
    stats = zonal_stats(
        c_gdf,
        arr,
        affine=meta["transform"],
        nodata=np.nan if arr.dtype.kind == "f" else NODATA,
        stats=["count", "min", "max", "mean"],
        add_stats={"deep_cells": deep_frac_cells},
        all_touched=False,
    )

    stats_df = gpd.GeoDataFrame(stats)

    stats_df.to_csv(r"data/output/test_nz.csv", index=False)

    print("done")

