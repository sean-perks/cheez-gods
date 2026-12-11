from rasterio.merge import merge
import rasterio
import os
from osgeo import gdal
from input_validation import *

# The purpose of this script is to merge all of GEBCO's .tif files into one global .tif.
# The data from is downloaded in multiple parts. I want them combined for global analysis.

print("Select the folder with your unziped GEBCO_2026 Grid (sub-ice topo/bathy) data.")
print("download data from: https://www.gebco.net/data-products/gridded-bathymetry-data#global")
# folder containing the geotiffs to be combined into one
gebco_fold = ask_open_file_or_folder(file=False)

files = sorted([os.path.join(gebco_fold, p) for p in os.listdir(gebco_fold) if p.endswith(".tif")])
out_file = os.path.join(gebco_fold, "gebco_merged.tif")


# this makes GDAL raise a normal Python exception
gdal.UseExceptions()

# GDAL uses a small default (~5% of RAM), this raises the limit
gdal.SetCacheMax(2 * 1024**3)

# virtual raster that describes connections
vrt = gdal.BuildVRT("gebco.vrt", files)

# Translate = read from a source raster and write a new one.
gdal.Translate(
    out_file,   # output file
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
