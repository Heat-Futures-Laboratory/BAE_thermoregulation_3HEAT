# -*- coding: utf-8 -*-
"""
Created on Wed Jul  8 14:15:28 2026

@author: gguzma20

Figure 1:
This code plot the 3HEAT simulations the indoor heat data that was inputed to models

We obtained the data using:
    - Define a building case
    - Obtain a pixel of interest: based on temperature percentile we want to capture (average or extremes)
    - 100%AC efficiency assumed (24C and only variations due to the outage)
    - Pixel located in Garfield zone

"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
import matplotlib.gridspec as gridspec

rcParams['legend.frameon'] = False
rcParams['legend.markerscale'] = 2.
rcParams['legend.fontsize'] = 7.
rcParams['axes.edgecolor'] = '0.8'
rcParams['axes.labelcolor'] = '0.15'
rcParams['axes.linewidth'] = '0.8'
rcParams['axes.labelsize'] = 7
rcParams['axes.titlesize'] = 8
rcParams[u'text.color'] = u'.15'
rcParams[u'xtick.direction'] = u'in'
rcParams[u'xtick.major.width'] = 0.5
rcParams[u'xtick.labelsize'] = 7
rcParams[u'ytick.labelsize'] = 7
rcParams[u'ytick.color'] = u'.15'
rcParams[u'ytick.direction'] = u'in'
rcParams[u'font.sans-serif'] = [u'Arial',
                                u'Liberation Sans',
                                u'Bitstream Vera Sans',
                                u'sans-serif']


# =============================================================================
# Setting workdir and metadata
# =============================================================================
# workdir
workdir = 'C:/Users/gguzma20.ASURITE/ASU Dropbox/Gisel Guzman Echavarria/Gisel PhD/Articles/Indoor Heat Paper/'

path_data = workdir + '3HEAT filtered data/'
path_figures = workdir + 'Indoor Heat Manuscript/Figures codes outputs/'


# Loading WRF data: Phoenix at Gardfield Neighboorhood

outdoor_ref = pd.read_csv(path_WRFdata + 'WRF_pixel_timeserie_Phoenix.csv', index_col = 1, parse_dates=True)




# =============================================================================
# Figure 01
# =============================================================================

type_building = {'SFNM':{'color':'#E76F51'},
                 'SF2NM':{'color':'#F4A261'},
                'MF_12N':{'color':'#386996'},
                'MFS_12S':{'color':'#2CA093'}}



start_strategies = {} # To print the results for manuscript writting

fig  = plt.figure( figsize=(8, 4))
gs = gridspec.GridSpec(2,1, hspace=0.3)
            
            
variable = 'Ta_C'
ax = fig.add_subplot(gs[0])
plt.plot(outdoor_ref[variable], color = 'Black', label = 'Outdoor ref')
for building_short in ['SFNM','SF2NM','MF_12N','MFS_12S']:
    aux_df = pd.read_csv(path_data + 'IndoorHeat_'+building_short+'_GridPoint_Phoenix.csv',index_col = 0, parse_dates=True)
    start_strategy = aux_df.loc[aux_df.Ta_C>32].index[0]
    start_strategies[building_short] = str(start_strategy)

    plt.plot(aux_df[variable], color = type_building[building_short]['color'], label = building_short)
    plt.axvline(start_strategy,color = type_building[building_short]['color'],ls='--',alpha=0.5)

   
plt.xlim(aux_df.index[0],aux_df.index[-1])
plt.axvline(pd.to_datetime("2006-07-20 00:00:00"),color ='Maroon',lw=4,zorder =1, label='Outage Start-End')
plt.axvline(pd.to_datetime("2006-07-25 00:00:00"),color ='Maroon',lw=4,zorder =1)

# Add vertical lines at midnight
midnights = pd.date_range(
    start=pd.Timestamp(aux_df.index[0]).normalize(),
    end=pd.Timestamp(aux_df.index[-1]).normalize(), freq='D')
for i, midnight in enumerate(midnights):
    ax.axvline(midnight, color='black', linestyle='--', linewidth=0.3,  label='Midnight' if i == 0 else None)
plt.title("Indoor and outdoor weather at Gardfield Neighborhood ")
plt.axvspan( pd.to_datetime("2006-07-19 16:00:00"), pd.to_datetime("2006-07-21 00:00:00"), color="lightgray", zorder=0,)
plt.ylabel("Dry bulb temperature (°C)", fontweight="bold")

variable = 'RH'
ax = fig.add_subplot(gs[1])
plt.plot(outdoor_ref[variable+"_pct"], color = 'Black', label = 'Outdoor ref')
for building_short in ['SFNM','SF2NM','MF_12N','MFS_12S']:
    aux_df = pd.read_csv(path_data + 'IndoorHeat_'+building_short+'_GridPoint_Phoenix.csv',index_col = 0, parse_dates=True)
    plt.plot(aux_df[variable], color = type_building[building_short]['color'], label = building_short)

    

plt.xlim(aux_df.index[0],aux_df.index[-1])
plt.axvline(pd.to_datetime("2006-07-20 00:00:00"),color ='Maroon',lw=4,zorder =1, label='Outage Start-End')
plt.axvline(pd.to_datetime("2006-07-25 00:00:00"),color ='Maroon',lw=4,zorder =1)
plt.axvspan( pd.to_datetime("2006-07-19 16:00:00"), pd.to_datetime("2006-07-21 00:00:00"), color="lightgray", zorder=0, label='Stolwijk 2024 simulation time')

# Add vertical lines at midnight
midnights = pd.date_range(
    start=pd.Timestamp(aux_df.index[0]).normalize(),
    end=pd.Timestamp(aux_df.index[-1]).normalize(), freq='D')
for i, midnight in enumerate(midnights):
    ax.axvline(midnight, color='black', linestyle='--', linewidth=0.3,  label='Midnight' if i == 0 else None)
    
plt.legend(bbox_to_anchor = [0.15,-0.43], loc = 3,ncol = 4)
plt.ylabel("Relative humidity (%)", fontweight="bold")
plt.ylim(0,45)

plt.savefig(path_figures+'Figure01.pdf',dpi=600,transparent=False,bbox_inches='tight')
