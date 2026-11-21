import rasterio
from rasterstats import zonal_stats
import geopandas as gpd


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
    gebco_filepath = r""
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


    asd
    stats = zonal_stats(
        eez_gdf,
        gebco_filepath,
        stats=["count", "min", "max", "mean", "median", "std"],
        nodata=-9999,
        all_touched=False
    )

    stats_df = gpd.GeoDataFrame(stats)

    eez_gdf = eez_gdf.join(stats_df)
