from rasterio.merge import merge
import rasterio
import os
from osgeo import gdal

# The purpose of this script is to merge all of GEBCO's .tif files into one global .tif.
# The data from is downloaded in multiple parts. I want them combined for global analysis.

# folder containing the geotiffs to be combined into one
gebco_fold = r"data/gebco_2026_sub_ice_topo_geotiff"
files = sorted([os.path.join(gebco_fold, p) for p in os.listdir(gebco_fold) if p.endswith(".tif")])



# this makes GDAL raise a normal Python exception
gdal.UseExceptions()

# GDAL uses a small default (~5% of RAM), this raises the limit
gdal.SetCacheMax(2 * 1024**3)

# virtual raster that describes connections
vrt = gdal.BuildVRT("gebco.vrt", files)

# Translate = read from a source raster and write a new one.
gdal.Translate(
    "gebco_merged.tif",   # output file
    vrt,                  # input: the virtual mosaic built above
    creationOptions=[
        # compress the data with DEFLATE (zlib, lossless)
        "COMPRESS=DEFLATE",
        "PREDICTOR=2",
        "TILED=YES",
        "BIGTIFF=YES",
        # Compress blocks in parallel using all CPU cores. DEFLATE is the
        # slow part of this job, so this cuts runtime noticeably.
        "NUM_THREADS=ALL_CPUS",
    ],
    # Prints a 0-100% progress bar to the terminal while it runs.
    callback=gdal.TermProgress_nocb,
)

vrt = None
