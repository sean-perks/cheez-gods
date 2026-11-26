from rasterio.merge import merge
import rasterio
import os
from osgeo import gdal

# The purpose of this script is to merge all of GEBCO's .tif files into one global .tif.
# The data from is downloaded in multiple parts. I want them combined for global analysis.


gebco_fold = r"data/gebco_2026_sub_ice_topo_geotiff"
files = sorted([os.path.join(gebco_fold, p) for p in os.listdir(gebco_fold) if p.endswith(".tif")])

## Below is mostly LLM generated

# By default, GDAL's Python bindings silently return None when something
# fails (bad path, unreadable file, etc.), which leads to confusing errors
# later. This makes GDAL raise a normal Python exception immediately instead.
gdal.UseExceptions()

# GDAL keeps recently used raster blocks in RAM so it doesn't re-read them
# from disk. This sets that cache to 2 GB (2 * 1024^3 bytes).
# Assumes 15.8 GB usable RAM, 2gb is safe and speeds up the read/compress/write cycle.
# Without it, GDAL uses a small default (~5% of RAM).
gdal.SetCacheMax(2 * 1024**3)  # 2 GB block cache, plenty


# Build a VRT (Virtual Raster). This writes a small XML file, gebco.vrt,
# that just *describes* how the tiles fit together on one big grid, using
# each tile's georeferencing. No pixel data is copied or loaded, so this
# step is nearly instant and uses almost no memory. The returned object
# behaves like one big raster covering the whole globe.
vrt = gdal.BuildVRT("gebco.vrt", files)

# Translate = read from a source raster and write a new one. Here the source
# is the VRT, so GDAL pulls pixels from the individual tiles as needed and
# writes them into a single GeoTIFF, one block at a time. That streaming
# behavior is why memory stays low even though the output is ~7.5 GB
# uncompressed.
gdal.Translate(
    "gebco_merged.tif",   # output file
    vrt,                  # input: the virtual mosaic built above
    creationOptions=[
        # Compress the data with DEFLATE (zlib, lossless). Without this the
        # file would be the full ~7.5 GB; with it, a few GB.
        "COMPRESS=DEFLATE",

        # Predictor 2 stores each pixel as the *difference* from its left
        # neighbor before compressing. Elevation changes smoothly, so the
        # differences are small and repetitive, and compress much better.
        # Lossless, and you get exact values back when reading.
        "PREDICTOR=2",       # helps a lot on smooth elevation data

        # Store the image as square tiles (default 256x256) rather than long
        # horizontal strips. Makes reading a small region fast, because
        # software only has to decompress the tiles it needs, not whole rows
        # spanning the globe.
        "TILED=YES",

        # Standard TIFF files cap out at 4 GB. BigTIFF uses 64-bit offsets
        # so the file can be larger. Required here in case the output
        # exceeds 4 GB (and a safeguard, since compressed size is hard to
        # predict in advance).
        "BIGTIFF=YES",

        # Compress blocks in parallel using all CPU cores. DEFLATE is the
        # slow part of this job, so this cuts runtime noticeably.
        "NUM_THREADS=ALL_CPUS",
    ],
    # Prints a 0-100% progress bar to the terminal while it runs. Useful
    # because this can take several minutes. (The "_nocb" variant is the
    # version that works without needing extra callback data.)
    callback=gdal.TermProgress_nocb,
)

# GDAL closes and finalizes datasets when the Python object is deleted.
# Setting vrt to None releases the VRT handle so everything is cleanly
# flushed and closed. Note: gebco_merged.tif is already finished when
# Translate returns; this just tidies up the VRT.
vrt = None