from pyproj import Geod
import rasterio.mask
import numpy as np
from rasterio.features import shapes
from rasterstats import zonal_stats
from shapely.geometry import shape
from shapely.ops import unary_union
import geopandas as gpd
import pandas as pd
from shapely.geometry.polygon import orient
from GisTools import *


DEPTH = 6000

eez_filepath = r"data/World_EEZ_v12_20231025/eez_v12.shp"
gebco_filepath = r"data/gebco_2026_sub_ice_topo_geotiff/gebco_merged.tif"
eez_gdf = gpd.read_file(eez_filepath)


# prep eez poly by filtering to only the 200nm polygons (the eez) and keep relevant columns
def eez_gdf_to_200nm_gdf(gdf):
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

    return eez_200nm


# return geodesic area of a geometry
def geodesic_area(geom, geodesic):
    if geom is None or geom.is_empty:
        return 0.0
    parts = getattr(geom, "geoms", [geom])
    return sum(abs(geodesic.geometry_area_perimeter(orient(p))[0])
               for p in parts if p.geom_type == "Polygon")


def welcome():
    print("""
                              *
                    Welcome to CHEEZ GODS
        Country Hadal EEZ and Global Ocean Depth Statistics
                              *

        """)


if __name__ == "__main__":
    welcome()

    # World EEZ v12 (2023-10-25, 122 MB) from https://marineregions.org/downloads.php
    gdf = eez_gdf_to_200nm_gdf(eez_gdf)

    # merged geotifs (merged using raster_prep.py) from GEBCO_2026 Grid (sub-ice topo/bathy) Data GeoTif zip:
    # https://www.gebco.net/data-products/gridded-bathymetry-data
    gebco_filepath = r"data/gebco_2026_sub_ice_topo_geotiff/gebco_merged.tif"
    # user selected country of interest
    country_list = ["New Zealand"]
    # choose "TERRITORY1" or "SOVERIGN1"
    eez_column = "TERRITORY1"

    # filters gdf on seleced countries
    gdf = gdf[gdf[eez_column].isin(country_list)]
    GisTools.plot_gdf([gdf])
    # 'explodes' multipart polygons into new rows. Not necessarily needed
    gdf = gdf.explode(index_parts=False)
    # use the geodesic from the actual crs for better area accuracy
    geodesic = gdf.crs.get_geod()

    results = []
    with rasterio.open(gebco_filepath) as src:
        # for each country in the filtered gdf
        c = 1
        total = len(gdf)
        for eez_id, eez_geom in zip(gdf[eez_column], gdf.geometry):

            print(f"{eez_id}: {c} of {total}")

            # clip raster to this EEZ's bounding window
            data, transform = rasterio.mask.mask(
                src, [eez_geom], crop=True, indexes=1, filled=False
            )

            stats = zonal_stats(eez_geom, data,
                                affine=transform,
                                nodata=np.nan if data.dtype.kind == "f" else 9999,
                                stats=["min", "max", "count", "mean"])
            print(eez_id, stats)

            deep = (data < -DEPTH) & ~np.ma.getmaskarray(data)
            polys = [shape(g) for g, v in shapes(deep.astype("uint8"),
                                                 mask=deep, transform=transform)]
            deep_poly = unary_union(polys).intersection(eez_geom) if polys else None
            print(type(deep_poly))

            area_under_threshold = geodesic_area(deep_poly, geodesic) if \
                deep_poly is not None and not deep_poly.is_empty else \
                0.0
            eez_area = geodesic_area(eez_geom, geodesic)

            # @fixme this is a mean of means plus it is by raster cell not area so mean is inaccurate
            results.append((eez_id, stats[0]['min'], stats[0]['max'], stats[0]['mean'], area_under_threshold, eez_area))
            c += 1
            print()

    # @fixme make this a dictionary inside the for loop and group by manually/on the fly
    df = pd.DataFrame(results, columns=[eez_column, "min_depth", "max_depth", "mean_depth", "area_under_threshold", "eez_area"])
    by_eez = df.groupby(eez_column, as_index=False).agg({"area_under_threshold": "sum", "eez_area": "sum", "min_depth": "min", "max_depth": "max", "mean_depth": "mean"})
    by_eez["pct_deep"] = 100 * by_eez["area_under_threshold"] / by_eez["eez_area"]

    by_eez.to_csv(r"data/output/terrtest.csv", index=False)
