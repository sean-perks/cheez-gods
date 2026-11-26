from pyproj import Geod
import rasterio.mask
import numpy as np
from rasterio.features import shapes
from rasterstats import zonal_stats
from shapely.geometry import shape
from shapely.ops import unary_union
import geopandas as gpd
import pandas as pd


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
    return sum(abs(geodesic.geometry_area_perimeter(p)[0])
               for p in parts if p.geom_type == "Polygon")


if __name__ == "__main__":

    gdf = eez_gdf_to_200nm_gdf(eez_gdf)
    country_list = ["New Zealand", "Japan", "Australia"]
    gdf = gdf[gdf["TERRITORY1"].isin(country_list)]
    gdf = gdf.explode(index_parts=False)
    geodesic = gdf.crs.get_geod()

    results = []
    with rasterio.open(gebco_filepath) as src:
        for eez_id, eez_geom in zip(gdf["TERRITORY1"], gdf.geometry):
            # clip raster to this EEZ's bounding window
            data, transform = rasterio.mask.mask(
                src, [eez_geom], crop=True, indexes=1, filled=False
            )

            stats = zonal_stats(eez_geom, data,
                        affine=transform,
                        nodata=np.nan if data.dtype.kind == "f" else None,
                        stats=["count", "min", "mean", "max"])
            print(eez_id, stats)

            deep = (data < -DEPTH) & ~np.ma.getmaskarray(data)
            polys = [shape(g) for g, v in shapes(deep.astype("uint8"),
                                                 mask=deep, transform=transform)]
            deep_poly = unary_union(polys).intersection(eez_geom) if polys else None

            area_under_threshold = geodesic_area(deep_poly, geodesic) if \
                deep_poly is not None and not deep_poly.is_empty else \
                0.0
            eez_area = geodesic_area(eez_geom, geodesic)

            results.append((eez_id, area_under_threshold, eez_area))

    df = pd.DataFrame(results, columns=["TERRITORY1", "area_under_threshold", "eez_area"])
    by_eez = df.groupby("TERRITORY1", as_index=False)[["area_under_threshold", "eez_area"]].sum()
    by_eez["pct_deep"] = 100 * by_eez["area_under_threshold"] / by_eez["eez_area"]

    df.to_csv(r"data/output/uk_degjep3.csv", index=False)

    