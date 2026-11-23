from rasterio.merge import merge
import rasterio

paths = ["tile1.tif", "tile2.tif", "tile3.tif", "tile4.tif"]

srcs = [rasterio.open(path) for path in paths]

try:
    mosaic, transform = merge(
        srcs,
        method="first",
        nodata=srcs[0].nodd ata,
    )

    profile = srcs[0].profile
    profile.update(
        height=mosaic.shape[1],
        width=mosaic.shape[2],
        transform=transform,
        count=1,
        dtype=mosaic.dtype,
        nodata=srcs[0].nodatavals[0],
        tiled=True,
        compress="deflate",
    )

    with rasterio.open("gebco_merged.tif", "w", **profile) as dst:
        dst.write(mosaic)
finally:
    for src in srcs:
        src.close()