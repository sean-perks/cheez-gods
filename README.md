The purpose of this program is to explore ocean depth statistics for different countries Exclusive Economic Zones (EEZ's)
Use cg_main for a menu driven program with options to export a csv or shapefiles.

MUST DOWNLOAD OWN GEBCO and EEZ DATA if you want to explore different country combinations. 
Or
There is also an option to view results for every EEZ by territory under 6000m. cg_main can still be ran and plots can be made from data/output/ALL_EEZS_BY_TERRITORY.csv.


GLOBAL OCEAN DEPTH
from: https://www.gebco.net/data-products/gridded-bathymetry-data#global
1. choose: GEBCO_2026 Grid (sub-ice topo/bathy)
2. this is a huge download and might fail multiple times/take several hours.
3. unzip the file then run raster_prep to combine all of the files into one geotif.


EEZ
https://marineregions.org/downloads.php


SOURCES
gis data:
https://download.gebco.net/
https://marineregions.org/downloads.php

census data:
https://wpds.prb.org/2026

methods:
https://www.python-remote-sensing.com/core-raster-fundamentals-stac-mapping/zonal-statistics-and-vector-raster-integration/computing-zonal-statistics-with-rasterstats/
https://pythonhosted.org/rasterstats/
