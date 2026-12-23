# -*- coding: utf-8 -*-
"""
Created on Wed Jul  8 17:15:42 2026

@author: gguzma20


Figure 4:
This code plot the Stolwijk-3HEAT simulations for the hottest house,
Showing the performance of all the strategies and CONTROL (if people do nothing)

This grpahs showing how heat strain is mitigated/exacerbated by using different
 strategies in the hottest house (building = SFNM).
 Separating the old and young profiles in two sub-panels)

There is a version of this grpahic with absolute values and another one with deviations from control (no-action)

"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
import matplotlib.gridspec as gridspec
import pandas as pd
from matplotlib.patches import Patch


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
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=6))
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
path_data_3HEAT = workdir + '3HEAT filtered data/'
path_figures = workdir + 'Indoor Heat Manuscript/Figures codes outputs/'


# Loading 3HEAT compiled results: Phoenix at Gardfield Neighboorhood
model_results = pd.read_excel(path_data + 'compiled_3HEAT_results.xlsx')
model_results = pd.read_excel(
    path_data + 'compiled_3HEAT_results.xlsx',
    sheet_name=None,  index_col=0)
print(list(model_results.keys()))

first_key = next(iter(model_results))
simulation_list = list(model_results[first_key].columns)


buildings_list = ['SFNM','SF2NM','MF_12N','MFS_12S'] #
settings_list = ['control','fan','fan_with_dousing','footImmersion'] #'fan_with_dousing'
profiles_list = ['Young','Old']




# dictionary of variable labels and colors (for plotting)
variables = {
    #Tsk': 'Mean skin temperature (°C)',
    'Tcore': 'Core temperature (°C)',
    'co': 'Cardiac output (l/min)',
    'sweatloss': 'Total sweat loss (l/h)',
}

variables = {
    # 'Tsk': 'Mean skin temperature (°C)',
    'Tcore': 'Core temperature (°C)',
    # 'sw': 'Skin wettedness (mean) (-)',
    'co': 'Cardiac output (l/min)',
    'sweatloss': 'Total sweat loss (l/h)',
    # 'dryHeat': 'Sensible heat transfer from skin (W)',
    # 'latentHeat': 'Latent heat loss from skin (W)',
    # 'QS': 'Total Heat storage (W)'
}


type_building = {'SFNM':{'color':'#E76F51'},
                 'SF2NM':{'color':'#F4A261'},
                'MF_12N':{'color':'#386996'},
                'MFS_12S':{'color':'#2CA093'}}

start_strategies = {'SFNM': '2006-07-20 09:00:00',
 'SF2NM': '2006-07-20 09:00:00',
 'MF_12N': '2006-07-20 17:00:00',
 'MFS_12S': '2006-07-20 12:00:00'}


settings_color = {'control':'Black',
                  'fan':'#FE0000',
                  'footImmersion':"#179ED4",
                  'fan_with_dousing':'#B85AD5'}

start_analysis = pd.to_datetime("2006-07-20 00:00:00")
end_analysis   = pd.to_datetime("2006-07-21 00:00:00")

strategy_labels = {
    'control': 'Control',
    'fan': 'Fan',
    'fan_with_dousing': 'Fan + skin dousing',
    'footImmersion': 'Foot immersion'
}

building_labels = {
    'SFNM': 'SFNM',
    'SF2NM': 'SF2NM',
    'MF_12N': 'MF_12N',
    'MFS_12S': 'MFS_12S'
}

ylims_delta = {
    'Tcore': (-0.30, 0.35),
    'co': (-1.8, 0.7),
    'sweatloss': (-0.18, 0.18)
}

ylims_absolute = {
    'Tcore': (36.8, 38.4),
    'co': (3.0, 8.8),
    'sweatloss': (0.0, 0.55)
}


# Load indoor air temperature once for every housing type
indoor_air_temps = {
    building: pd.read_csv(
        path_data_3HEAT
        + f'IndoorHeat_{building}_GridPoint_Phoenix.csv',
        index_col=0,
        parse_dates=True
    )['Ta_C']
    for building in ['SFNM', 'SF2NM', 'MFS_12S', 'MF_12N']
}


# =============================================================================
# Figure BARPLOTS Summary: Cooling strategy minus control scenario
# =============================================================================


# -------------------------------------------------
# 1) Labels and plotting settings
# -------------------------------------------------



variable_labels_delta = {
    'Tcore': r'$\Delta$ Core temperature (°C)',
    'co': r'$\Delta$ Cardiac output (L/min)',
    'sweatloss': r'$\Delta$ Sweat loss (L/h)'
}

buildings_order = ['SFNM', 'SF2NM', 'MF_12N', 'MFS_12S']
profiles_order = ['Young', 'Old']
intervention_settings = ['fan', 'fan_with_dousing', 'footImmersion']

profile_alpha = {
    'Young': 0.5,
    'Old': 1
}


# -------------------------------------------------
# 2) Define analysis period
# -------------------------------------------------
# Option A: use the whole first outage day
start_outage = pd.to_datetime("2006-07-20 00:00:00")
end_outage = pd.to_datetime("2006-07-21 00:00:00")

# Option B: use     
# I recommend this for intervention-effect summaries.
use_post_strategy_period = True


# -------------------------------------------------
# 3) Build dataframe with statistics
# -------------------------------------------------

summary_rows = []

for variable, variable_label in variables.items():

    aux_data = model_results[variable].copy()
    aux_data.index = pd.to_datetime(aux_data.index)

    for building in buildings_order:

        if use_post_strategy_period:
            start_period = pd.to_datetime(start_strategies[building])
        else:
            start_period = start_outage

        end_period = end_outage

        for profile in profiles_order:

            control_tag = f'control-{building}-{profile}'

            if control_tag not in aux_data.columns:
                continue

            control = aux_data[control_tag].loc[
            (aux_data.index >= start_period) &
            (aux_data.index < end_period)
        ]

            for setting in intervention_settings:

                intervention_tag = f'{setting}-{building}-{profile}'

                if intervention_tag not in aux_data.columns:
                    continue

                intervention = aux_data[intervention_tag].loc[
                (aux_data.index >= start_period) &
                (aux_data.index < end_period)
            ]

                # Cooling strategy minus control scenario
                delta = intervention - control

                # Resample to 10-minute intervals
                delta_10min = delta.resample('10min').median().dropna()

                p25 = delta_10min.quantile(0.25)
                p75 = delta_10min.quantile(0.75)

                summary_rows.append({
                    'variable': variable,
                    'variable_label': variable_label,
                    'setting': setting,
                    'setting_label': strategy_labels[setting],
                    'building': building,
                    'building_label': building_labels[building],
                    'profile': profile,
                    'start_period': start_period,
                    'end_period': end_period,
                    'n_10min_values': len(delta_10min),
                    'median': delta_10min.median(),
                    'P25': p25,
                    'P75': p75,
                    'IQR': p75 - p25,
                    'min': delta_10min.min(),
                    'max': delta_10min.max()
                })

delta_stats_df = pd.DataFrame(summary_rows)

print(delta_stats_df.head())

delta_stats_df.to_csv(path_figures + 'Intervention effect summary.csv')
# =============================================================================
# 4) Plot summary figure
# =============================================================================

subfigs= ['a.','b.','c.']
fig, axes = plt.subplots(
    3, 1,
    figsize=(5, 5),
    sharex=True
)

bar_width = 0.10
within_group_gap = 0.005
between_group_gap = 0.45

n_bars = len(intervention_settings) * len(profiles_order)

group_width = n_bars * bar_width + (n_bars - 1) * within_group_gap
group_spacing = group_width + between_group_gap

x_group = np.arange(len(buildings_order)) * group_spacing

# Six bars per housing type:
# fan young, fan old, fan+dousing young, fan+dousing old, foot immersion young, foot immersion old
bar_positions = []
bar_info = []

for s_idx, setting in enumerate(intervention_settings):
    for p_idx, profile in enumerate(profiles_order):
        bar_info.append((setting, profile))

n_bars = len(bar_info)
offsets = (
    np.arange(n_bars) * (bar_width + within_group_gap)
    - group_width / 2
    + bar_width / 2
)

for ax, variable,subfig in zip(axes, ['Tcore', 'co', 'sweatloss'],subfigs):

    df_var = delta_stats_df[delta_stats_df['variable'] == variable]

    for b_idx, building in enumerate(buildings_order):

        for offset, (setting, profile) in zip(offsets, bar_info):

            row = df_var[
                (df_var['building'] == building) &
                (df_var['setting'] == setting) &
                (df_var['profile'] == profile)
            ]

            if row.empty:
                continue

            row = row.iloc[0]

            x = x_group[b_idx] + offset
            y = row['median']

            yerr_lower = y - row['min']
            yerr_upper = row['max'] - y

            ax.bar(
                x,
                y,
                width=bar_width,
                color=settings_color[setting],
                alpha=profile_alpha[profile],
                edgecolor='none',
                zorder=3
            )

            ax.errorbar(
                x,
                y,
                yerr=np.array([[yerr_lower], [yerr_upper]]),
                fmt='none',
                ecolor='dimgray',
                elinewidth=1,
                capsize=2,
                capthick=1,
                zorder=4
            )

    ax.axhline(0, color='black', linewidth=0.8, linestyle='--', zorder=2)

    ax.set_ylim(ylims_delta[variable])
    
    ax.set_ylabel(
        variable_labels_delta[variable],
        fontweight='bold'
    )

    ax.grid(
        axis='y',
        linestyle='--',
        linewidth=0.6,
        color='lightgray',
        zorder=0
    )

    ax.tick_params(axis='both')

    plt.text(0, 1.05, subfig, transform=ax.transAxes, fontsize=8, weight='bold')
# -------------------------------------------------
# 5) X-axis
# -------------------------------------------------

axes[-1].set_xticks(x_group)
axes[-1].set_xticklabels(
    [building_labels[b] for b in buildings_order],
    rotation=0
)

axes[-1].set_xlabel('Housing type', fontweight='bold')


# -------------------------------------------------
# 6) Legends
# -------------------------------------------------

strategy_handles = [
    Patch(
        facecolor=settings_color[setting],
        edgecolor='none',
        label=strategy_labels[setting]
    )
    for setting in intervention_settings
]

profile_handles = [
    Patch(facecolor='gray', alpha=profile_alpha['Young'], edgecolor='none', label='Young'),
    Patch(facecolor='gray', alpha=profile_alpha['Old'], edgecolor='none', label='Old')
]


legend_strategy = fig.legend(
    handles=strategy_handles,
    title='Cooling strategy',
    frameon=False,
    loc='lower center',
    bbox_to_anchor=(0.335, -0.03),
    ncol=3
)

legend_profile = fig.legend(
    handles=profile_handles,
    title='Age group',
    frameon=False,
    loc='lower center',
    bbox_to_anchor=(0.825, -0.03),
    ncol=2
)

# -------------------------------------------------
# 7) Layout and save
# -------------------------------------------------

plt.tight_layout()

plt.savefig(
    path_figures + 'Figure04.pdf',
    dpi=400,
    transparent=False,
    bbox_inches='tight'
)

plt.show()



# =============================================================================
# Heat response statistics: actual physiological magnitude, all runs
# Includes control and all cooling strategies
# =============================================================================

#heat_response_stats_df: actual values for every run, including control, useful for magnitude of heat strain.
#heat_response_long_df: the resampled 10-minute values needed to make the boxplot.

settings_all = ['control', 'fan', 'fan_with_dousing', 'footImmersion']

strategy_labels_all = {
    'control': 'Control',
    'fan': 'Fan',
    'fan_with_dousing': 'Fan + skin dousing',
    'footImmersion': 'Foot immersion'
}

# Full first outage day
start_outage = pd.to_datetime("2006-07-20 00:00:00")
end_outage = pd.to_datetime("2006-07-21 00:00:00")

heat_response_rows = []
heat_response_long_rows = []

for variable, variable_label in variables.items():

    aux_data = model_results[variable].copy()
    aux_data.index = pd.to_datetime(aux_data.index)

    for building in buildings_order:

        for profile in profiles_order:

            for setting in settings_all:

                tag = f'{setting}-{building}-{profile}'

                if tag not in aux_data.columns:
                    continue

                series = aux_data[tag].loc[start_outage:end_outage]

                # Resample to 10-minute intervals
                series_10min = series.resample('10min').median().dropna()

                p25 = series_10min.quantile(0.25)
                p75 = series_10min.quantile(0.75)

                heat_response_rows.append({
                    'tag': tag,
                    'variable': variable,
                    'variable_label': variable_label,
                    'setting': setting,
                    'setting_label': strategy_labels_all[setting],
                    'building': building,
                    'building_label': building_labels[building],
                    'profile': profile,
                    'start_period': start_outage,
                    'end_period': end_outage,
                    'n_10min_values': len(series_10min),
                    'median': series_10min.median(),
                    'P25': p25,
                    'P75': p75,
                    'IQR': p75 - p25,
                    'min': series_10min.min(),
                    'max': series_10min.max()
                })

                for timestamp, value in series_10min.items():
                    heat_response_long_rows.append({
                        'Datetime': timestamp,
                        'tag': tag,
                        'variable': variable,
                        'variable_label': variable_label,
                        'setting': setting,
                        'setting_label': strategy_labels_all[setting],
                        'building': building,
                        'building_label': building_labels[building],
                        'profile': profile,
                        'value': value
                    })

heat_response_stats_df = pd.DataFrame(heat_response_rows)
heat_response_long_df = pd.DataFrame(heat_response_long_rows)

print(heat_response_stats_df.head())
print(heat_response_long_df.head())

heat_response_stats_df.to_csv(path_figures + 'Outage physiological responses summary.csv')

# =============================================================================
# Boxplot: actual physiological heat strain by housing type and strategy
# =============================================================================
subfigs= ['a.','b.','c.']

fig, axes = plt.subplots(
    3, 1,
    figsize=(5.5, 6),
    sharex=True
)

box_width = 0.09
within_group_gap = 0.006
between_group_gap = 0.50

box_info = []

for setting in settings_all:
    for profile in profiles_order:
        box_info.append((setting, profile))

n_boxes = len(box_info)

group_width = n_boxes * box_width + (n_boxes - 1) * within_group_gap
group_spacing = group_width + between_group_gap

x_group = np.arange(len(buildings_order)) * group_spacing

offsets = (
    np.arange(n_boxes) * (box_width + within_group_gap)
    - group_width / 2
    + box_width / 2
)

for ax, variable,subfig in zip(axes, ['Tcore', 'co', 'sweatloss'],subfigs):

    df_var = heat_response_long_df[
        heat_response_long_df['variable'] == variable
    ]

    box_data = []
    box_positions = []
    box_colors = []
    box_alphas = []

    for b_idx, building in enumerate(buildings_order):

        for offset, (setting, profile) in zip(offsets, box_info):

            values = df_var[
                (df_var['building'] == building) &
                (df_var['setting'] == setting) &
                (df_var['profile'] == profile)
            ]['value'].dropna()

            if values.empty:
                continue

            box_data.append(values)
            box_positions.append(x_group[b_idx] + offset)
            box_colors.append(settings_color[setting])
            box_alphas.append(profile_alpha[profile])

    bp = ax.boxplot(
        box_data,
        positions=box_positions,
        widths=box_width,
        patch_artist=True,
        showfliers=False,
        whis=(0, 100),
        medianprops=dict(color='black', linewidth=0.8),
        whiskerprops=dict(color='dimgray', linewidth=0.8),
        capprops=dict(color='dimgray', linewidth=0.8),
        boxprops=dict(linewidth=0.7)
    )

    for patch, color, alpha in zip(bp['boxes'], box_colors, box_alphas):
        patch.set_facecolor(color)
        patch.set_alpha(alpha)
        patch.set_edgecolor('none')

    ax.set_ylabel(
        variables[variable],
        fontweight='bold'
    )

    ax.grid(
        axis='y',
        linestyle='--',
        linewidth=0.6,
        color='lightgray',
        zorder=0
    )

    ax.tick_params(axis='both')

    plt.text(0, 1.05, subfig, transform=ax.transAxes, fontsize=10, weight='bold')

# -------------------------------------------------
# X-axis
# -------------------------------------------------

axes[-1].set_xticks(x_group)
axes[-1].set_xticklabels(
    [building_labels[b] for b in buildings_order],
    rotation=0
)

axes[-1].set_xlabel('Housing type', fontweight='bold')


# -------------------------------------------------
# Legends
# -------------------------------------------------

strategy_handles = [
    Patch(
        facecolor=settings_color[setting],
        edgecolor='none',
        label=strategy_labels_all[setting]
    )
    for setting in settings_all
]

profile_handles = [
    Patch(facecolor='gray', alpha=profile_alpha['Young'], edgecolor='none', label='Young'),
    Patch(facecolor='gray', alpha=profile_alpha['Old'], edgecolor='none', label='Old')
]

fig.legend(
    handles=strategy_handles,
    title='Scenario',
    frameon=False,
    loc='lower center',
    bbox_to_anchor=(0.3, 0),
    ncol=2
)

fig.legend(
    handles=profile_handles,
    title='Age group',
    frameon=False,
    loc='lower center',
    bbox_to_anchor=(0.75, 0),
    ncol=1
)


# -------------------------------------------------
# Layout and save
# -------------------------------------------------

plt.tight_layout(rect=[0, 0.08, 1, 1])

plt.savefig(
    path_figures + 'Figure_actual_heat_response_boxplot_by_housing',
    dpi=300,
    transparent=False,
    bbox_inches='tight'
)

plt.show()


















# =============================================================================
# STATISTICAL ANALYSIS DATASET
# Convert model outputs to long format at 10-min resolution
# =============================================================================


# -------------------------------------------------
# 1) Analysis settings
# -------------------------------------------------

stat_variables = ['Tcore', 'co', 'sweatloss']


# -------------------------------------------------
# 2) Resample each physiological outcome to 10 min
# -------------------------------------------------

long_dfs = []

for variable in stat_variables:

    # Extract first outage day
    df = model_results[variable].copy()
    df.index = pd.to_datetime(df.index)

    # Use [start, end) so midnight of July 21 is NOT included
    df = df.loc[
        (df.index >= start_analysis) &
        (df.index < end_analysis)
    ]

    # Aggregate 1-min model output to 10-min intervals
    df_10min = df.resample('10min').median()

    # Wide -> long
    df_long = (
        df_10min
        .rename_axis('datetime')
        .reset_index()
        .melt(
            id_vars='datetime',
            var_name='simulation_id',
            value_name=variable
        )
    )

    long_dfs.append(df_long)


# -------------------------------------------------
# 3) Merge Tcore, CO, and sweat loss
# -------------------------------------------------

master_long = long_dfs[0]

for df in long_dfs[1:]:

    master_long = master_long.merge(
        df,
        on=['datetime', 'simulation_id'],
        how='inner'
    )


# -------------------------------------------------
# 4) Parse simulation metadata
# -------------------------------------------------

master_long[
    ['setting', 'building', 'profile']
] = master_long['simulation_id'].str.split(
    '-',
    expand=True
)


# -------------------------------------------------
# 5) Create trajectory ID
# -------------------------------------------------

# Explicit identifier for the independent simulation trajectory
master_long['series_id'] = master_long['simulation_id']


# -------------------------------------------------
# 6) Create time variables for R
# -------------------------------------------------

# Minutes elapsed since beginning of outage
master_long['time_min'] = (
    master_long['datetime'] - start_analysis
).dt.total_seconds() / 60

master_long['time_min'] = master_long['time_min'].astype(int)

# Sequential 10-min time step: 0, 1, ..., 143
master_long['time_step'] = (
    master_long['time_min'] / 10
).astype(int)


# -------------------------------------------------
# 7) Organize columns
# -------------------------------------------------

master_long = master_long[
    [
        'datetime',
        'time_min',
        'time_step',
        'simulation_id',
        'series_id',
        'setting',
        'building',
        'profile',
        'Tcore',
        'co',
        'sweatloss'
    ]
]


# -------------------------------------------------
# 8) Sort
# -------------------------------------------------

master_long = master_long.sort_values(
    ['series_id', 'datetime']
).reset_index(drop=True)


# -------------------------------------------------
# 9) Inspect
# -------------------------------------------------

print(master_long.head())
print(master_long.shape)

print("\nNumber of trajectories:")
print(master_long['series_id'].nunique())

print("\nTime points per trajectory:")
print(master_long.groupby('series_id').size().value_counts())



master_long.to_csv(
    path_figures + 'HeatStrain_10min_long.csv',
    index=False,
    float_format='%.6f',
    encoding='utf-8-sig'
)





# =============================================================================
# Setting aside control dataset from this master long
# =============================================================================

control_long = (
    master_long[
        master_long['setting'] == 'control'
    ]
    .copy()
    .reset_index(drop=True)
)

print(control_long.shape)

print(
    control_long
    .groupby(['building', 'profile'])
    .size()
)
control_long.to_csv(
    path_figures + 'HeatStrain_control_10min_long.csv',
    index=False,
    float_format='%.6f',
    encoding='utf-8-sig'
)




# =============================================================================
# OBJECTIVE 2
# Intervention minus matched control trajectories
# =============================================================================


outcomes = ['Tcore', 'co', 'sweatloss']

delta_dfs = []

for building in buildings_list:

    start_strategy = pd.to_datetime(start_strategies[building])

    for profile in profiles_list:

        # Matched control trajectory
        control = master_long[
            (master_long['setting'] == 'control') &
            (master_long['building'] == building) &
            (master_long['profile'] == profile) &
            (master_long['datetime'] >= start_strategy)
        ][['datetime'] + outcomes].copy()

        control = control.rename(columns={
            outcome: f'{outcome}_control'
            for outcome in outcomes
        })

        for setting in intervention_settings:

            # Intervention trajectory
            intervention = master_long[
                (master_long['setting'] == setting) &
                (master_long['building'] == building) &
                (master_long['profile'] == profile) &
                (master_long['datetime'] >= start_strategy)
            ][['datetime'] + outcomes].copy()

            # Match intervention and control by time
            matched = intervention.merge(
                control,
                on='datetime',
                how='inner'
            )

            # Intervention - control
            for outcome in outcomes:
                matched[f'delta_{outcome}'] = (
                    matched[outcome]
                    - matched[f'{outcome}_control']
                )

            # Metadata
            matched['setting'] = setting
            matched['building'] = building
            matched['profile'] = profile
            matched['series_id'] = f'{setting}-{building}-{profile}'
            matched['start_strategy'] = start_strategy

            # Time since intervention
            matched['time_since_intervention_min'] = (
                (matched['datetime'] - start_strategy)
                .dt.total_seconds() / 60
            ).astype(int)

            matched['intervention_time_step'] = (
                matched['time_since_intervention_min'] / 10
            ).astype(int)

            delta_dfs.append(matched)


# Combine all trajectories
intervention_delta_long = pd.concat(
    delta_dfs,
    ignore_index=True
)


# Organize columns
intervention_delta_long = intervention_delta_long[
    [
        'datetime',
        'time_since_intervention_min',
        'intervention_time_step',
        'series_id',
        'setting',
        'building',
        'profile',
        'start_strategy',

        'Tcore',
        'Tcore_control',
        'delta_Tcore',

        'co',
        'co_control',
        'delta_co',

        'sweatloss',
        'sweatloss_control',
        'delta_sweatloss'
    ]
].sort_values(
    ['series_id', 'datetime']
).reset_index(drop=True)
    
    

# Save -------------------------------------------------------------------
intervention_delta_long.to_csv(
    path_figures + 'HeatStrain_intervention_delta_10min_long.csv',
    index=False,
    float_format='%.6f',
    encoding='utf-8-sig'
)



# Quality control and summary-------------------------------------------------


# Number of observations per trajectory
print(
    intervention_delta_long
    .groupby(['setting', 'building', 'profile'])
    .size()
)


# Median effects for comparison with existing descriptive analysis
print(
    intervention_delta_long
    .groupby(['setting', 'building', 'profile'])
    [['delta_Tcore', 'delta_co', 'delta_sweatloss']]
    .median()
)


# Missing values
print(
    intervention_delta_long[
        ['delta_Tcore', 'delta_co', 'delta_sweatloss']
    ].isna().sum()
)


# Intervention effect summary: n + median effects
Intervention_effect_summary_only_medians = (
    intervention_delta_long
    .groupby(['setting', 'building', 'profile'])
    .agg(
        n_10min_values=('delta_Tcore', 'size'),
        delta_Tcore=('delta_Tcore', 'median'),
        delta_co=('delta_co', 'median'),
        delta_sweatloss=('delta_sweatloss', 'median')
    )
)

print(Intervention_effect_summary_only_medians)

Intervention_effect_summary_only_medians.to_csv(
    path_figures + 'Intervention_effect_summary_only_medians.csv',
    float_format='%.6f',
    encoding='utf-8-sig'
)








# =============================================================================
# Time series updated! 
# =============================================================================

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import string
from matplotlib.lines import Line2D
from matplotlib.patches import Patch



# Figure settings
#-------------------------------------------------------------------------------
variables_comparison = {
    'Tcore': 'Core temperature (°C)',
    'co': 'Cardiac output (L/min)',
    'sweatloss': 'Sweat loss (L/h)',
    'Tsk': 'Skin and air temperature (°C)'
}

ylims_comparison = {
    'Tcore': (36.8, 38.4),
    'co': (3.0, 8.8),
    'sweatloss': (0.0, 0.55),
    'Tsk': (27.0, 46.5)
}



# Resting physiological reference values
RESTING_REFERENCES = {
    'Tcore': {
        'Young': (36.7, 37.1),
        'Old': (36.7, 37.1)
    },
    'co': {
        'Young': (4.7, 7.8),
        'Old': (4.2, 7.2)
    },
    'sweatloss': {
        'Young': 0.04,
        'Old': 0.04
    }
}

C_BASELINE_BAND = '#D9D9D9'
C_BASELINE_LINE = '#707070'

SKIN_SETPOINT = 34.5

# Mechanistic explanation colors
C_AIR = 'dimgray'
C_SETPOINT = '#5A8F29'
C_AIR_ABOVE_SKIN = '#FBE3D6'
C_SKIN_ABOVE_SETPOINT = '#E6DDF2'
C_STRATEGY_START = 'red'



#------------------------------------------------------------------------------
# Function to compare two housing types: Young and Old for each
#------------------------------------------------------------------------------

def plot_housing_comparison_timeseries(
    model_results,
    indoor_air_temps,
    buildings,
    variables,
    profiles,
    settings,
    start_analysis,
    end_analysis,
    save_name=None
):

    if len(buildings) != 2:
        raise ValueError(
            "`buildings` must contain exactly two housing types."
        )

    plt.rcParams.update({
        'axes.spines.top': False,
        'axes.spines.right': False,
        'axes.linewidth': 0.6
    })

    # -------------------------------------------------------------------------
    # Grid layout
    # Columns 0–1: first house
    # Column 2: spacer
    # Columns 3–4: second house
    # -------------------------------------------------------------------------

    fig = plt.figure(figsize=(10, 8))

    grid = fig.add_gridspec(
        nrows=len(variables),
        ncols=5,
        width_ratios=[1, 1, 0.18, 1, 1],
        hspace=0.12,
        wspace=0.08
    )

    grid_columns = [0, 1, 3, 4]

    # SFNM Young, SFNM Old, MF_12N Young, MF_12N Old
    column_info = [
        (building, profile)
        for building in buildings
        for profile in profiles
    ]

    axes = np.empty(
        (len(variables), len(column_info)),
        dtype=object
    )

    for row in range(len(variables)):
        for col, grid_col in enumerate(grid_columns):

            sharex_axis = axes[0, 0] if (row > 0 or col > 0) else None
            sharey_axis = axes[row, 0] if col > 0 else None

            axes[row, col] = fig.add_subplot(
                grid[row, grid_col],
                sharex=sharex_axis,
                sharey=sharey_axis
            )

    start_analysis = pd.to_datetime(start_analysis)
    end_analysis = pd.to_datetime(end_analysis)

    # =========================================================================
    # Plot each variable
    # =========================================================================

    for row, (variable, ylabel) in enumerate(variables.items()):

        aux_data = model_results[variable].copy()
        aux_data.index = pd.to_datetime(aux_data.index)
        aux_data = aux_data.loc[start_analysis:end_analysis]

        for col, (building, profile) in enumerate(column_info):

            ax = axes[row, col]
            start_strategy = pd.to_datetime(start_strategies[building])
            
            # Subplot letter in row-major order: a, b, c, d, ...
            panel_number = row * len(column_info) + col
            panel_letter = string.ascii_lowercase[panel_number]
            
            ax.text(
                0.02,
                0.96,
                f'{panel_letter}.',
                transform=ax.transAxes,
                ha='left',
                va='top',
                fontsize=9,
                fontweight='bold',
                color='black',
                zorder=20
            )

            # -----------------------------------------------------------------
            # Resting physiological reference values
            # -----------------------------------------------------------------
            
            if variable in ['Tcore', 'co']:
            
                reference_low, reference_high = (
                    RESTING_REFERENCES[variable][profile]
                )
            
                ax.axhspan(
                    reference_low,
                    reference_high,
                    color=C_BASELINE_BAND,
                    alpha=0.35,
                    linewidth=0,
                    zorder=-2
                )
            
            elif variable == 'sweatloss':
            
                reference_value = RESTING_REFERENCES['sweatloss'][profile]
            
                ax.axhline(
                    reference_value,
                    color=C_BASELINE_LINE,
                    linestyle=':',
                    linewidth=1,
                    zorder=1
                )
    
            # -----------------------------------------------------------------
            # Plot physiological outputs
            # -----------------------------------------------------------------

            for setting in settings:

                tag = f'{setting}-{building}-{profile}'

                if tag not in aux_data.columns:
                    continue

                ax.plot(
                    aux_data.index,
                    aux_data[tag],
                    color=settings_color[setting],
                    linewidth=1,
                    label=strategy_labels[setting]
                )

            # -----------------------------------------------------------------
            # Mechanistic skin-temperature row
            # -----------------------------------------------------------------

            if variable == 'Tsk':

                control_tag = f'control-{building}-{profile}'

                if control_tag in aux_data.columns:

                    control_tsk = aux_data[control_tag].dropna()

                    indoor_air = indoor_air_temps[building].copy()
                    indoor_air.index = pd.to_datetime(indoor_air.index)
                    indoor_air = indoor_air.loc[
                        start_analysis:end_analysis
                    ].dropna()

                    # Align hourly indoor air temperature with the higher-
                    # frequency skin-temperature timestamps for comparisons.
                    combined_index = (
                        control_tsk.index
                        .union(indoor_air.index)
                        .sort_values()
                    )

                    indoor_air_aligned = (
                        indoor_air
                        .reindex(combined_index)
                        .interpolate(
                            method='time',
                            limit_area='inside'
                        )
                        .reindex(control_tsk.index)
                    )

                    valid = indoor_air_aligned.notna()

                    # Control-based mechanistic conditions
                    air_above_skin = (
                        indoor_air_aligned > control_tsk
                    ) & valid

                    skin_above_setpoint = (
                        control_tsk > SKIN_SETPOINT
                    ) & valid

                    ymin, ymax = ylims_comparison['Tsk']

                    # Periods when indoor air is warmer than control Tsk
                    ax.fill_between(
                        control_tsk.index,
                        ymin,
                        ymax,
                        where=air_above_skin,
                        color=C_AIR_ABOVE_SKIN,
                        alpha=0.65,
                        linewidth=0,
                        step='mid',
                        zorder=0
                    )

                    # Periods when control Tsk exceeds model set point
                    ax.fill_between(
                        control_tsk.index,
                        ymin,
                        ymax,
                        where=skin_above_setpoint,
                        color=C_SKIN_ABOVE_SETPOINT,
                        alpha=0.38,
                        linewidth=0,
                        step='mid',
                        zorder=1
                    )

                    # Skin-temperature set point
                    ax.axhline(
                        SKIN_SETPOINT,
                        color=C_SETPOINT,
                        linewidth=1,
                        linestyle='-.',
                        zorder=2
                    )

                    # Plot original hourly indoor air temperature
                    ax.plot(
                        indoor_air.index,
                        indoor_air,
                        color=C_AIR,
                        linewidth=1.2,
                        linestyle='-',
                        zorder=3
                    )

            # -----------------------------------------------------------------
            # Strategy start and common formatting
            # -----------------------------------------------------------------

            ax.axvline(
                start_strategy,
                color=C_STRATEGY_START,
                linestyle=':',
                linewidth=0.9,
                zorder=5
            )

            ax.set_xlim(start_analysis, end_analysis)
            ax.set_ylim(ylims_comparison[variable])

            ax.grid(
                axis='y',
                color='#ECECEC',
                linewidth=0.5,
                zorder=-1
            )

            # Only show y-axis labels and tick labels in first column
            if col == 0:
                ax.set_ylabel(
                    ylabel
                )
            else:
                ax.tick_params(
                    axis='y',
                    labelleft=False
                )

            # Only show time labels on bottom row
            if row != len(variables) - 1:
                ax.tick_params(
                    axis='x',
                    labelbottom=False
                )
            else:
                ax.xaxis.set_major_locator(
                    mdates.HourLocator(
                        byhour=[0, 6, 12, 18]
                    )
                )

                ax.xaxis.set_major_formatter(
                    mdates.DateFormatter('%H')
                )

                ax.set_xlabel(
                    'Time (hour)'
                )

    # =========================================================================
    # Nested column headings
    # =========================================================================

    for col, (_, profile) in enumerate(column_info):
        axes[0, col].set_title(
            profile,
            fontsize=9,
            fontweight='bold',
            pad=5
        )

    # Reserve space before determining housing-title positions
    fig.subplots_adjust(
        left=0.09,
        right=0.99,
        bottom=0.17,
        top=0.90
    )

    fig.canvas.draw()

    for building_index, building in enumerate(buildings):

        first_col = building_index * 2
        second_col = first_col + 1

        left = axes[0, first_col].get_position().x0
        right = axes[0, second_col].get_position().x1
        center = (left + right) / 2

        fig.text(
            center,
            0.95,
            building_labels.get(building, building),
            ha='center',
            va='center',
            fontsize=11,
            fontweight='bold'
        )

    # =========================================================================
    # Legends
    # =========================================================================

    strategy_handles = [
        Line2D(
            [],
            [],
            color=settings_color[setting],
            linewidth=1.5,
            label=strategy_labels[setting]
        )
        for setting in settings
    ]

    mechanism_handles = [
        Line2D(
            [],
            [],
            color=C_AIR,
            linewidth=1.2,
            linestyle='-',
            label='Indoor air temperature'
        ),
        Line2D(
            [],
            [],
            color=C_SETPOINT,
            linewidth=1,
            linestyle='-.',
            label=f'Model skin temperature \ncontrol set point ({SKIN_SETPOINT:.1f}°C)'
        ),
        Patch(
            facecolor=C_AIR_ABOVE_SKIN,
            alpha=0.65,
            edgecolor='none',
            label='Indoor air > skin temperature (control)'
        ),
        Patch(
            facecolor=C_SKIN_ABOVE_SETPOINT,
            alpha=0.38,
            edgecolor='none',
            label='Skin temperature > set point (control)'
        ),
        Line2D(
            [],
            [],
            color=C_STRATEGY_START,
            linewidth=0.9,
            linestyle=':',
            label='Cooling-strategy start'
        )
    ]
    
    baseline_handles = [
    Patch(
        facecolor=C_BASELINE_BAND,
        alpha=0.35,
        edgecolor='none',
        label='Resting reference range'
    ),
    Line2D(
        [],
        [],
        color=C_BASELINE_LINE,
        linestyle=':',
        linewidth=1,
        label='Insensible water loss (0.04 L/h)'
    )
]

    fig.legend(
        handles=strategy_handles + mechanism_handles + baseline_handles,
        loc='lower center',
        bbox_to_anchor=(0.5, 0.018),
        ncol=4,
        frameon=False,
        fontsize=8
    )

    # =========================================================================
    # Save and show
    # =========================================================================

    if save_name is not None:
        plt.savefig(
            path_figures + save_name,
            dpi=400,
            transparent=False,
            bbox_inches='tight'
        )

    plt.show()





# ------------ Main figure—hottest versus coolest HOUSE ----------------------

plot_housing_comparison_timeseries(
    model_results=model_results,
    indoor_air_temps=indoor_air_temps,
    buildings=['SFNM', 'MF_12N'],
    variables=variables_comparison,
    profiles=['Young', 'Old'],
    settings=settings_list,
    start_analysis=start_analysis,
    end_analysis=end_analysis,
    save_name='Figure05.pdf'
)


# ------------ Remaining intermediate houses HOUSE ----------------------

plot_housing_comparison_timeseries(
    model_results=model_results,
    indoor_air_temps=indoor_air_temps,
    buildings=['SF2NM', 'MFS_12S'],
    variables=variables_comparison,
    profiles=['Young', 'Old'],
    settings=settings_list,
    start_analysis=start_analysis,
    end_analysis=end_analysis,
    save_name='FigureSM_AbsStrain_remaining_houses'
)











# # =============================================================================
# # Time series plot OLD
# # =============================================================================

# # ------------------------ HEAT STRAIN BY HOUSING TYPE ------------------------
# def plot_strategy_timeseries(
#     model_results,
#     building_focus,
#     variables,
#     profiles,
#     settings,
#     plot_type='absolute',
#     start_analysis=None,
#     end_analysis=None,
#     save_name=None
# ):
#     fig, axes = plt.subplots(
#         len(variables), len(profiles),
#         figsize=(5, 5),
#         sharex=True,
#         sharey='row'
#     )

#     if len(variables) == 1:
#         axes = np.array([axes])

#     start_strategy = pd.to_datetime(start_strategies[building_focus])

#     for n, (variable, label) in enumerate(variables.items()):
#         aux_data = model_results[variable].loc[start_analysis:end_analysis]

#         for j, profile in enumerate(profiles):
#             ax = axes[n, j]

#             if plot_type == 'delta':
#                 control_tag = f'control-{building_focus}-{profile}'
#                 if control_tag not in aux_data.columns:
#                     continue

#                 control = aux_data[control_tag]
#                 settings_to_plot = [s for s in settings if s != 'control']
#             else:
#                 control = None
#                 settings_to_plot = settings

#             for setting in settings_to_plot:
#                 tag = f'{setting}-{building_focus}-{profile}'
#                 if tag not in aux_data.columns:
#                     continue

#                 y = aux_data[tag] - control if plot_type == 'delta' else aux_data[tag]

#                 ax.plot(
#                     y,
#                     color=settings_color[setting],
#                     lw=1,
#                     label=strategy_labels[setting] if (n == 0 and j == 0) else None
#                 )

#             if plot_type == 'delta':
#                 ax.axhline(0, color='dimgray', lw=0.8, zorder=0)

#             ax.axvline(
#                 start_strategy,
#                 color=type_building[building_focus]['color'],
#                 ls='--',
#                 alpha=1,
#                 linewidth=0.7,
#                 label='Strategy start' if (n == 0 and j == 0) else None
#             )

#             ax.set_xlim(aux_data.index[0], aux_data.index[-1])

#             if profile == 'Young':
#                 if plot_type == 'delta':
#                     unit = label[label.find('('):] if '(' in label else ''
#                     ax.set_ylabel(f'Change {unit}', fontweight='bold')
#                 else:
#                     ax.set_ylabel(label, fontweight='bold')

#             if n == 0:
#                 ax.set_title(profile, fontweight='bold')

#             formating_dates(fig, ax, dates=(n == len(variables) - 1 and j == 0))

#             if n != len(variables) - 1:
#                 ax.tick_params(labelbottom=False)

#             if j != 0:
#                 ax.tick_params(labelleft=False)
            
#             if plot_type  == 'delta':
#                 ax.set_ylim(ylims_delta[variable])
#             else:
#                 ax.set_ylim(ylims_absolute[variable])

#     handles, labels = axes[0, 0].get_legend_handles_labels()
#     fig.legend(
#         handles,
#         labels,
#         bbox_to_anchor=(0.5, -0.015),
#         loc='upper center',
#         ncol=5,
#         frameon=False
#     )

#     if plot_type == 'delta':
#         fig.text(
#             0.32, -0.07, '(+) increased strain',
#             color='crimson',
#             ha='center',
#             va='center',
#             fontsize=8
#         )
#         fig.text(
#             0.68, -0.07, '(-) decreased strain',
#             color='navy',
#             ha='center',
#             va='center',
#             fontsize=8
#         )

#     plt.tight_layout()

#     if save_name is not None:
#         plt.savefig(
#             path_figures + save_name,
#             dpi=300,
#             transparent=False,
#             bbox_inches='tight'
#         )

#     plt.show()




# # Calling the function 
# for building_focus in ['SFNM', 'SF2NM','MF_12N','MFS_12S']:

#     plot_strategy_timeseries(
#         model_results=model_results,
#         building_focus=building_focus,
#         variables=variables,
#         profiles=profiles_list,
#         settings=settings_list,
#         plot_type='absolute',
#         start_analysis=start_analysis,
#         end_analysis=end_analysis,
#         save_name=f'Figure04_{building_focus}_absolute_SM'
#     )

#     plot_strategy_timeseries(
#         model_results=model_results,
#         building_focus=building_focus,
#         variables=variables,
#         profiles=profiles_list,
#         settings=settings_list,
#         plot_type='delta',
#         start_analysis=start_analysis,
#         end_analysis=end_analysis,
#         save_name=f'Figure04_{building_focus}_delta_MAIN'
#     )
    
    
# # -------------------Plotting intemediate variables for reference ------------------------
    
#     # Time series: skin temperature, dry heat exchange, latent heat loss

# variables_heat_exchange = {
#     'Tsk': 'Mean skin temperature (°C)',
#     'dryHeat': 'Sensible heat transfer from skin (W)',
#     'latentHeat': 'Latent heat loss from skin (W)'
# }

# ylims_heat_exchange = {
#     'Tsk': (30, 45),
#     'dryHeat': (-180, 180),
#     'latentHeat': (0, 800)
# }

# profiles = ['Young','Old']
# settings_list = ['control', 'fan', 'fan_with_dousing', 'footImmersion']

# strategy_labels = {
#     'control': 'Control',
#     'fan': 'Fan',
#     'fan_with_dousing': 'Fan + skin dousing',
#     'footImmersion': 'Foot immersion'
# }

# def plot_heat_exchange_timeseries(
#     model_results,
#     building_focus,
#     path_data,
#     indoor_air_temp_col,
#     start_analysis,
#     end_analysis,
#     variables=variables_heat_exchange,
#     profiles=profiles,
#     settings=settings_list,
#     save_name=None
# ):

#     fig, axes = plt.subplots(
#         len(variables),
#         len(profiles),
#         figsize=(6, 5),
#         sharex=True,
#         sharey='row'
#     )

#     if len(variables) == 1:
#         axes = np.array([axes])

#     start_strategy = pd.to_datetime(start_strategies[building_focus])

#     # -------------------------------------------------
#     # Indoor environmental data for selected building
#     # -------------------------------------------------
    
#     # Indoor air temperature for this building
#     indoor_env = pd.read_csv(
#         path_data_3HEAT + 'IndoorHeat_' + building_focus + '_GridPoint_Phoenix.csv',
#         index_col=0,
#         parse_dates=True
#     )
    
#     indoor_air_temp = indoor_env[indoor_air_temp_col].copy()
#     indoor_air_temp.index = pd.to_datetime(indoor_air_temp.index)
#     indoor_air_temp = indoor_air_temp.loc[start_analysis:end_analysis]


#     for n, (variable, label) in enumerate(variables.items()):

#         aux_data = model_results[variable].copy()
#         aux_data.index = pd.to_datetime(aux_data.index)
#         aux_data = aux_data.loc[start_analysis:end_analysis]

#         for j, profile in enumerate(profiles):

#             ax = axes[n, j]

#             for setting in settings:

#                 tag = f'{setting}-{building_focus}-{profile}'

#                 if tag not in aux_data.columns:
#                     continue

#                 ax.plot(
#                     aux_data[tag],
#                     color=settings_color[setting],
#                     lw=1,
#                     label=strategy_labels[setting] if (n == 0 and j == 0) else None
#                 )

#             # Add indoor air temperature only to skin temperature panel
#             if variable == 'Tsk':
#                 ax.plot(
#                     indoor_air_temp,
#                     color='dimgray',
#                     lw=1.2,
#                     linestyle='--',
#                     label='Indoor air temperature' if (n == 0 and j == 0) else None
#                 )

#             if variable in ['dryHeat', 'latentHeat']:
#                 ax.axhline(
#                     0,
#                     color='black',
#                     linestyle=':',
#                     linewidth=0.8,
#                     zorder=0
#                 )

#             ax.axvline(
#                 start_strategy,
#                 color=type_building[building_focus]['color'],
#                 ls='--',
#                 alpha=1,
#                 linewidth=0.7,
#                 label='Strategy start' if (n == 0 and j == 0) else None
#             )

#             ax.set_xlim(pd.to_datetime(start_analysis), pd.to_datetime(end_analysis))
#             ax.set_ylabel(label, fontweight='bold')

#             if variable in ylims_heat_exchange:
#                 ax.set_ylim(ylims_heat_exchange[variable])
#                 ax.set_xlim(start_analysis, end_analysis)

#             if n == 0:
#                 ax.set_title(profile, fontweight='bold')

#             if n == len(variables) - 1:
#                 formating_dates(fig, ax, dates=(j == 0))
#             else:
#                 formating_dates(fig, ax, dates=False)
#                 ax.tick_params(labelbottom=False)

#             if j != 0:
#                 ax.tick_params(labelleft=False)

#             ax.grid(
#                 axis='y',
#                 linestyle='--',
#                 linewidth=0.5,
#                 color='lightgray',
#                 zorder=0
#             )

#     handles, labels = axes[0, 0].get_legend_handles_labels()

#     fig.legend(
#         handles,
#         labels,
#         bbox_to_anchor=(0.5, -0.01),
#         loc='upper center',
#         ncol=3,
#         frameon=False
#     )

#     plt.tight_layout(rect=[0, 0.05, 1, 1])

#     if save_name is not None:
#         plt.savefig(
#             path_figures + save_name,
#             dpi=300,
#             transparent=False,
#             bbox_inches='tight'
#         )

#     plt.show()


# indoor_air_temp_col = 'Ta_C'  # update after checking aux_df.columns

# for building_focus in buildings_list:# ['SFNM', 'MF_12N']:

#     plot_heat_exchange_timeseries(
#         model_results=model_results,
#         building_focus=building_focus,
#         path_data=path_data,
#         indoor_air_temp_col=indoor_air_temp_col,
#         start_analysis=start_analysis,
#         end_analysis=end_analysis,
#         save_name=f'Figure05_heat_exchange_{building_focus}'
#     )



