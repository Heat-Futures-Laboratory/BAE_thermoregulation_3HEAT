# -*- coding: utf-8 -*-
"""
Created on Thu Dec 11 10:16:41 2025

@author: gguzma20

This code is to plot an overall of the time series results from model runs on 3HEAT dataset

"""


# stolwijk2024.py
# Single-file, no-classes port of the "Stolwijk 2024" MATLAB script.
# Dependencies: numpy, pandas, matplotlib

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import rcParams
import matplotlib.gridspec as gridspec
from scipy.interpolate import Akima1DInterpolator
import time 

rcParams['legend.frameon']= False 
rcParams['legend.markerscale']=2.
rcParams['legend.fontsize']=7.
rcParams['axes.edgecolor']='0.8'
rcParams['axes.labelcolor']='0.15'
rcParams['axes.linewidth']='0.8'
rcParams['axes.labelsize']=7
rcParams['axes.titlesize']=8
rcParams[u'text.color']= u'.15'
rcParams[u'xtick.direction']= u'in'
rcParams[u'xtick.major.width']= 0.5
rcParams[u'xtick.labelsize']= 7
rcParams[u'ytick.labelsize']= 7
rcParams[u'ytick.color']=u'.15'
rcParams[u'ytick.direction']=u'in'
rcParams[ u'font.sans-serif']=[u'Arial',
                               u'Liberation Sans',
                               u'Bitstream Vera Sans',
                               u'sans-serif']


# =============================================================================
# Setting workdir and metadata
# =============================================================================

workdir = 'C:/Users/gguzma20.ASURITE/ASU Dropbox/Gisel Guzman Echavarria/Gisel PhD/Articles/Indoor Heat Paper/Stolkwijk 2024 model/02 3HEAT applications/'
path_data = workdir + 'input/'
path_simulations = workdir + 'output_3HEAT_all_scenarios/'
path_save = workdir + 'outputs_summary/'


place = 'Phoenix'
start_outage = '2006-07-20 00:00:00'
plot_ends = '2006-07-21 00:00:00'

# =============================================================================
# Creating metadata for all expected output files
# =============================================================================

settings_color = {'control':'Black',
                  'fan':'Orange',
                  'footImmersion':'cornflowerblue',
                  'fan_with_dousing':'forestgreen'}


buildings_list = ['SFNM','SF2NM','MF_12N','MFS_12S'] #
settings_list = ['control','fan','fan_with_dousing','footImmersion'] #'fan_with_dousing'
profiles_list = ['Young','Old']

#Initializing Dataframes
Tsk = pd.DataFrame()
Tcore = pd.DataFrame()
sw = pd.DataFrame()
co = pd.DataFrame()
waterloss = pd.DataFrame()
sweatloss = pd.DataFrame()

dryHeat = pd.DataFrame()
latentHeat = pd.DataFrame()
QS = pd.DataFrame()

Tsk_feet = pd.DataFrame()

# =============================================================================
# Reading output data
# =============================================================================

# building_short = 'SFNM'
# setting = 'control'
# profile = 'Young'

list_simulations = []
for building in buildings_list:
    for setting in settings_list:
        for profile in profiles_list:
            name_simulation = '3HEAT_Phoenix_'+setting+'_'+building+'_'+profile
            tag = setting+'-'+building+'-'+profile
            list_simulations.append(tag)
            
            #Selecting information from the summary sheet of each simulation
            run_summary = pd.read_excel(path_simulations+ name_simulation + "_output.xlsx", index_col=1, parse_dates = True, sheet_name= 'Summary') 
            run_summary = run_summary.loc[:plot_ends]
            
            Tsk[tag] = run_summary['Mean skin temperature (°C)']
            Tcore[tag] = run_summary['Core temperature (°C)']
            sw[tag] = run_summary['Skin wettedness (mean) (-)']
            co[tag] =run_summary['CO_output (l/min)']
            waterloss[tag] = run_summary['Total water loss (l/h)']
            sweatloss[tag] = run_summary['Total sweat loss (l/h)']           
 
            #Selecting information from the heat exhanges
            run_HeatExc = pd.read_excel(path_simulations+ name_simulation + "_output.xlsx", index_col=1, parse_dates = True, sheet_name= 'Heat exchange') 
            run_HeatExc = run_HeatExc.loc[:plot_ends]
            
            dryHeat[tag] = run_HeatExc['Sensible heat transfer from skin (W)']
            latentHeat[tag] = run_HeatExc['Latent heat loss from skin (W)']
            QS[tag] = run_HeatExc['Total Heat storage (W)']
            
            #Selecting foot temperature to see effect of water inmersion
            run_localTemp = pd.read_excel(path_simulations+ name_simulation + "_output.xlsx", index_col=1, parse_dates = True, sheet_name= 'Local temperature') 
            run_localTemp = run_localTemp.loc[:plot_ends]
            Tsk_feet[tag] = run_localTemp['T23 (°C)']

var_to_df = {
    'Tsk': Tsk,
    'Tcore': Tcore,
    'sw': sw,
    'co': co,
    'sweatloss': sweatloss,
    'waterloss': waterloss,
    'dryHeat': dryHeat,
    'latentHeat': latentHeat,
    'QS': QS
}


#Saving the excel: one sheet per variable with the name tag in the columns and the sheet with the name of variable and the unit
# Save compiled data into a multi-sheet Excel file

# Map variable keys to original names (with units)
var_names_units = {
    'Tsk': 'Mean skin temperature (°C)',
    'Tcore': 'Core temperature (°C)',
    'sw': 'Skin wettedness (mean) (-)',
    'co': 'Cardiac output (l/min)',
    'sweatloss': 'Total sweat loss (l/h)',
    'dryHeat': 'Sensible heat transfer from skin (W)',
    'latentHeat': 'Latent heat loss from skin (W)',
    'QS': 'Total Heat storage (W)'
}

# Output file path
output_file = path_save + 'compiled_3HEAT_results.xlsx'

# Write to Excel with multiple sheets
with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
    for var_key, df in var_to_df.items():
        # Get full descriptive name (with units)
        sheet_name = var_key
        
        # Excel sheet names have a 31 character limit
        sheet_name = sheet_name[:31]
        
        # Save dataframe
        df.to_excel(writer, sheet_name=sheet_name)

print(f"File saved at: {output_file}")




# =============================================================================
#Preliminary plotting!
# =============================================================================
import matplotlib.dates as mdates
def formating_dates(fig, ax):
    # Major ticks every 3 hours for readability (bottom axis)
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=6))
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%H'))  # hour only

    # Minor ticks every hour
    ax.xaxis.set_minor_locator(mdates.HourLocator(interval=1))

    # Make sure bottom labels are horizontal and centered
    ax.tick_params(axis='x', which='major', rotation=0)
    ax.tick_params(axis='x', which='minor', rotation=0)

    # Add date labels only at midnight on a twin top axis
    ax2 = ax.twiny()
    ax2.set_xlim(ax.get_xlim())
    ax2.xaxis.set_major_locator(mdates.DayLocator())        # midnight ticks
    ax2.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
    ax2.tick_params(axis='x', which='major', rotation=0, pad=6)

    # Hide the top spine if you don't want the extra line (this is the top spine)
    ax2.spines['top'].set_visible(False)

    # tighten layout once (do not call autofmt_xdate which rotates labels)
    fig.tight_layout()
    return ax2
# dictionary of variable labels (for plotting)
variable_labels = {
    'Tsk': 'Mean skin temperature (°C)',
    'Tcore': 'Core temperature (°C)',
    'sw': 'Skin wettedness (mean) (-)',
    'co': 'CO output (l/min)',
    'sweatloss': 'Total sweat loss (l/h)',
    'dryHeat': 'Sensible heat transfer from skin (W)',
    'latentHeat': 'Latent heat loss from skin (W)',
    'QS': 'Total Heat storage (W)'
}



variable = 'Tsk'

simulation_list_filtered = []

for tag in list_simulations:
    setting, building, profile = tag.split('-')
    if building == 'SFNM' and profile == 'Old':
        simulation_list_filtered.append(tag)
        
for variable in variable_labels.keys():
    label = variable_labels[variable]
    values = var_to_df[variable]
     
    
    fig, ax = plt.subplots(figsize=(8,3))
    plt.title(label + " building == 'SF2NM' and profile == 'Old' ")
    for tag in simulation_list_filtered:
        setting, building, profile = tag.split('-')
        aux_data = var_to_df[variable]
        plt.plot(aux_data[tag],color=settings_color[setting],label=tag,lw=1)

    plt.axvline(pd.to_datetime("2006-07-20 00:00:00"),color ='Lightgrey',lw=4,zorder =0, label='Outage Start-End')
    plt.axvline(pd.to_datetime("2006-07-25 00:00:00"),color ='Lightgrey',lw=4,zorder =0)
    
    if variable =='Tsk':
        plt.axhline(34.5, linewidth=1.5, label="34.5°C", color = 'Red')
    
    # Add vertical lines at midnight
    midnights = pd.date_range(
        start=pd.Timestamp(aux_data.index[0]).normalize(),
        end=pd.Timestamp(aux_data.index[-1]).normalize(), freq='D')
    for i, midnight in enumerate(midnights):
        ax.axvline(midnight, color='black', linestyle='--', linewidth=0.3,  label='Midnight' if i == 0 else None)
    
    plt.legend(bbox_to_anchor =[0,-0.3],ncol =4,loc=3)
    plt.xlim(aux_data.index[0],aux_data.index[-1])
    plt.ylabel('('+label.split('(')[1])
    formating_dates(fig, ax)
    plt.savefig(path_save + variable+'_example',dpi=300,transparent=False,bbox_inches='tight')
    
    


# =============================================================================
# Plot T_feet
# =============================================================================

fig, ax = plt.subplots(figsize=(7,3))
plt.title('Feet skin temperature',fontsize=12)
for tag in list_simulations:
    setting = tag.split('-')[0]
    aux_data = Tsk_feet[tag]
    if 'Young' in tag:
        plt.plot(aux_data,color=settings_color[setting],label=tag)
    elif 'Old' in tag:
        plt.plot(aux_data,color=settings_color[setting],label=tag, alpha=0.9,ls='--')
plt.legend(bbox_to_anchor =[0,-0.3],ncol =4,loc=3)
plt.xlim(aux_data.index[0],aux_data.index[-1])
plt.ylabel('('+label.split('(')[1])
formating_dates(fig, ax)
plt.savefig(path_save + 'FeetTsk_SFNM',dpi=300,transparent=False,bbox_inches='tight')
    