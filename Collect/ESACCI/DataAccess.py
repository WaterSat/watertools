# -*- coding: utf-8 -*-
"""Download and clip annual ESA CCI land-cover maps from the CDS."""

import os
import re
import tempfile

import pandas as pd
from osgeo import gdal

import watertools.General.raster_conversions as RC


def DownloadData(Dir, Startdate, Enddate, latlim, lonlim, Waitbar,
                 NcFolder=None):
    """
    Download annual ESA CCI land-cover rasters and clip them to the requested area.

    Startdate and Enddate select inclusive calendar years. Empty dates default to
    the full available period (1992 through the latest published year).
    NcFolder optionally points to a directory containing annual NetCDF files;
    their filenames must include the corresponding four-digit year. In local
    mode, only files found in the selected year range are processed.
    """

    DATASET = "satellite-land-cover"
    LAND_COVER_VARIABLE = "lccs_class"
    LATEST_YEAR = 2025

    start = pd.Timestamp(Startdate) if Startdate else pd.Timestamp("1992-01-01")
    end = pd.Timestamp(Enddate) if Enddate else pd.Timestamp("%d-12-31" % LATEST_YEAR)
    if start > end:
        raise ValueError("Startdate must be earlier than or equal to Enddate.")

    if (len(latlim) != 2 or len(lonlim) != 2 or
            latlim[0] < -90 or latlim[1] > 90 or latlim[0] >= latlim[1] or
            lonlim[0] < -180 or lonlim[1] > 180 or lonlim[0] >= lonlim[1]):
        raise ValueError("latlim and lonlim must be ordered bounds within [-90, 90] and [-180, 180].")

    years = range(start.year, end.year + 1)
    os.makedirs(Dir, exist_ok=True)
    local_files = {}
    if NcFolder is not None:
        if not os.path.isdir(NcFolder):
            raise FileNotFoundError("NetCDF input folder does not exist: %s" % NcFolder)
        for filename in os.listdir(NcFolder):
            path = os.path.join(NcFolder, filename)
            if not os.path.isfile(path) or os.path.splitext(filename)[1].lower() not in (".nc", ".nc4"):
                continue
            matches = re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", filename)
            file_years = set(matches)
            if len(file_years) > 1:
                raise ValueError(
                    "Could not determine a unique year from local NetCDF filename: %s"
                    % filename
                )
            if file_years:
                year = int(file_years.pop())
                if year in local_files:
                    raise ValueError(
                        "More than one local NetCDF file contains year %d." % year
                    )
                local_files[year] = path
        years = [year for year in years if year in local_files]
        if not years:
            raise FileNotFoundError(
                "No local NetCDF files for the requested date range were found in %s."
                % NcFolder
            )

    if Waitbar == 1:
        import watertools.Functions.Random.WaitbarConsole as WaitbarConsole
        total_amount = len(years)
        amount = 0
        WaitbarConsole.printWaitBar(amount, total_amount, prefix='Progress:',
                                    suffix='Complete', length=50)

    client = None
    gdal.UseExceptions()

    for year in years:
        output_filename = os.path.join(Dir, "LU_ESACCI_%d.tif" % year)
        if not os.path.exists(output_filename):
            local_netcdf = local_files.get(year) if NcFolder is not None else None

            with tempfile.TemporaryDirectory(prefix="ESACCI_", dir=Dir) as temp_dir:
                world_tiff = os.path.join(temp_dir, "LU_ESACCI_%d_world.tif" % year)
                clipped_tiff = os.path.join(temp_dir, "LU_ESACCI_%d_clipped.tif" % year)
                if local_netcdf is None:
                    if client is None:
                        try:
                            import cdsapi
                        except ImportError as exc:
                            raise ImportError(
                                "Downloading ESA CCI data requires cdsapi>=0.7.7 and "
                                "a configured CDS API token (~/.cdsapirc)."
                            ) from exc
                        client = cdsapi.Client()

                    request = {
                        "variable": ["all"],
                        "year": [str(year)],
                        "version": "v2_1_1",
                        "area": [90, -180, -90, 180],
                    }
                    local_netcdf = os.path.join(temp_dir, "LU_ESACCI_%d.nc" % year)
                    client.retrieve(DATASET, request, local_netcdf)

                subdataset = 'NETCDF:"%s":%s' % (local_netcdf, LAND_COVER_VARIABLE)
                netcdf_raster = gdal.Open(subdataset)
                if netcdf_raster is None:
                    raise RuntimeError(
                        "The downloaded NetCDF does not contain the expected "
                        "raster variable '%s'." % LAND_COVER_VARIABLE
                    )

                world_raster = gdal.Translate(
                    world_tiff, netcdf_raster, format="GTiff",
                    creationOptions=["COMPRESS=LZW", "TILED=YES"]
                )
                netcdf_raster = None
                if world_raster is None:
                    raise RuntimeError("Could not convert the ESA CCI NetCDF to GeoTIFF.")
                world_raster = None

                RC.Clip_Dataset_GDAL(world_tiff, clipped_tiff, latlim, lonlim)
                os.replace(clipped_tiff, output_filename)

        if Waitbar == 1:
            amount += 1
            WaitbarConsole.printWaitBar(amount, total_amount, prefix='Progress:',
                                        suffix='Complete', length=50)

    return()
