import rasterio
from rasterstats import zonal_stats
import geopandas as gpd


def cheez():
    eez_features = gpd.read_file(r"")

    result = zonal_stats(
        "eez.geojson",
        "gebco_depth.tif",
        stats=["count", "min", "max", "mean", "median", "std"],
    )

    for row, stats in zip(eez_features, result):
        row["properties"].update(stats)

if __name__ == "__main__":
    print("""
                          *
                Welcome to CHEEZ GODS
    Country Hadal EEZ and Global Ocean Depth Statistics
                          *

    """)
