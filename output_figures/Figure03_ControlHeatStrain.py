# -*- coding: utf-8 -*-
"""
Created on Wed Jul  8 14:43:30 2026

@author: gguzma20

Figure 3:
This code plot the Stolwijk-3HEAT CONTROL simulations for each of the housing types in the analysis


How heat strain occurs when no action is taken across all houses?

Plot control cases: time series absolute values  (line plot) pointing out time mitigation start times, AND maximum change since outage start by day (bar plot)  

For a), I would plot the absolute value of the variable.

OK, YES SO THIS IS THE CONTROL OVER TIME... YOU WOULD HAVE ONE PLOT PER HEAT STRAIN METRIC WITH FOUR LINES (HOUSE TYPES) TO SHOW CHANGE OVER TIME AND A SECOND BAR PLOT INDICATING THE MAXIMUM CHANGE PER METRIC*. I THINK IT WOULD BE GOOD TO SEE THIS. IT WOULD MAYBE BE A 2X3 PLOT? *  SHOULD WE PUT THE TWO AGES TOGETHER ON ONE PLOT (SO WE WOULD HAVE 8 LINES PER PLOT?)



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

import matplotlib.dates as mdates

def formating_dates(fig, ax, dates=True):
    # Major ticks every 6 hours
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=3))
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%H'))

    # Minor ticks every hour
    ax.xaxis.set_minor_locator(mdates.HourLocator(interval=1))

    # Make sure bottom labels are horizontal and centered
    ax.tick_params(axis='x', which='major', rotation=0)
    ax.tick_params(axis='x', which='minor', rotation=0)

    # Add date labels only at midnight on a twin top axis
    if dates:
        ax2 = ax.twiny()
        ax2.set_xlim(ax.get_xlim())
        ax2.xaxis.set_major_locator(mdates.DayLocator())
        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
        ax2.tick_params(axis='x', which='major', rotation=0, pad=6)
        ax2.spines['top'].set_visible(False)
        ax2.yaxis.set_visible(False)

    fig.tight_layout()
    return ax


# =============================================================================
# Setting workdir and metadata
# =============================================================================
# workdir
workdir = 'C:/Users/gguzma20.ASURITE/ASU Dropbox/Gisel Guzman Echavarria/Gisel PhD/Articles/Indoor Heat Paper/'

path_data = workdir + 'Stolkwijk 2024 model/02 3HEAT applications/outputs_summary/'
path_figures = workdir + 'Indoor Heat Manuscript/Figures codes outputs/'


# Loading 3HEAT compiled results: Phoenix at Gardfield Neighboorhood
model_results = pd.read_excel(path_data + 'compiled_3HEAT_results.xlsx')
model_results = pd.read_excel(
    path_data + 'compiled_3HEAT_results.xlsx',
    sheet_name=None,  index_col=0)
print(list(model_results.keys()))

first_key = next(iter(model_results))
simulation_list = list(model_results[first_key].columns)

# dictionary of variable labels and colors (for plotting)
variables = {
    #Tsk': 'Mean skin temperature (°C)',
    'Tcore': 'Core temperature (°C)',
    'co': 'Cardiac output (L/min)',
    'sweatloss': 'Total sweat loss (L/h)',
}

variables = {
    # 'Tsk': 'Mean skin temperature (°C)',
    'Tcore': 'Core temperature (°C)',
    # 'sw': 'Skin wettedness (mean) (-)',
    'co': 'Cardiac output (l/min)',
    'sweatloss': 'Total sweat loss (L/h)',
    # 'dryHeat': 'Sensible heat transfer from skin (W)',
    # 'latentHeat': 'Latent heat loss from skin (W)',
    # 'QS': 'Total Heat storage (W)'
}


type_building = {'SFNM':{'color':'#E76F51'},
                 'SF2NM':{'color':'#F4A261'},
                'MF_12N':{'color':'#386996'},
                'MFS_12S':{'color':'#2CA093'}}



# =============================================================================
# Figure 03
# =============================================================================

#From Figure 1 plot
start_strategies = {'SFNM': '2006-07-20 09:00:00',
 'SF2NM': '2006-07-20 09:00:00',
 'MF_12N': '2006-07-20 17:00:00',
 'MFS_12S': '2006-07-20 12:00:00'}

subfigs= ['a.','b.','c.']

fig = plt.figure(figsize=(10, 2.8))
gs = gridspec.GridSpec(1,len(variables),hspace=0.3)

for n, variable in enumerate(variables.keys()):
    label = variables[variable]
    aux_data = model_results[variable]

    ax = fig.add_subplot(gs[n])

    for tag in simulation_list:
        setting, building, profile = tag.split('-')
        if setting == 'control' and profile == 'Old':
            ax.plot(aux_data[tag], color=type_building[building]['color'],
                    label=building + '-' + profile)
        elif setting == 'control' and profile == 'Young':
            ax.plot(aux_data[tag], color=type_building[building]['color'],
                    label=building + '-' + profile, alpha=0.5)

    ax.axvline(pd.to_datetime("2006-07-20 00:00:00"), color='Lightgrey', lw=4, zorder=0, label='Outage start')
    ax.axvline(pd.to_datetime("2006-07-21 00:00:00"), color='Lightgrey', lw=4, zorder=0)
    
    plt.text(0, 1.05, subfigs[n], transform=ax.transAxes, fontsize=10, weight='bold')


    #midnights = pd.date_range(
    #    start=pd.Timestamp(aux_data.index[0]).normalize(),
    #    end=pd.Timestamp(aux_data.index[-1]).normalize(),
    #    freq='D'
    #)
    #for i, midnight in enumerate(midnights):
    #    ax.axvline(midnight, color='black', linestyle='-', linewidth=0.3,
    #               label='Midnight' if i == 0 else None)

    ax.set_xlim(aux_data.index[0], aux_data.index[-1])
    ax.set_ylabel(label, fontweight="bold")

    # start-strategy
    for building in start_strategies.keys():
        ax.axvline(pd.to_datetime(start_strategies[building]),color = type_building[building]['color'],ls='--',alpha=1,linewidth=0.5,)
                
    if n == len(variables) - 1:
        ax.legend(bbox_to_anchor=(-2, -0.3), ncol=5, loc=3)
    
    # formating_dates(fig, ax, dates=(n == 0))
    formating_dates(fig, ax, dates=(True))
    
plt.savefig(path_figures + 'Figure03_a.pdf', dpi=400, transparent=False, bbox_inches='tight')
    
    
    
    
# =============================================================================
# Figure 03b - Maximum value reached during study (start to end)
# =============================================================================


# -------------------------------------------------
# 1) Filter simulations: only control, all buildings, both profiles
# -------------------------------------------------
simulation_list_filtered = []
for tag in simulation_list:
    setting, building, profile = tag.split('-')
    if setting.lower() == 'control':
        simulation_list_filtered.append(tag)

# Optional: enforce a nice order
building_order = list(type_building.keys())
profile_order = ['Old', 'Young']
simulation_order = [
    f'control-{building}-{profile}'
    for building in building_order
    for profile in profile_order
    if f'control-{building}-{profile}' in simulation_list_filtered
]

# -------------------------------------------------
# 2) Build summary DataFrame for the outage period
# -------------------------------------------------
start_outage = pd.to_datetime("2006-07-20 00:00:00")
end_outage   = pd.to_datetime("2006-07-21 00:00:00")

summary_rows = []

for tag in simulation_order:
    setting, building, profile = tag.split('-')

    core_series = model_results['Tcore'][tag].loc[start_outage:end_outage]
    co_series   = model_results['co'][tag].loc[start_outage:end_outage]

    sweat_series = model_results['sweatloss'][tag].loc[start_outage:end_outage]
    daily_sweat_l = (sweat_series / 60.0).resample('D').sum()
    max_daily_sweat = daily_sweat_l.max()

    summary_rows.append({
        'tag': tag,
        'setting': setting,
        'building': building,
        'profile': profile,
        'max_Tcore_C': core_series.max(),
        'max_co_l_min': co_series.max(),
        'max_daily_sweatloss_l_day': max_daily_sweat
    })

daily_strain = pd.DataFrame(summary_rows).set_index('tag')

print(daily_strain)
daily_strain.to_csv(
    "control_daily_strain_summary.csv",
    index=False,
    float_format="%.2f",
    encoding="utf-8-sig"
)


# # -------------------------------------------------
# # 3) Plot: 1 row x 3 columns
# #    - same building colors
# #    - Young with alpha=0.5
# #    - Old with alpha=1.0
# # -------------------------------------------------
# metrics = [
#     ('max_Tcore_C', 'Maximum core temperature (°C)'),
#     ('max_co_l_min', 'Maximum cardiac output (L/min)'),
#     ('max_daily_sweatloss_l_day', 'Daily sweat loss (l/day)')
# ]

# subfigs = ['d.','e.','f.']
# #REFERNCES:
#     #Core temperature: https://medlineplus.gov/ency/article/001982.htm
#     #Cardiac output: https://www.ncbi.nlm.nih.gov/books/NBK54473/

# reference_lines = {
#     'max_Tcore_C': [
#         {'y': 36.1, 'label': None, 'color': 'dimgrey'},
#         {'y': 36.8, 'label': 'Normal range', 'color': 'dimgrey'}
#     ],
#     'max_co_l_min': [
#         {'y': 5.0, 'label': 'Resting reference (Young adult)', 'color': 'dimgrey'}
#     ],
#     'max_daily_sweatloss_l_day': [
#         {'y': 0.5, 'label': 'Sedentary range??', 'color': 'dimgrey'},
#         {'y': 1.0, 'label': None, 'color': 'dimgrey'}
#     ]
# }

# fig, axes = plt.subplots(1, 3, figsize=(10, 2.5), sharex=True)

# x = np.arange(len(building_order))
# width = 0.32

# for ax, (metric, ylabel),subfig in zip(axes, metrics,subfigs):
#     for i, building in enumerate(building_order):
#         for j, profile in enumerate(profile_order):
#             tag = f'control-{building}-{profile}'
#             if tag not in daily_strain.index:
#                 continue

#             alpha = 1.0 if profile == 'Old' else 0.5
#             offset = (-width / 2) if profile == 'Old' else (width / 2)

#             ax.bar(
#                 x[i] + offset,
#                 daily_strain.loc[tag, metric],
#                 width=width,
#                 color=type_building[building]['color'],
#                 alpha=alpha,
#                 edgecolor='None',
#                 linewidth=0.6
#             )
            
#     plt.text(0, 1.05, subfig, transform=ax.transAxes, fontsize=10, weight='bold')



#     if metric == 'max_Tcore_C':
#         ax.set_ylim(36.5,39)
#     ax.set_xticks(x)
#     ax.set_xticklabels(building_order)
#     ax.set_ylabel(ylabel, fontweight='bold')
#     ax.tick_params(axis='both')
#     #ax.set_title(ylabel, fontweight='bold')
    
#     for ref in reference_lines.get(metric, []):
#         ax.axhline(
#             ref['y'],
#             color=ref.get('color', 'dimgrey'),
#             linestyle=':',
#             linewidth=1.0,
#             alpha=0.9,
#             zorder=0
#         )

#         if ref.get('label') is not None:
#             ax.text(
#                 0.02,
#                 ref['y'],
#                 ref['label'],
#                 transform=ax.get_yaxis_transform(),
#                 ha='left',
#                 va='bottom',
#                 fontsize=7,
#                 color='dimgrey'
#             )

# # Optional legend for profile transparency
# from matplotlib.patches import Patch
# profile_legend = [
#     Patch(facecolor='gray', alpha=1.0, edgecolor=None, label='Old'),
#     Patch(facecolor='gray', alpha=0.5, edgecolor=None, label='Young')
# ]
# axes[0].legend(handles=profile_legend, frameon=False, loc='upper right', ncol=2)

# plt.tight_layout()
# plt.savefig(path_figures + 'Figure03_b', dpi=300, bbox_inches='tight')
# plt.show()


# =============================================================================
# Lower panel: maximum physiological responses during the first outage day
# =============================================================================

from pathlib import Path
import matplotlib.pyplot as plt

from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle


# -----------------------------------------------------------------------------
# 1) Metrics and panel labels
# -----------------------------------------------------------------------------

metrics = [
    (
        'max_Tcore_C',
        'Maximum core temperature (°C)'
    ),
    (
        'max_co_l_min',
        'Maximum cardiac output (L/min)'
    ),
    (
        'max_daily_sweatloss_l_day',
        'Daily sweat loss (L/day)'
    )
]

subfigs = ['d.', 'e.', 'f.']


# -----------------------------------------------------------------------------
# 2) Resting physiological reference values
# -----------------------------------------------------------------------------

resting_references = {
    # Core temperature: 36.9 ± 0.2°C
    'Tcore': (36.7, 37.1),

    # Resting cardiac output, L/min
    'co_Young': (4.7, 7.8),
    'co_Old': (4.2, 7.2),

    # Insensible skin water loss integrated over one day
    'daily_sweatloss': 1.0
}

C_REFERENCE = '#BDBDBD'
C_REFERENCE_LINE = 'dimgrey'


# -----------------------------------------------------------------------------
# 3) Create figure
# -----------------------------------------------------------------------------

fig, axes = plt.subplots(
    1,
    3,
    figsize=(8.5, 3),
    sharex=True
)

x = np.arange(len(building_order))
width = 0.32


# -----------------------------------------------------------------------------
# 4) Plot each physiological outcome
# -----------------------------------------------------------------------------

for ax, (metric, ylabel), subfig in zip(
    axes,
    metrics,
    subfigs
):

    # -------------------------------------------------------------------------
    # Core-temperature resting reference band
    # -------------------------------------------------------------------------

    if metric == 'max_Tcore_C':

        ax.axhspan(
            resting_references['Tcore'][0],
            resting_references['Tcore'][1],
            facecolor=C_REFERENCE,
            alpha=0.35,
            edgecolor=C_REFERENCE_LINE,
            linewidth=0.6,
            zorder=1
        )

    # -------------------------------------------------------------------------
    # Daily insensible skin-water-loss reference
    # -------------------------------------------------------------------------

    elif metric == 'max_daily_sweatloss_l_day':

        ax.axhline(
            resting_references['daily_sweatloss'],
            color=C_REFERENCE_LINE,
            linestyle=':',
            linewidth=1.1,
            zorder=2
        )

    # -------------------------------------------------------------------------
    # Bars by housing type and age profile
    # -------------------------------------------------------------------------

    for i, building in enumerate(building_order):

        for profile in profile_order:

            tag = f'control-{building}-{profile}'

            if tag not in daily_strain.index:
                continue

            # Older adults are opaque; younger adults are transparent
            alpha = 1.0 if profile == 'Old' else 0.5

            # Old on the left and Young on the right
            offset = (
                -width / 2
                if profile == 'Old'
                else width / 2
            )

            bar_position = x[i] + offset

            # -----------------------------------------------------------------
            # Age-specific cardiac-output resting reference box
            # -----------------------------------------------------------------

            if metric == 'max_co_l_min':

                reference_low, reference_high = (
                    resting_references[f'co_{profile}']
                )

                ax.add_patch(
                    Rectangle(
                        (
                            bar_position - width * 0.43,
                            reference_low
                        ),
                        width=width * 0.86,
                        height=reference_high - reference_low,
                        facecolor=C_REFERENCE,
                        edgecolor=C_REFERENCE_LINE,
                        alpha=0.30,
                        linestyle='-',
                        linewidth=0.9,
                        zorder=4
                    )
                )

            # -----------------------------------------------------------------
            # Physiological-response bar
            # -----------------------------------------------------------------

            ax.bar(
                bar_position,
                daily_strain.loc[tag, metric],
                width=width,
                color=type_building[building]['color'],
                alpha=alpha,
                edgecolor='none',
                linewidth=0.6,
                zorder=3
            )

    # -------------------------------------------------------------------------
    # Panel letter
    # -------------------------------------------------------------------------

    ax.text(
        0.0,
        1.05,
        subfig,
        transform=ax.transAxes,
        fontsize=10,
        fontweight='bold',
        ha='left',
        va='bottom'
    )

    # -------------------------------------------------------------------------
    # Axis formatting
    # -------------------------------------------------------------------------

    if metric == 'max_Tcore_C':
        ax.set_ylim(36.5, 39.0)

    ax.set_xticks(x)

    ax.set_xticklabels(
        building_order,
        rotation=0
    )

    ax.set_ylabel(
        ylabel,
        fontweight='bold'
    )

    ax.tick_params(axis='both')

    ax.grid(
        axis='y',
        color='#ECECEC',
        linewidth=0.5,
        zorder=0
    )

    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)


# -----------------------------------------------------------------------------
# 5) Legend
# -----------------------------------------------------------------------------

profile_legend = [
    Patch(
        facecolor='gray',
        alpha=1.0,
        edgecolor='none',
        label='Older adult'
    ),
    Patch(
        facecolor='gray',
        alpha=0.5,
        edgecolor='none',
        label='Young adult'
    )
]

reference_legend = [
    Patch(
        facecolor=C_REFERENCE,
        alpha=0.35,
        edgecolor=C_REFERENCE_LINE,
        linewidth=0.8,
        label='Resting reference values'
    ),
    Line2D(
        [],
        [],
        color=C_REFERENCE_LINE,
        linestyle=':',
        linewidth=1.1,
        label='Insensible skin water loss integrated over 1 day'
    )
]

fig.legend(
    handles=profile_legend + reference_legend,
    loc='lower center',
    bbox_to_anchor=(0.5, 0.015),
    ncol=4,
    frameon=False,
    fontsize=8
)


# -----------------------------------------------------------------------------
# 6) Layout and save
# -----------------------------------------------------------------------------

plt.tight_layout(
    rect=[0, 0.15, 1, 1]
)

output_directory = Path(path_figures)
output_directory.mkdir(
    parents=True,
    exist_ok=True
)

output_file = output_directory / 'Figure03_b.pdf'

fig.savefig(
    str(output_file),
    dpi=400,
    transparent=False,
    bbox_inches='tight'
)

plt.show()


# =============================================================================
# Table creation! with contrast metrics 
# =============================================================================

metrics = [
    'max_Tcore_C',
    'max_co_l_min',
    'max_daily_sweatloss_l_day'
]


#-------------------- AGE contrast--------------------------------------

age_contrasts = pd.DataFrame(index=building_order)

for metric in metrics:

    wide = daily_strain.pivot(
        index='building',
        columns='profile',
        values=metric
    )

    age_contrasts[metric] = wide['Old'] - wide['Young']

# Rename columns for clarity
age_contrasts = age_contrasts.rename(columns={
    'max_Tcore_C': 'delta_peak_Tcore_C',
    'max_co_l_min': 'delta_peak_CO_l_min',
    'max_daily_sweatloss_l_day': 'delta_sweatloss_l_day'
})

age_contrasts.index.name = 'building'

print(age_contrasts)


# Age contrasts
age_contrasts.to_csv(
    "control_age_contrasts.csv",
    index=True,
    float_format="%.2f",
    encoding="utf-8-sig"
)

#---------------- Housing contrast --------------------------------------
metrics = {
    'max_Tcore_C': 'peak_Tcore_C',
    'max_co_l_min': 'peak_CO_l_min',
    'max_daily_sweatloss_l_day': 'sweatloss_l_day'
}

housing_contrasts = []

for profile in ['Young', 'Old']:

    df_profile = daily_strain[
        daily_strain['profile'] == profile
    ]

    for metric, metric_name in metrics.items():

        # Identify minimum and maximum
        idx_min = df_profile[metric].idxmin()
        idx_max = df_profile[metric].idxmax()

        min_value = df_profile.loc[idx_min, metric]
        max_value = df_profile.loc[idx_max, metric]

        min_building = df_profile.loc[idx_min, 'building']
        max_building = df_profile.loc[idx_max, 'building']

        housing_contrasts.append({
            'profile': profile,
            'metric': metric_name,
            'min_building': min_building,
            'min_value': min_value,
            'max_building': max_building,
            'max_value': max_value,
            'range_max_minus_min': max_value - min_value
        })

housing_contrasts = pd.DataFrame(housing_contrasts)

housing_contrasts


# Housing contrasts
housing_contrasts.to_csv(
    "control_housing_contrasts.csv",
    index=False,
    float_format="%.2f",
    encoding="utf-8-sig"
)



