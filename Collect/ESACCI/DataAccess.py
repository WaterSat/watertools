# -*- coding: utf-8 -*-

# General modules
import shutil
import os
import urllib
import ftplib
import pandas as pd
 
# Water Accounting modules
import watertools.General.data_conversions as DC
import watertools.General.raster_conversions as RC

def DownloadData(Dir, Startdate, Enddate, latlim, lonlim, Waitbar):
    """
    This function downloads NLDAS Forcing data hourly, daily or monthly data

    Keyword arguments:
    Dir -- 'C:/file/to/path/'
    Startdate -- 'yyyy-mm-dd'
    Enddate -- 'yyyy-mm-dd'
    latlim -- [ymin, ymax]
    lonlim -- [xmin, xmax]
    """
    # Check start and end date and otherwise set the date to max
    if not Startdate:
        Startdate = pd.Timestamp('2001-01-01')
    if not Enddate:
        Enddate = pd.Timestamp('Now')

    # Make an array of the days of which the GPP is taken
    Dates = pd.date_range(Startdate, Enddate, freq = 'AS')
    
    for Date in Dates:
        
        year = Date.year
        
        # Define the output name
        output_filename = os.path.join(Dir, "ESACCI", 'LU_ESACCI_%d.tif' %year)
        
        if not os.path.exists(output_filename):
        
            # Set the url of the server
            ftp = ftplib.FTP('geo10.elie.ucl.ac.be')
            ftp.login()
            ftp.cwd('/CCI/LandCover/')
            
            
            # Create a Trash folder
            Dir_trash = os.path.join(Dir, "ESACCI", "Trash")
            if not os.path.exists(Dir_trash):
                os.makedirs(Dir_trash)
            
            # Define location of download
            filename_out = os.path.join(Dir_trash, "ESACCI-LC-L4-LCCS-Map-300m-P1Y-%d-v2.0.7.zip" %d)
    
            # Download data
            with open(filename_out, 'wb') as local_file:
                ftp.retrbinary('RETR ' + os.path.basename('/CCI/LandCover/ESACCI-LC-L4-LCCS-Map-300m-P1Y-%d-v2.0.7.zip' %year), local_file.write)
    
            ftp.quit()
            
            # Extract data
            DC.Extract_Data(filename_out, Dir_trash)
            
            # Define input of the world tiff file
            filename_world = os.path.join(Dir_trash, "product", "ESACCI-LC-L4-LCCS-Map-300m-P1Y-%d-v2.0.7.tif" %year)
            
            try:
                # Clip data to user extend
                data, Geo_out, Proj_out = RC.clip_data(filename_world, latlim, lonlim)
           
                # Save data of clipped array
                DC.Save_as_tiff(output_filename, data, Geo_out, 4326)
                
            except:
                
                RC.Clip_Dataset_GDAL(filename_world, output_filename, latlim, lonlim)
            
    # Remove trash folder
    shutil.rmtree(Dir_trash)

    return()