# -*- coding: utf-8 -*-
import sys
import os
from watertools.Collect.ESACCI.DataAccess import DownloadData

def main(Dir, Startdate, Enddate, latlim, lonlim, Waitbar = 1,
         NcFolder=None):
    """
    Download annual ESA CCI land-cover maps for a time interval and spatial extent.

    CDS API access must be configured before downloading; see the Copernicus CDS
    API setup instructions and accept the dataset terms on its download page.

    Keyword arguments:
    Dir -- 'C:/file/to/path/'
    Startdate -- 'yyyy-mm-dd'
    Enddate -- 'yyyy-mm-dd'
    latlim -- [ymin, ymax]
    lonlim -- [xmin, xmax]
    Waitbar -- 1 (Default) Will print a waitbar
    NcFolder -- optional folder containing annual .nc or .nc4 files
    """

    # Create directory if not exists for the output
    output_folder = os.path.join(Dir, 'ESACCI', 'LU')
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    if Waitbar == 1:
        print('\nDownload ESA CCI land-cover maps')

    # Existing yearly files are skipped by DownloadData; missing years are fetched.
    DownloadData(output_folder, Startdate, Enddate, latlim, lonlim, Waitbar,
                 NcFolder=NcFolder)

if __name__ == '__main__':
    main(sys.argv)

