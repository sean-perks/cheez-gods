from ColorTools import *
import matplotlib.pyplot as plt
import rasterio
import rasterio.mask
from input_validation import *
import geopandas as gpd
from shapely.geometry import Point, shape
import numpy as np
import os
from rasterio.features import shapes
from shapely.geometry.polygon import orient

class GisTools:

    @staticmethod
    def buffer_gdf(gdf, distance):
        gdf["geometry"] = gdf.geometry.buffer(distance)
        return gdf

    @staticmethod
    def many_x_y_to_gdf(list_xy, crs):
        points = []
        for t in list_xy:
            point = Point(t[0], t[1])
            points.append(point)
        gdf = gpd.GeoDataFrame(
            geometry=points,
            crs=crs
        )
        return gdf

    @staticmethod
    def x_y_to_gdf(x, y, crs):
        point = Point(x, y)
        gdf = gpd.GeoDataFrame(
            geometry=[point],
            crs=crs
        )
        return gdf

    @staticmethod
    def fast_read_gdb(file_path, layer):
        gdf = gpd.read_file(file_path, layer=layer, engine='pyogrio', use_arrow=True)
        return gdf

    @staticmethod
    def write_shapefile_from_gdf(gdf, file_path=None):
        if file_path is None:
            file_path = ask_open_file_or_folder(file=False)
            file_name = input_string("\nEnter filename (NO FILE EXTENSION NEEDED): ")
            if not file_name.endswith(".shp"):
                file_name += ".shp"
            file_path = os.path.join(file_path, file_name)
        gdf.to_file(file_path, driver='ESRI Shapefile')

    @staticmethod
    def plot_gdf(gdfs, title="GeoDataFrame Plot", colors=None, figsize=(10, 10), alpha=0.5, basemap=None):
        """
        plot a single, or multiple geopandas geodataframes

        Parameters:
        gdfs (list): a list of geodataframes to plot
        title (str): Title of the plot.
        figsize (tuple): Size of the figure (width, height).
        colors (tuple): Color of the geometries as touple. will not throw an error if not the same length as gdfs
        but you will really want it to be the same length of the list of gdf's
        alpha (float): Transparency level of the geometries (0 to 1).
        """
        # Create a plot
        fig, ax = plt.subplots(figsize=figsize)
        bm_count = 0
        if basemap is not None:
            basemaps = []
            if isinstance(basemap, list):
                for p in basemap:
                    bm = gpd.read_file(p)
                    bm = bm.to_crs(gdfs[0].crs)
                    basemaps.append(bm)
                    bm_count += 1
            else:
                bm = gpd.read_file(basemap)
                bm = bm.to_crs(gdfs[0].crs)
                basemaps.append(bm)
                bm_count += 1
            gdfs = basemaps + gdfs

        if colors is None:
            colors = ColorTools.get_random_color_list(len(gdfs) + bm_count)

        for i, gdf in enumerate(gdfs):
            if gdf is not None:
                gdf.plot(ax=ax, color=colors[i % len(colors)], alpha=alpha)

        ax.set_title(title)
        plt.show()

    @classmethod
    def raster_to_gdf_poly(cls, raster, min=None, max=None, dissolve=True,
                           band=1, target_crs=None):
        """Convert raster cells in a value range to polygons.

        The result uses the raster CRS. Pass target_crs if you want it different.
        """
        data, metadata = cls.read_raster(raster, band)
        masked_data = cls.mask_raster_by_range(
            data, min, max, metadata["nodata"]
        )
        mask = ~np.isnan(masked_data)
        if not mask.any():
            return None

        records = [
            {'geometry': shape(geom), 'value': value}
            for geom, value in shapes(masked_data, mask=mask,
                                      transform=metadata["transform"])
        ]

        raster_crs = metadata["crs"]
        if raster_crs is None:
            raise ValueError("Raster has no CRS; polygons cannot be assigned coordinates safely")

        gdf = gpd.GeoDataFrame.from_records(records, crs=raster_crs)
        gdf = gdf.set_geometry("geometry")

        if dissolve:
            gdf = gdf.dissolve(by="value", as_index=False)
        if target_crs is not None:
            gdf = gdf.to_crs(target_crs)
        return gdf


    @staticmethod
    def read_raster(file_path, band=1, clip_gdf=None):
        """Read a raster band, optionally clipping it to a GeoDataFrame.

        Clipping avoids loading the full raster and applies the polygon mask
        to the returned array. The GeoDataFrame is reprojected to the raster CRS.
        """
        with rasterio.open(file_path) as src:
            if clip_gdf is None:
                data = src.read(band)
                transform = src.transform
            else:
                if src.crs is None:
                    raise ValueError("Raster has no CRS")
                if getattr(clip_gdf, "crs", None) is None:
                    raise ValueError("Clipping GeoDataFrame has no CRS")
                if clip_gdf.empty:
                    raise ValueError("Clipping GeoDataFrame is empty")

                clipping_gdf = clip_gdf.to_crs(src.crs)
                data, transform = rasterio.mask.mask(
                    src,
                    clipping_gdf.geometry,
                    crop=True,
                    indexes=band,
                    filled=False,
                    all_touched=False,
                )

                data = np.ma.asarray(data)
                if data.ndim == 3:
                    data = data[0]

            metadata = {
                'driver': src.driver,
                'count': src.count,
                'width': data.shape[-1],
                'height': data.shape[-2],
                'crs': src.crs,
                'transform': transform,
                'nodata': src.nodata,
            }

        return data, metadata

    @staticmethod
    def geodesic_area(geom, geodesic):
        """accurate area calculation for global polygons"""
        if geom is None or geom.is_empty:
            return 0.0
        parts = getattr(geom, "geoms", [geom])
        return sum(abs(geodesic.geometry_area_perimeter(orient(p))[0])
                   for p in parts if p.geom_type == "Polygon")


    @staticmethod
    def row_cell_areas(transform, nrows, radius=6371007.2):
        """
        Calculate the spherical surface area (m2) of ONE cell in EACH row of a
        north-up geographic (lat/long) raster.
        """

        dlon = np.radians(abs(transform.a))

        top = np.radians(
            transform.f + np.arange(nrows) * transform.e
        )
        bottom = np.radians(
            transform.f + (np.arange(nrows) + 1) * transform.e
        )

        # return array, shape (nrows,), units m2 per cell.
        return radius ** 2 * dlon * np.abs(
            np.sin(top) - np.sin(bottom)
        )

    @staticmethod
    def raster_stats_from_masked_array(data, transform):
        """
        Calculate area-weighted raster statistics.

        Parameters:
            data: 2D masked array
            transform: Affine transform from rasterio

        Returns:
            min, max, count, area, weighted_sum, mean
        """

        data = np.ma.asarray(data)
        values = np.asarray(data.data, dtype=np.float64)

        # Exclude masked, NaN, and infinite values
        valid = (
                ~np.ma.getmaskarray(data)
                & np.isfinite(values)
        )

        n = int(valid.sum())

        if n == 0:
            return {
                "min": None,
                "max": None,
                "count": 0,
                "area": 0.0,
                "weighted_sum": 0.0,
                "mean": None
            }

        # Validate north-up raster
        if not np.isclose(transform.b, 0) or not np.isclose(transform.d, 0):
            raise ValueError("Rotated rasters are not supported.")

        # Calculate area for each raster row
        row_areas = GisTools.row_cell_areas(
            transform, data.shape[0]
        )

        # Broadcast row areas across columns
        areas = np.broadcast_to(
            row_areas[:, np.newaxis], data.shape
        )

        # Extract valid cells and their corresponding areas
        depths = values[valid]
        valid_areas = areas[valid]

        # Calculate area-weighted statistics
        total_area = float(valid_areas.sum())
        weighted_sum = float(np.sum(depths * valid_areas))

        return {
            "min": float(depths.min()),
            "max": float(depths.max()),
            "count": n,
            "area": total_area,
            "weighted_sum": weighted_sum,
            "mean": weighted_sum / total_area
        }


    @staticmethod
    def extract_raster_value_at_point(raster_path, latitude, longitude, band=1, point_crs='EPSG:4326'):
        """Return the raster value at a single latitude/longitude point.

        Parameters:
        - raster_path (str): Path to the raster file.
        - latitude (float): Latitude in decimal degrees.
        - longitude (float): Longitude in decimal degrees.
        - band (int): Raster band to sample (default 1).
        - point_crs (str): CRS of the input point. Defaults to WGS84.

        Returns:
        - value: The sampled raster value or None if the point cannot be sampled.
        """
        with rasterio.open(raster_path) as src:
            if src.crs is None:
                raise ValueError("Raster has no CRS")

            point = (longitude, latitude)
            if not src.crs == rasterio.crs.CRS.from_user_input(point_crs):
                x, y = rasterio.warp.transform(point_crs, src.crs, [point[0]], [point[1]])
                point = (x[0], y[0])

            values = list(src.sample([point], indexes=band))
            if not values:
                return None
            sampled = values[0]
            if sampled is None or len(sampled) == 0:
                return None
            return sampled[0]

    @staticmethod
    def mask_raster_by_range(data, min_val, max_val, nodata=None):
        """Return the raster with cells outside the range/nodata masked as NaN."""
        data = np.asarray(data)
        valid = np.isfinite(data)
        if nodata is not None:
            valid &= data != nodata

        if min_val is not None and min_val != "None":
            valid &= data >= min_val
        if max_val is not None and max_val != "None":
            valid &= data <= max_val

        return np.where(valid, data, np.nan).astype(np.float32)

    @classmethod
    def clip_raster_to_polygon(cls, raster_path, shapefile_path, output_path, band=1):
        """Clip a raster to the extent of a polygon shapefile."""
        with rasterio.open(raster_path) as src:
            raster_crs = src.crs
            if raster_crs is None:
                raise ValueError("Raster has no CRS")

            shp = gpd.read_file(shapefile_path)
            if shp.crs is None:
                raise ValueError("Clipping data has no CRS")

            shp = shp.to_crs(raster_crs)
            out_image, out_transform = rasterio.mask.mask(
                src, shp.geometry, crop=True, indexes=band
            )
            out_meta = src.meta.copy()

            out_meta.update({
                "count": 1,
                "height": out_image.shape[1],
                "width": out_image.shape[2],
                "transform": out_transform
            })

        # Write the clipped raster to a new file
        with rasterio.open(output_path, 'w', **out_meta) as dest:
            dest.write(out_image)


if __name__ == "__main__":
    pass