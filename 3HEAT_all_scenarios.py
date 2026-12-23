# -*- coding: utf-8 -*-
"""
Created on Thu Oct 16 09:47:08 2025

@author: Ankit Joshi, Gisel Guzman translated with ChatGPT from his matlab implementation

This thermoregulation model is based on J.A.J Stolwijk's model published in 1971.
Material properties and other parameters were same as per stolwijk's-1971 model but following things has been modified

(1) Implementation of clothing
(2) Updated heat transfer coefficient values as per Ichihara-1997, and Takahashi-2021 (JOS3 model)
(3) Updated set-point temperatures as per Takahashi-2021 (JOS3 model)
(4) Updated control coefficients as per Takahashi-2021 (JOS3 model)
(5) Updated the blood flow
Convective and radiative heat transfer coefficients are improvised based on latest findings

% % Constants
% k_air = 0.026;      % thermal conductivity of air [W/mÂ·K]
% nu_air = 1.5e-5;     % kinematic viscosity of air [mÂ²/s]
% D = 0.173;            % characteristic body diameter [m]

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

# *****************************************************************************
# Helpers functions for feet water inmersion
# *****************************************************************************
import bisect
# TU Graz / VDI Heat Atlas water properties at p = 1 bar
# Source: "Physical properties of water at the pressure p = 1 bar"
# T [°C], ρ [kg/m³], cp [J/kg·K], β [10^-3/K], λ [W/m·K],
# μ [10^-6 Pa·s], ν [10^-6 m²/s], a [10^-6 m²/s], Pr [-]

_WATER_T_C   = [20.0,   25.0,   30.0,   35.0]
_WATER_RHO   = [998.3,  997.2,  995.8,  994.1]        # kg/m³
_WATER_CP    = [4182.0, 4180.0, 4178.0, 4178.0]       # J/kg·K
_WATER_BETAe3= [0.2067, 0.2586, 0.3056, 0.3488]       # 10^-3 /K
_WATER_K     = [0.5996, 0.6076, 0.6151, 0.6221]       # W/m·K
_WATER_MUe6  = [1002.6, 890.8,  797.7,  719.5]        # 10^-6 Pa·s
_WATER_NUe6  = [1.004,  0.893,  0.801,  0.724]        # 10^-6 m²/s
_WATER_Ae6   = [0.144,  0.146,  0.148,  0.150]        # 10^-6 m²/s
_WATER_PR    = [6.99,   6.13,   5.42,   4.83]         # -

def _lerp(x, x0, x1, y0, y1):
    """Simple linear interpolation."""
    if x1 == x0:
        return y0
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def water_props_tugraz(T_K):
    """
    Water properties at p = 1 bar for ~20°C <= T <= 35°C,
    using TU Graz / VDI table.

    Input:
        T_K : temperature in Kelvin (film temperature)
    Returns (all SI units):
        rho  : density [kg/m³]
        cp   : specific heat [J/kg·K]
        beta : thermal expansion coefficient [1/K]
        k    : thermal conductivity [W/m·K]
        mu   : dynamic viscosity [Pa·s]
        nu   : kinematic viscosity [m²/s]
        a    : thermal diffusivity [m²/s]
        Pr   : Prandtl number [-]
    """
    T_C = T_K - 273.15

    # Clamp to table range (20–35°C) to avoid index errors
    if T_C <= _WATER_T_C[0]:
        i0, i1 = 0, 0
    elif T_C >= _WATER_T_C[-1]:
        i0, i1 = len(_WATER_T_C) - 1, len(_WATER_T_C) - 1
    else:
        # find right bracket
        j = bisect.bisect_right(_WATER_T_C, T_C) - 1
        i0, i1 = j, j + 1

    T0, T1 = _WATER_T_C[i0], _WATER_T_C[i1]

    rho   = _lerp(T_C, T0, T1, _WATER_RHO[i0],    _WATER_RHO[i1])
    cp    = _lerp(T_C, T0, T1, _WATER_CP[i0],     _WATER_CP[i1])
    beta3 = _lerp(T_C, T0, T1, _WATER_BETAe3[i0], _WATER_BETAe3[i1])  # in 10^-3/K
    k     = _lerp(T_C, T0, T1, _WATER_K[i0],      _WATER_K[i1])
    mue6  = _lerp(T_C, T0, T1, _WATER_MUe6[i0],   _WATER_MUe6[i1])
    nue6  = _lerp(T_C, T0, T1, _WATER_NUe6[i0],   _WATER_NUe6[i1])
    ae6   = _lerp(T_C, T0, T1, _WATER_Ae6[i0],    _WATER_Ae6[i1])
    Pr    = _lerp(T_C, T0, T1, _WATER_PR[i0],     _WATER_PR[i1])

    # Convert to full SI units
    beta = beta3 * 1e-3       # [1/K]
    mu   = mue6 * 1e-6        # [Pa·s]
    nu   = nue6 * 1e-6        # [m²/s]
    a    = ae6 * 1e-6         # [m²/s]

    return rho, cp, beta, k, mu, nu, a, Pr

def natconv_vertical_cylinder_water(D, L, T_inf_K, T_s_K):
    """
    Natural convection for a vertical cylinder in water.
    D, L      : cylinder diameter and height [m]
    T_inf_K   : bulk water temperature [K]
    T_s_K     : cylinder surface temperature [K]
    Returns:
        dict with Gr, Ra, Nu, h and fluid properties at film temperature.
    """
    g = 9.81
    delta_T = T_s_K - T_inf_K
    T_film = 0.5 * (T_s_K + T_inf_K)   # film temperature

    rho, cp, beta, k, mu, nu, a, Pr = water_props_tugraz(T_film)

    L_c = L  # vertical cylinder → characteristic length = height

    Gr = g * beta * delta_T * L_c**3 / (nu**2)
    Ra = Gr * Pr

    # Churchill–Chu vertical correlation (valid ~10^-1–10^12) eqn 9.26 in the book of vertical plate
    
    Nu_a = 0.387 * (Ra**(1.0/6.0))
    Nu_b = (0.492/Pr)**(9.0/16.0)
    Nu_c = Nu_a /((1.0 + Nu_b)**(8.0/27.0))
    Nu = (0.825 + Nu_c )**2

    h = Nu * k / L_c

    return {
        "Gr": Gr,
        "Ra": Ra,
        "Nu": Nu,
        "h": h,
        "rho": rho,
        "cp": cp,
        "beta": beta,
        "k": k,
        "mu": mu,
        "nu": nu,
        "a": a,
        "Pr": Pr,
        "T_film_K": T_film
    }

# =============================================================================
# Setting workdir and metadata
# =============================================================================

workdir = 'C:/Users/gguzma20.ASURITE/ASU Dropbox/Gisel Guzman Echavarria/Gisel PhD/Articles/Indoor Heat Paper/Stolkwijk 2024 model/02 3HEAT applications/'
path_data = workdir + 'input/'
path_save = workdir + 'output_3HEAT_all_scenarios/'

buildings = ['SFNM','SF2NM','MF_12N','MFS_12S'] #'SFNM'
settings =  ['fan','fan_with_dousing','footImmersion','control']# ['footImmersion'] #
#settings =  ['fan_with_dousing']
profiles = ['Young','Old']#,'Old']

# building_short = 'SFNM'
# setting = 'control'
# profile = 'Young'
place = 'Phoenix'

for building_short in buildings:
    for setting in settings:
        
        # =============================================================================
        # Setting input data from excel file
        # =============================================================================
        
        #---------------------------- Reading 1H data ---------------------------------
        
        if building_short != 'Outdoor':
            InputData_1H = pd.read_csv(path_data + 'IndoorHeat_'+building_short+"_GridPoint_"+place+'.csv', index_col=0, parse_dates=True)
        elif building_short == 'Outdoor':
            InputData_1H = pd.read_csv(path_data + 'IndoorHeat_'+building_short+"_GridPoint_"+place+'.csv', index_col=1, parse_dates=True)
            InputData_1H = InputData_1H.loc['2006-07-19 00:00:00':'2006-07-26 00:00:00']
        
        
        #Running the model only between some date-times
        InputData_1H = InputData_1H.loc['2006-07-19 16:00:00':'2006-07-21 00:00:00'] # Selecting between 8-h before and day 1 after outage.
        #InputData_1H = InputData_1H.loc['2006-07-19 16:00:00':'2006-07-26 00:00:00'] # Selecting between 8-h before and day 5 after outage.
        
        
        #--------------------- Interpolating data to 1-min resolution------------------
        # #Create new 1-minute time index (the one of the resample 1-min data)
        new_index = pd.date_range(start = InputData_1H.index[0], end = InputData_1H.index[-1],freq='1min')
        InputData = pd.DataFrame(index=new_index)
        
        for col in ['Ta_C','RH']:
            # Get valid values
            valid = InputData_1H[col].dropna()    
            # Convert to seconds since start
            t_ref = valid.index[0]
            t_numeric = (valid.index - t_ref).total_seconds().values
            new_t = (new_index - t_ref).total_seconds().values
            # Interpolate using Akima1DInterpolator
            interpolator = Akima1DInterpolator(t_numeric, valid.values)
            interp_values = interpolator(new_t)    
            InputData.loc[:,col] = interp_values
                
        # ------------------------Setting the other variables----------------------
        InputData.loc[:,'MRT'] = InputData['Ta_C']
        InputData.loc[:,'v_air'] = 0.2
        InputData.loc[:,'time_min'] = range(len(InputData))
        
        #------------------ Scheduling of heat mitigation strategies --------------
        #Temperature threshold
        Tair_behavior = 32 
        #Detecting excedances
        exceed_Tair_behavior = InputData_1H.index[InputData_1H['Ta_C'] > Tair_behavior] #Based on the hourly data to start at a minute 0.
        
        #Setting start times of strategies
        if len(exceed_Tair_behavior) == 0:
            # no exceedance (allways off: no heat-mitigation)
            start_behavior_timestamp = np.nan                   # Never happens
            start_min_behavior  = InputData.iloc[-1]['time_min'] + 1 #take a time after simulation so never happen
        else:
            start_behavior_timestamp = exceed_Tair_behavior[0]                       # Timestamp of first exceedance
            start_min_behavior  = InputData.loc[start_behavior_timestamp, 'time_min']  # minute index at start
            
        # Changes by nightime-bed or day-awake periods ---------------------------------------
        
        InputData['time_of_day'] = InputData.index.hour + (InputData.index.minute / 60)
        
        def label_time_of_day(t):
            if 0 <= t < 6:         return "nighttime-bed"
            elif 6<= t < 22:         return "day-awake"
            elif 22<= t :        return "nighttime-bed"#'18:00-23:59'
            else:         return np.nan
            
        InputData['time_label'] = InputData['time_of_day'].apply(label_time_of_day)
        
        #Setting changes
        InputData.loc[InputData['time_label'] == 'day-awake', 'met'] = 1.5
        InputData.loc[InputData['time_label'] == 'nighttime-bed', 'met'] = 1
            
            
        # =============================================================================
        # Simulation start
        # =============================================================================
        
        for profile in profiles:
            
            name_simulation = '3HEAT_Phoenix_'+setting+'_'+building_short+'_'+profile
            start_simulation_time = time.perf_counter() #this is just a counter to know how much time last the program to run
            
            # =============================================================================
            # The model
            # =============================================================================
            
            # -------------------------------------------------
            # -------------Input parameters--------------------
            # -------------------------------------------------
            dTime = 1.0             # [s]
            start_time = 0.0        # [s]
            end_time = InputData['time_min'].iloc[-1]*60   # [s]
            outputInterval = 60.0   # [s]
        
            # -------------------------------------------------
            # Dousing parameters
            # -------------------------------------------------
            # Three user controls:
            #   dousing_on_period  : duration of each spray-ON phase [s]
            #   dousing_off_period : duration of each no-spray phase [s]
            #   water_applied_rate : spray rate per unit BSA [g/mÂ²/h]
            #                        Default 120 g/mÂ²/h from McKenna et al. (J Appl Physiol 2025):
            #                        20 mL/mÂ² per 10-min interval Ã— 6 = 120 g/mÂ²/h
            #
            # Segments: Head=0, Trunk=1, Arms=2 only (same as fan â€” accessible surfaces)
            #
            if setting == 'fan_with_dousing':
                is_dousing_on = False            # Start as false because the switch is activated later in the code
                dousing             = True       # True = dousing active; False = no dousing
                dousing_on_period   = 20 * 60.0   # [s] CONTROL 1
                dousing_off_period  = 20 * 60.0   # [s] CONTROL 2
                water_applied_rate  = 120.0       # [g/m²/h] CONTROL 3
                
                DOUSING_SEGS = [0, 1, 2]          # Head, Trunk, Arms
                
                #Douzing initialization variables
                # Dousing state â€” must persist across timesteps
                m_free            = np.zeros(6)   # [g] free water on skin surface per segment
                prev_is_dousing_on = False         # phase tracker for transition detection
            else:
                is_dousing_on = False
            # ---------------------------------------------------------------
            # ---- Water basin parameters (feet immersion) ------------------
            # ---------------------------------------------------------------
            if setting == 'footImmersion':
                feet_immersed = False                   # Start as false because the switch is activated later in the code
                V_water_L           = 10.0            # [L]   bucket water volume (1 kg ≈ 1 L)
                m_water             = V_water_L      # [kg]  water mass
                A_basin             = 0.04           # [m²]  water surface area exposed to air (≈20cm dia bucket)
                h_conv_air_water    = 5.0            # [W/m²K] natural convection, air→water surface (basic assumption)
                h_rad_air_water     = 4.5            # [W/m²K] radiation to water surface (basic assumption)
                T_water_initial_C   = 22.0           # [°C]  fresh water temperature
                immersion_period    = 30 * 60        # [s]   30 min immersion
                rest_period         = 30 * 60        # [s]   30 min rest (fresh water replaces basin)
            
                # State variables — updated inside the loop
                T_water_K                 = T_water_initial_C + 273.15  # [K] water temperature
                time_in_current_immersion = 0.0   # [s] time elapsed in the current immersion bout
                feet_were_immersed_prev   = False  # immersion flag from previous time-step (transition detection)
            else:
                feet_immersed = False        
            # -------------------------------------------------
            # -------------Clothing input----------------------
            # -------------------------------------------------
            # BY DEFAULT: Head, Trunk, Arms, Hands, Legs, Feet
            #Rc_cl_default = np.array([0.1271, 0.1271, 0.1271, 0.1271, 0.1271, 0.1271])   # [m^2 K/W] clothing thermal resistance for individual segment:Head, Trunk, Arms, Hands, Legs, Feet
            #Re_cl_default = np.array([20.3,   20.3,   20.3,   20.3,   20.3,   20.3  ])   # [m^2 Pa/W] clothing evaporative resistance for individual segment:Head, Trunk, Arms, Hands, Legs, Feet 
            
            #Summer shorts and shirt Icl = 0, and Re_cl = 10; Based on entry 5 on page 81 of ISO 9920 standard
            # --- Define constants that are not in Excel ---
            # SMALLCOMBE 2022: Head, Trunk, Arms, Hands, Legs, Feet
            Rc_cl_shorts_shirt = np.array([0, 0.054, 0, 0, 0.054, 0.054]) #[m2·K/W]
            Re_cl_shorts_shirt = np.array([0, 9.4, 0, 0, 9.4, 9.4])       #[m2·Pa/W]
            
            #Office clothing spin
            Rc_cl_office = np.array([0.000, 0.127, 0.093, 0.000, 0.083, 0.071]) # [m2·K/W]
            Re_cl_office = np.array([0.0, 19.2, 20.8, 0.0, 25.0, 48.8]) # [Pa·m2/W]
            
        
            # -------------------------------------------------
            # -------------Other parameters--------------------
            # -------------------------------------------------
            P_atm = 101325.0                 # [Pa]
            L_c = 16.5 / (P_atm / 101325.0)  # [K/kPa] (original scalar; later recomputed) Lewis coefficient (script scales by 1/1000 to mix with Pa).
            
            # Aging parameters
            Height = 1.81 #[m]
            Mass =  74.4 # [kg]
            Age_young = 30 #[Years]
            Age_old = 70 #[Years]
            Q_bm_standar_total = (88.362 + (479.9 * Height) + (13.397*Mass) - (5.677*Age_young))*0.048 #Modified Harris–Benedict formulation
            Q_bm_old_total = (88.362 + (479.9 * Height) + (13.397*Mass) - (5.677*Age_old))*0.048  #Modified Harris–Benedict formulation
            
                
            if profile == 'Young':
                AGci = 1 # [-] Aging factor of the cardiac index for age 20-40s
                AG_dilat   = np.array([1,1,1,1,1,1])# [-] Aging factors of vasodilation in given segment
                AG_sweat   = np.array([1,1,1,1,1,1])# [-] Aging factors of sweating in given segment
                AG_qbm = 1
            
            
            elif profile == 'Old':
                AGci = 0.7 #[-] Aging factor of the cardiac index for age 70s-
                AG_dilat   = np.array([0.91, 0.407, 0.47, 0.47, 0.31, 0.31])# [-] Aging factors of vasodilation in given segment
                AG_sweat   = np.array([0.69, 0.494, 0.75, 0.75, 0.40, 0.40])# [-] Aging factors of sweating in given segment 
                AG_qbm = (Q_bm_old_total/Q_bm_standar_total)
                
            # -------------------------------------------------
            # ----------Thermal properties---------------------
            # -------------------------------------------------
            # Node order per segment (0-based in Python):
            # core = 4*i+0, muscle = 4*i+1, fat = 4*i+2, skin = 4*i+3  for i in [0..5]
            # Central blood pool is index 24
            # Heat capacitance [J/K] (length 25) in original.ref kcal.C
            C = np.array([
                9288.48,  1380.72,  920.48,  1004.16,   # Head
                41086.88, 67571.6,  17782.0, 5062.64,   # Trunk
                5899.44,  12719.36, 2426.72, 1799.12,   # Arms
                585.76,   251.04,   376.56,  711.28,    # Hands
                17740.16, 38367.28, 5983.12, 4518.72,   # Legs
                962.32,   251.04,   543.92,  920.48,    # Feet
                9414.00                                    # Central blood
            ], dtype=float)
            
            # Basal metabolic heat generation [W] (length 25)
            Q_bm_standar = np.array([
                14.93, 0.12, 0.13, 0.09,     # Head
                52.78, 5.82, 2.48, 0.47,     # Trunk
                0.81,  1.10, 0.20, 0.15,     # Arms
                0.09,  0.23, 0.03, 0.06,     # Hands
                2.59,  3.33, 0.50, 0.37,     # Legs
                0.15,  0.02, 0.05, 0.08,     # Feet
                0.00                         # Central blood
            ], dtype=float)
            Q_bm =  AG_qbm * Q_bm_standar
            
            # Basal effective blood flow [l/h] (length 25)
            BFB_base = np.array([
                45.00,  0.12, 0.13, 1.44,    # Head
                210.00, 6.00, 2.56, 2.10,    # Trunk
                0.84,   1.14, 0.20, 0.50,    # Arms
                0.10,   0.24, 0.04, 2.00,    # Hands
                2.69,   3.43, 0.52, 2.85,    # Legs
                0.16,   0.02, 0.05, 3.00,    # Feet
                0.00                         # Central blood
            ], dtype=float)
            BFB = BFB_base * AGci
            
            # Thermal conductance between j and j+1 [W/K] (length 25)
            TC = np.array([
                1.605,  13.258, 16.049, 0.000,  # Head
                1.593,  5.524,  23.027, 0.000,  # Trunk
                1.396,  10.351, 30.471, 0.000,  # Arms
                6.397,  11.223, 11.514, 0.000,  # Hands
                10.467, 14.421, 74.432, 0.000,  # Legs
                16.282, 20.585, 16.398, 0.000,  # Feet
                0.000                            # Central blood
            ], dtype=float)
            
            # T_set as per JOS3 [K] (length 25)
            T_set = np.array([
                310.61, 308.69, 308.58, 308.35,  # Head
                310.18, 309.57, 308.87, 307.93,  # Trunk
                309.29, 307.86, 307.69, 307.34,  # Arms
                308.20, 308.17, 307.67, 307.59,  # Hands
                309.81, 309.29, 308.46, 307.25,  # Legs
                307.89, 307.78, 307.46, 307.39,  # Feet
                310.49                           # Central blood
            ], dtype=float)
            
            # T_set_C = 
            # array([37.46, 35.54, 35.43, 35.2 ,
            # 37.03, 36.42, 35.72, 34.78,
            # 36.14,  34.71, 34.54, 34.19, 
            # 35.05, 35.02, 34.52, 34.44,
            # 36.66, 36.14, 35.31, 34.1 ,
            # 34.74, 34.63, 34.31, 34.24, 
            # 37.34])
            
            
            # -------------------------------------------------
            # ------Model constants & distribution factors------
            # -------------------------------------------------
            # segment order: Head, Trunk, Arms, Hands, Legs, Feet
            SA    = np.array([0.133, 0.680, 0.254, 0.095, 0.597, 0.130])   # [m^2] Surface area of body segments
            DF_work = np.array([0.000, 0.300, 0.080, 0.010, 0.600, 0.010]) # [-] Distributuion factor of total work done by muscles in given segment 
            DF_TR   = np.array([0.0695,0.4935,0.0686,0.1845,0.1505,0.0334])# [-] Distributuion factor of skin thermoreceptor in given segment
            DF_VD   = np.array([0.1320,0.3220,0.0950,0.1210,0.2300,0.1000])# [-] Distributuion factor of VD in given segment
            DF_VC   = np.array([0.0500,0.1500,0.0500,0.3500,0.0500,0.3500])# [-] Distributuion factor of VC in given segment
            DF_SW   = np.array([0.0810,0.4810,0.1540,0.0310,0.2180,0.0350])# [-] Distributuion factor of SW in given segment (fractional distribution of sweat glands over different body segments,  described in SM Joshi 2024)
            DF_SH   = np.array([0.0200,0.8500,0.0500,0.0000,0.0700,0.0000])# [-] Distributuion factor of shivering heat generation by muscles in given segment
            
            
            
            
            #Python initialization setting up space----------------------------------------
            # Pre-size output arrays (max number of rows we’ll store, they are time series)
            numOutputRows = int(np.floor((end_time - start_time) / outputInterval)) + 1
            TimeStamp = np.zeros(numOutputRows)  # [s]
            
            T_output = np.zeros((numOutputRows, 25)) #Temperature at each node
            w_sk_output = np.zeros((numOutputRows, 1))
            Q_storage_output = np.zeros((numOutputRows, 1))
            T_ms_output = np.zeros((numOutputRows, 1))
            BF_skin_output  = np.zeros((numOutputRows, 1))
            CO_output = np.zeros((numOutputRows, 1))
            Skin_wettedness_output = np.zeros((numOutputRows, 6))
            BF_output = np.zeros((numOutputRows, 24))
            SweatLoss_output = np.zeros((numOutputRows, 6))
            Total_WaterLoss_output = np.zeros((numOutputRows, 1))
            Total_SweatLoss_output = np.zeros((numOutputRows, 1))
            
            Qsk_latent_total_output = np.zeros((numOutputRows, 1))
            Qsk_sensible_total_output = np.zeros((numOutputRows, 1))
            SHL_sk_output = np.zeros((numOutputRows, 6))
            LHL_sk_output = np.zeros((numOutputRows, 6))
            THL_sk_output = np.zeros((numOutputRows, 6))
            RES_output = np.zeros((numOutputRows, 1))
            
            Tair_output = np.zeros((numOutputRows, 1))
            MRT_output = np.zeros((numOutputRows, 1))
            RH_air_output = np.zeros((numOutputRows, 1))
            To_output = np.zeros((numOutputRows, 6))
            To_mean_output = np.zeros((numOutputRows, 1))
            v_air_output = np.zeros((numOutputRows, 1))
            met_output = np.zeros((numOutputRows, 1))
            
            if  (setting == 'fan_with_dousing' or setting == 'dousing'):
                WRMS_output     = np.zeros((numOutputRows, 1))  # free water mass per segment [g]
                CLDS_output      = np.zeros((numOutputRows, 1))  # effective wettedness per segment [-]
                
                # Dousing output arrays
                m_free_output     = np.zeros((numOutputRows, 6))  # free water mass per segment [g]
                w_eff_output      = np.zeros((numOutputRows, 6))  # effective wettedness per segment [-]
    
            
            if setting == 'footImmersion':
                h_feet_water_output =np.zeros((numOutputRows, 1))
                T_water_output        = np.zeros((numOutputRows, 1))   # [°C] water temperature
                Q_feet_to_water_output = np.zeros((numOutputRows, 1))  # [W] heat from feet to water
                Q_air_to_water_output  = np.zeros((numOutputRows, 1))  # [W] heat from air to water
                
            #Tracking on-off strategies
            fan_on_output = np.zeros((numOutputRows, 1))  # spray schedule: 1=ON, 0=OFF
            dousing_on_output = np.zeros((numOutputRows, 1))  # 1=ON, 0=OFF
            feet_immersed_output = np.zeros((numOutputRows, 1))  # 1=ON, 0=OFF
                
            # -------------------------------------------------
            # ------------Initialization------------------------
            # -------------------------------------------------
            numTimeSteps = int(round((end_time - start_time) / dTime)) + 1 #number of time steps
            resultIndex = 0 #Counter for result storageH
            T = T_set.copy()               # Start at set point [K] (temperatures at time 0)
            timeArray = np.zeros(numTimeSteps)  # time [s]
            SA_total = SA.sum() #Total surface area in [m^2]
            
            time_input = InputData['time_min']*60 #convert time to [s]
            
            # -------------------------------------------------
            # ----Time loop (Euler forward integration)--------
            # -------------------------------------------------
            for stepIndex in range(numTimeSteps):
                currentTime = start_time + stepIndex * dTime #Time step for the current loop [s]
            
                # --- Find last defined time <= current time ---
                # Note: MATLAB find(..., 'last') returns 1-based index; Python uses 0-based.
                le_indices = np.where(time_input.values <= currentTime)[0]
                if le_indices.size == 0:
                    min_simulation = 0  # before first defined time -> use first row (0-based)
                else:
                    min_simulation = le_indices[-1]  # last index where time_input <= currentTime
                
                if currentTime % (3*60*60) == 0 : #To print every 3 hours
                    print(f"Iteration {currentTime}: in min {min_simulation} {str(time_input.loc[time_input == min_simulation*60].index[-1])} time_input Progress update!")    
                
                
                #Notice If somehow I want the closest time to the measurement I could use
                #idt = int(np.nanargmin(np.abs(time_input - currentTime)))
                
                
                # ---------- Environmental | Activity | position schedule:  ------------------------
                T_air = InputData.iloc[min_simulation]['Ta_C'] # [°C] Air temperature
                MRT   = InputData.iloc[min_simulation]['MRT']   # [°C] Mean radiant temperature 
                v_air = InputData.iloc[min_simulation]['v_air'] # [m/s] Air velocity
                RH_air= InputData.iloc[min_simulation]['RH']/100. # [-] Air humidity (relative humidity fraction)
                met   = InputData.iloc[min_simulation]['met'] # [met] Work/metabolic rate [met] 
                posture = "sitting" #Posture
                
                #overriding dousing and feet inmersion if person in bed
                in_bed = InputData.iloc[min_simulation]['time_label'] == 'nighttime-bed'
                    
                
                #---------- Clothing setup  ----------------------------------------
                Rc_cl = Rc_cl_shorts_shirt #[m2·K/W]
                Re_cl = Re_cl_shorts_shirt #[m2·Pa/W]
                        
            
                # ----------------- Processing environmental parameters -------------------
                T_air_K = T_air + 273.15 #Converting to kelvin
                MRT_K = MRT + 273.15     #Converting to kelvin
            
                # Saturation pressure of water vapor in air [Pa]
                Psat_air = np.exp(77.3450 + 0.0057 * T_air_K - 7235.0 / T_air_K) / (T_air_K ** 8.2) #[Pa] Saturation pressure of water vpour in air 
                P_air = RH_air * Psat_air                       # [Pa] Actual pressure of water vapour in air
                P_atm = 101325.0                                # [Pa] Atmospheric pressure (This is sea level pressure)
                L_c = (16.5 / (P_atm / 101325.0)) / 1000.0      # [-] Lewis coefficient (kPa^-1*K, used as scalar)
                
                #--------Identify skin node temperatures in the current time (K) ----------
                T_sk = np.zeros(6)
                for i in range(6):
                    skin_idx = 4 * i + 3    #To identify the skin nodes [-]
                    T_sk[i] = T[skin_idx]   #Skin temperature [deg C]
            
                # -------------------------------------------------
                # -----setting parameters to heat transfer to environment-----------
                # -------------------------------------------------
                #--------------------- Heat transfer coefficients -------------------------
                if v_air >= 0.2: # Forced convection, standing
                    is_fan_on = False
                    #BY default:
                    # hc_a = np.array([15.00, 13.67, 17.00, 20.00, 15.02, 15.10]) #[Head, Trunk, Arms, Hands, Legs, Feet]
                    # hc_b = np.array([0.62,  0.57,  0.60,  0.60,  0.68,  0.62 ]) #[Head, Trunk, Arms, Hands, Legs, Feet]
                    
                    #For Smallcombe 2022:
                    hc_a = np.array([3.20, 8.1, 11.09, 14.40, 11.10, 12.00])    #[Head, Trunk, Arms, Hands, Legs, Feet]
                    hc_b = np.array([0.97,  0.62,  0.59,  0.55, 0.51,   0.49])  #[Head, Trunk, Arms, Hands, Legs, Feet]
            
                    
                    h_rad = np.array([4.89, 4.26, 4.49, 4.21, 5.08, 6.14])      #Radiation heat transfer coefficients for given body segments [W m^-2 K^-1]
                    h_conv = hc_a * (v_air ** hc_b)                             #Forced convection heat transfer coefficient [W m^-2 K^-1]
                    # print("Forced convection, standing")
                    
                    # ---------Heat Transfer modified by fan use (overwrite for h_conv for heat, trunk and arms)-----------   
                    if (setting == 'fan' or setting == 'fan_with_dousing') and (min_simulation >=  start_min_behavior): # If FAN is on
                        is_fan_on = True
                    
                        fan_velocity = 0.8       # m/s
                        ##############Impact of turbulence intensity and lengthscale###################
                        # Constants
                        k_air = 0.026        # thermal conductivity [W/m·K]
                        nu_air = 1.5e-5      # kinematic viscosity [m²/s]
                        
                        # Inputs
                        D = np.array([0.198, 0.294, 0.100])    # diameters [m] Head, torso, arm
                        v  = fan_velocity                             # air velocity [m/s]
                        TI = 0.50                              # turbulence intensity [%]:value provided by Faisal from med speed
                        Lt = 0.4                               # turbulence length scale [m]: value provided by Faisal from med speed
                        
                        # Reynolds number
                        Re = (D * v) / nu_air
                        
                        # Terms used for HTC eqn
                        term1 = np.sqrt(Re)
                        term2 = 1.07 + 0.015 * TI * term1
                        term3 = (Lt / D) ** (-0.09)
                        
                        # Final convective heat-transfer coefficient
                        h_turb= 0.63 * (k_air / D) * term1 * term2 * term3
                        
                        
                        # Update h_conv:
                        # Replace head, trunk, arms entries with turbulence-adjusted values,
                        # keep hands, legs, feet as in the original correlation.
                        h_conv[0:3] = h_turb
                        # print("Forced convection, standing")
        
                        
                else: # Natural convection
                    is_fan_on = False
                    if (posture == "sitting") and (v_air < 0.2):
                        h_conv = np.array([4.75, 2.49, 3.69, 2.06, 2.98, 2.62]) #Natural convection heat transfer coefficient [W m^-2 K^-1]
                        h_rad  = np.array([4.96, 4.27, 4.59, 4.74, 4.44, 6.36]) #Radiation heat transfer coefficients for given body segments [W m^-2 K^-1]
                        # print("Natural convection, sitting")
                    elif (posture == "supine") and (v_air < 0.2):
                        hc_a = np.array([1.11, 1.21, 1.49, 2.18, 0.67, 0.20]) 
                        hc_b = np.array([0.35, 0.05, 0.70, 0.30, 0.49, 0.62]) #Radiation heat transfer coefficients for given body segments [W m^-2 K^-1]
                        # Natural convection depends on |T_skin - T_air|
                        h_conv = np.zeros(6)
                        for i in range(6):
                            skin_idx = 4 * i + 3
                            h_conv[i] = hc_a[i] * (abs(T[skin_idx] - T_air_K) ** hc_b[i]) #Natural convection heat transfer coefficient [W m^-2 K^-1]
                        h_rad = np.array([5.48, 3.46, 4.52, 4.12, 5.03, 6.09])
                        # print("Natural convection, supine")
                    elif (posture == "standing") and (v_air < 0.2):
                        h_conv = np.array([4.48, 2.91, 3.59, 3.67, 2.53, 2.04]) #Natural convection heat transfer coefficient [W m^-2 K^-1]
                        h_rad  = np.array([4.89, 4.26, 4.49, 4.21, 5.08, 6.14]) #Radiation heat transfer coefficients for given body segments [W m^-2 K^-1]
                        # print("Natural convection, standing")
                    else:
                        # Fallback (shouldn't trigger in your schedule)
                        raise ValueError(f"non-valid combination of {posture} and wind speed.")
            
                #----------------- Heat transfer through clothing -------------------------
                f_cl = 1.00 + 1.81 * Rc_cl                                    # clothing area factor: adjusting the overall heat transfer based on the ratio of the clothed surface area to the nude surface area. 
                h_total = 1.0 / (Rc_cl + 1.0 / (f_cl * (h_conv + h_rad)))     # [W m^-2 K^-1] Total heat transfer coefficient. Reciprocal of (Rc) clothing resistance and air layer resistance
                T_o = (h_conv * T_air_K + h_rad * MRT_K) / (h_conv + h_rad)   # [K] Operative temp 
                
                # -------------------------------------------------
                # ---------- Feet immersion cycling logic ---------
                # -------------------------------------------------
                #NOTE: This values are estimated no matter what but below is modified the 
                if setting == 'footImmersion' and (min_simulation >  start_min_behavior):  #Detecting when the strategy should be on
                    D_feet = 0.035   # example [m]
                    L_feet = 0.48   # example [m]
                    
            
                    cycle_length  = immersion_period + rest_period   # [s] full cycle
                    cycle_phase   = currentTime % cycle_length        # [s] position within cycle
                    feet_immersed = (cycle_phase < immersion_period) and (not in_bed) # True during first 30 min and not in bed (awake)
    
                    # ── Transition detection (rest→immersion OR first-ever activation) ──────
                    # BUG FIX: old code used cycle_phase as 'time_in_water' for the ramp.
                    # On first activation the strategy starts mid-cycle (cycle_phase >> 0),
                    # giving ramp=1 immediately → h jumps from ~10 to ~500 W/m²K → spike.
                    # Fix: time_in_current_immersion always resets to 0 at the start of each
                    # immersion bout (including the very first one), independent of cycle_phase.
                    just_started_immersion = feet_immersed and not feet_were_immersed_prev
                    if just_started_immersion:
                        T_water_K                 = T_water_initial_C + 273.15  # fresh cool water
                        time_in_current_immersion = 0.0                          # restart ramp counter
    
                    # Advance time-in-water counter; reset while feet are out
                    if feet_immersed:
                        time_in_current_immersion += dTime
                    else:
                        time_in_current_immersion  = 0.0
    
                    feet_were_immersed_prev = feet_immersed   # carry forward for next step
    
                    T_feet = T[23]   # [K] feet skin node
    
    
                    #Applying water immersion overriding if a person is in bed (water refresh cycle can continue in parallel as long as times are in 30-minute shifts)
                    if feet_immersed:  # ---- Convection: feet → water ----
                        # ---- Convection: feet → water ----------------------------------------
                        res_wi = natconv_vertical_cylinder_water(
                            D=D_feet, L=L_feet,
                            T_inf_K=T_water_K, T_s_K=T_feet
                        )
                        h_feet_water = res_wi["h"]
    
                        # ── Ramp h from air value to full water value over first 60 s ─────────
                        # Uses time_in_current_immersion (always 0 at start of each bout,
                        # including first activation) — eliminates the first-immersion spike.
                        ramp_duration = 60.0
                        ramp          = min(time_in_current_immersion / ramp_duration, 1.0)
                        h_feet_water  = h_total[5] + ramp * (h_feet_water - h_total[5])
    
                        Q_feet_to_water = h_feet_water * SA[5] * (T_feet - T_water_K)   # [W]
    
                        # ---- Air heating of water surface ------------------------------------
                        Q_air_to_water = (h_conv_air_water + h_rad_air_water) * A_basin * (T_air_K - T_water_K)  # [W]
    
                        # ---- Water temperature ODE (Euler step) -----------------------------
                        rho_w, cp_w, *_ = water_props_tugraz(T_water_K)
                        dT_water  = (Q_feet_to_water + Q_air_to_water) / (m_water * cp_w) * dTime
                        T_water_K = T_water_K + dT_water   # [K] updated water temperature
    
                    else:
                        # Feet in air — no water contact
                        h_feet_water    = 0.0
                        Q_feet_to_water = 0.0
                        Q_air_to_water  = 0.0
    
            
                # -------------------------------------------------
                # ----------Control system signals-----------------
                # -------------------------------------------------
                
                # Error signals estimation
                WRM = np.zeros(25) #Initialize warm array [-]
                CLD = np.zeros(25) #Initialize cold array [-]
                
                ERR = T - T_set    #ERR signal offset from the setpoint temperature [degC]
                WRM = np.maximum(ERR, 0.0)  #Warm signal[-]
                CLD = np.abs(np.minimum(ERR, 0.0)) #Cold signal[-]
            
                # (Integrate pheripheral afferents) Integration of skin thermoreceptor signals
                # ----------------------------------------------------------------------------
                WRM_skin = np.zeros(6)
                CLD_skin = np.zeros(6)
                for i in range(6):
                    skin_idx = 4 * i + 3 #To identify the skin nodes [-]
                    WRM_skin[i] = WRM[skin_idx] * DF_TR[i] # Weighing based on skin receptors[-]
                    CLD_skin[i] = CLD[skin_idx] * DF_TR[i] #Weighing based on skin receptors[-]
                WRMS = WRM_skin.sum() #Integration of skignal from all the zones [-]
                CLDS = CLD_skin.sum() #Integration of skignal from all the zones [-]
            
                # -------------------------------------------------
                # ---------- Dousing cycling logic ---------
                # Dousing phase determination (here so correction feeds VD/VC/SW below)
                # -------------------------------------------------
                if (setting == 'fan_with_dousing') and (min_simulation >=  start_min_behavior): # detecting that strategy should be on
                    douse_cycle    = dousing_on_period + dousing_off_period  # [s]
                    time_in_cycle  = currentTime % douse_cycle               # position in current cycle [s]
                    is_dousing_on  = dousing and (time_in_cycle < dousing_on_period) and not in_bed #overriding dousing if person in bed
                    
                    # Transition flags (used later in dousing module)
                    just_turned_off = prev_is_dousing_on and not is_dousing_on
                          
        
                # (from 1971 this part has elements from: Determination of efferent outflow AND Assign effector output)
                # #1971: A linear form of the weighted value of the skin error signal can be recovered by the use of WARMS - COLDS.
                # ----------------------------------------------------------------------------
            
                # Skin blood flow (This is and update from JOS3 control) -------------------
            
                VD = max( (100.5 * ERR[0]) + (6.4 * (WRMS - CLDS)), 0.0 )    #VD signal JOS3
                VC = max( (-10.8 * ERR[0]) + (-10.8 * (WRMS - CLDS)), 0.0 )  #VC signal JOS3
                
                #Original was 
                #VD = max((117.0 * ERR(1)) + (7.5 * (WRMS - CLDS)),0);%VD signal Stolwijk -1971 [-]  #1971: CDIL*ERROR(l)  + SDIL* (WARMS-COLDS)  +PDIL*WARM(l*)W ARMS
                #VC =max(-5.0 * (ERR(1) + WRMS - CLDS),0);%VC signal Stolwijk -1971 [-] #-CCON * ERROR (1) -SCON* (WARMS - COLDS) + PCON *COLD (1) * COLDS
            
            
                BF_skin = np.zeros(6)
                for i in range(6):
                    skin_idx = 4 * i + 3 #To identify the skin nodes [-]
                    BF_skin[i] = ((1 + (DF_VD[i] * AG_dilat[i]* VD)) / (1.0 + DF_VC[i] * VC)) * BFB[skin_idx] * (2.0 ** (ERR[skin_idx] / 6.0)) #Skin blood flow rate [l h^-1] CORRECTED
                    BF_skin[i] = min(BF_skin[i], 90.0) #Capped to 90 l h^-1
        
                if (setting == 'fan_with_dousing') and (min_simulation >=  start_min_behavior): # detecting that strategy should be on
                    # Minimum BF_skin floor for doused segments during spray-ON
                    # Basis: non-glabrous skin (trunk, arms) shows minimal vasoconstriction
                    # in heat-stressed humans â€” forearm/chest CVC unchanged under sympathetic
                    # stimulation in mildly heated subjects (Saad et al., J Appl Physiol, 2003).
                    # During whole-body hypothermia to 0Â°C, non-glabrous skin retains 69% of
                    # thermoneutral baseline (Potocnik et al., 2018). For a heat-stressed person
                    # with localised spray cooling (core > setpoint, T_air = 47Â°C), reduction
                    # below thermoneutral baseline (BFB[skin_idx]) is not physiologically
                    # appropriate. Floor = BFB[skin_idx] (thermoneutral basal value).
                    # Without this floor: model drives non-glabrous trunk/arm BF to ~9% of
                    # basal (VC=772%), activating shivering via ERR[0] < 0, which spikes CO.
                    if dousing and is_dousing_on:
                        for i in DOUSING_SEGS:
                            skin_idx = 4 * i + 3
                            BF_skin[i] = max(BF_skin[i], BFB[skin_idx])  # floor at thermoneutral basal
            
                #----------------------Shivering-------------------------------------------
                Shivering = 24.36 * (-ERR[0]) * CLDS #Shivering signal
                Q_shiv = DF_SH * Shivering           #Heat generation caused by shivering [W]
            
                #----------------------Sweating--------------------------------------------
                Psat_sk = np.zeros(6)
                for i in range(6):
                    skin_idx = 4 * i + 3 #To identify the skin nodes [-]
                    TskinK = T[skin_idx]
                    Psat_sk[i] = np.exp(77.3450 + 0.0057 * TskinK - 7235.0 / TskinK) / (TskinK ** 8.2) #Saturation pressure of water vapour at skin [Pa]
            
                h_evap = 1.0 / (Re_cl + 1.0 / (f_cl * h_conv * L_c))            # [W m^-2 Pa^-1] Evaporative mass transfer coefficient 
                Q_sweat_max = h_evap * (Psat_sk - P_air) * SA                    # [W] Maximum possible evaporative cooling at skin given environmental and clothing properties
                
                
                SW = max((371.2 * ERR[0]) + (33.64 * (WRMS - CLDS)), 0.0)        # [W], JOS3 SW signal
                #SW = max((320.0 * ERR(1)) + (29.0 * (WRMS - CLDS)),0);%SW signal [W] Stolwijk -1971
            
                Lh_vap_sweat = 2.426e6      #[J·kg]	Enthalpy / heat of vaporization of Sweat heat at 30⁰C.
                m_SW2 = (SW/Lh_vap_sweat)*3600 # sweat secretion rate per segment [l/hr]
                
                Q_sweat_est = np.zeros(6)
                Q_sweat_capped = np.zeros(6)
                Q_sweat = np.zeros(6)
                Skin_wettedness = np.zeros(6)
                m_SW = np.zeros(6)
                m_EV = np.zeros(6)
                
                for i in range(6):
                    skin_idx = 4 * i + 3
                    #First Q_sweat: Cooling purely physiological possibility from sweat rate of the model
                    Q_sweat_est[i] = (DF_SW[i] * AG_sweat[i] * SW) * (2.0 ** (ERR[skin_idx] / 10.0)) #[W] Evaporative heat loss of the skin at each segment as sweating signal response (pag 31 Stolwijk)
                    
                    #Second Q_sweat: checking that this evaporative cooling is realistic and not exceeding Emax
                    Q_sweat_capped[i] = min(Q_sweat_est[i], Q_sweat_max[i]) # [W] Maximum evaporative cooling at skin provided by SW [W] Page 14 in stolwikj, q_try can't be higher than the max Emax
                    
                    m_SW[i] = (Q_sweat_capped[i]/Lh_vap_sweat)*3600 #sweat secretion rate per segment [l/hr]
                    Skin_wettedness[i] = 0.06 + (0.94 * (Q_sweat_capped[i] / Q_sweat_max[i])) if Q_sweat_max[i] > 0 else 0.06 #Skin wettedness [-] Page 14 Stolwijk but accounting that 0.06 of skin wettedness is not related with sweating (it is a baseline).
                    
                    #Evaporative cooling at skin provided by SW [W]
                    
                    #Third Q_sweat (overwritten in matlab code): real evaporative cooling depending on pressure gradient and wind speed (h_evap)
                    Q_sweat[i] = Skin_wettedness[i] * Q_sweat_max[i] # Final evaporative cooling using the estimate skin wettedness
                    m_EV[i] = (Q_sweat[i]/Lh_vap_sweat)*3600 #sweat evaporation rate per segment c[l/hr]
            
                # -------------------------------------------------
                # Dousing (skin-wetting) module -- CONTINUOUS FILM MASS BALANCE (corrected)
                # -------------------------------------------------
                # For doused segments (Head, Trunk, Arms) w_eff[i] replaces the physiological
                # Skin_wettedness[i] in Q_sweat. A free-water film mass m_free[i] [g] is tracked
                # continuously: water is ADDED while the spray is ON (water_applied_rate) and
                # REMOVED by evaporation each step, limited by BOTH the environmental capacity
                # above physiological wettedness AND the water actually present in the film.
                # ON and OFF phases use the same equations -> no fixed residual-film deposit and
                # no jump in evaporation when the spray stops. Runs ONCE per timestep (this block
                # sits OUTSIDE the 6-segment sweating loop).
                # -------------------------------------------------
                if (setting == 'fan_with_dousing') and (min_simulation >=  start_min_behavior): # detecting that strategy should be on
                   w_eff = Skin_wettedness.copy()  # start from physiological; override below
                
                   if dousing:
                       # Continuous free-water film mass balance (replaces the fixed residual-film deposit).
                       # Water is ADDED while the spray is ON and REMOVED by evaporation every step, so the
                       # ON and OFF phases use the same equations: evaporation is limited by the water
                       # actually present in the film, and there is no jump in evaporation when spray stops.
                       for i in DOUSING_SEGS:
                           if is_dousing_on:
                               m_free[i] += (water_applied_rate * SA[i] / 3600.0) * dTime   # [g] water sprayed this step
                           if (m_free[i] > 0.0) and (Q_sweat_max[i] > 0.0):
                               E_extra_pot  = (1.0 - Skin_wettedness[i]) * Q_sweat_max[i]        # [W] evap capacity above physiological
                               Q_film_avail = (m_free[i] / 1000.0) * Lh_vap_sweat / dTime        # [W] limited by water present in film
                               E_free_W     = max(0.0, min(E_extra_pot, Q_film_avail))
                               m_free[i]    = max(0.0, m_free[i] - (E_free_W / Lh_vap_sweat) * 1000.0 * dTime)
                               w_eff[i]     = Skin_wettedness[i] + E_free_W / Q_sweat_max[i]
                           # Override Q_sweat and m_EV for this segment
                           Q_sweat[i] = w_eff[i] * Q_sweat_max[i]
                           m_EV[i]    = (Q_sweat[i] / Lh_vap_sweat) * 3600


                       # Recompute totals
                       m_EV_total             = np.sum(m_EV)
                       Total_sweat_evaporation = m_EV_total
                
                   # Update phase tracker
                   prev_is_dousing_on = is_dousing_on

    
            
                # -------------------------------------------------
                # ----------Heat generation------------------------
                # (Theory from stolwjik 1971: this part of the code has elements of Assign effector output AND calculate heat flows)
                # -------------------------------------------------
                # Effective heat generation by physical activity
                # Q_work is the total heat production as one would determine from the oxygen uptake minus the basal metabolic rate and the caloric equivalent of the external work performed (Pag 27, stolwijk)
               
                Q_total = met * 58.15 * SA_total  #converting the metabolic rate into [W] from [met]
                
                if Q_total - Q_bm.sum() > 0.0:         #The model says first 86.45 W is just maintenance metabolism (resting heat generation).
                    Q_work = (Q_total - Q_bm.sum()) * 0.78 #[W]  Effective heat generated by muscles
                    # The 0.78 should come from muscle efficiency and energy partitioning. 78% of the energy above basal becomes heat (inefficient muscle contraction)
                else:
                    Q_work = 0.0
                Q_work_seg = Q_work * DF_work #[W] muscular work done?
            
                # Effective heat generation and blood flow at each node (from 1971: Assign effector output?)
                # -------------------------------------------------
            
                #(Initialization arrays for differential equation solving)
                Q = np.zeros(25)
                BF = np.zeros(24)  # only 24 tissue nodes; central blood (indice 24) handled separately
                Q_TC = np.zeros(25)
            
                for i in range(6):
                    base = 4 * i
                    # core
                    Q[base + 0] = Q_bm[base + 0]                                           # [W] Basal metabolic heat of core node of each segment
                    BF[base + 0] = BFB[base + 0]                                           # [l h^-1] Total effective blood flow in core node of each segment 
                    # muscle
                    Q[base + 1] = Q_bm[base + 1] + Q_shiv[i] + Q_work_seg[i]               # [W] Basal, work and shivering heat generation at muscle node of each segment 
                    BF[base + 1] = BFB[base + 1] + (Q[base + 1] - Q_bm[base + 1]) / 1.163  # [l h^-1] Total effective blood flow in muscle node of each segment 
                                                                                           # It is assumed that a 1 L/h blood flow rate is required to increase the metabolism by 1.163 W. 
                    # fat
                    Q[base + 2] = Q_bm[base + 2]                                           # [W] Basal metabolic heat of fat node of each segment
                    BF[base + 2] = BFB[base + 2]                                           # [l h^-1] Total effective blood flow in fat node of each segment 
                    # skin
                    Q[base + 3] = Q_bm[base + 3]                                           # [W] Basal metabolic heat at skin node of each segment
                    BF[base + 3] = BF_skin[i]                                              # [l h^-1] Total effective blood flow at skin node of each segment 
        
        
                    # conduction (core->muscle->fat->skin)
                    Q_TC[base + 0] = TC[base + 0] * (T[base + 0] - T[base + 1])            # [W] Conductive heat transfer from core to muscle 
                    Q_TC[base + 1] = TC[base + 1] * (T[base + 1] - T[base + 2])            # [W] Conductive heat transfer from muscle to fat
                    Q_TC[base + 2] = TC[base + 2] * (T[base + 2] - T[base + 3])            # [W] Conductive heat transfer from fat to skin    
                    Q_TC[base + 3] = 0.0                                                   # [W] Conductive heat transfer from environment to skin 
            
                # Effective  heat transfer between central blood node and each segment (Through artery/vein)
                # -------------------------------------------------
                Q_bf = np.zeros(24)
                T_cb = T[24] #Temperature of central blood node
                for j in range(24):
                    Q_bf[j] = 1.163 * BF[j] * (T[j] - T_cb) #Heat transfer by blood flow [W]
            
                # Net heat at tissues
                # -------------------------------------------------
            
                for i in range(6):
                    base = 4 * i
                    seg = i
                    # sensible & latent heat loss from skin used later
                    # Net balances:
                    Q[base + 0] = Q[base + 0] - Q_bf[base + 0] - Q_TC[base + 0] # [W] Net heat gain/loss at core 
                    Q[base + 1] = Q[base + 1] - Q_bf[base + 1] + Q_TC[base + 0] - Q_TC[base + 1] # [W] Net heat gain/loss at muscle 
                    Q[base + 2] = Q[base + 2] - Q_bf[base + 2] + Q_TC[base + 1] - Q_TC[base + 2] # [W] Net heat gain/loss at fat
                    Q[base + 3] = Q[base + 3] - Q_bf[base + 3] + Q_TC[base + 2] - Q_sweat[seg] - (h_total[seg] * (T[base + 3] - T_o[seg]) * SA[seg]) # [W] Net heat gain/loss at skin 
         
                #Foot inmersion modification for heat transfer at skin in feet segment
                if setting == 'footImmersion' and (min_simulation >=  start_min_behavior) and feet_immersed: #If feet Inmersion timing is on!
                    #OLD Q[23] = Q[23] - Q_bf[23] + Q_TC[22]  - (h_feet_water * (T[23] - T_water_K) * SA[seg])
                    Q[23] = (Q[23]
                             + (h_total[5] * (T[23] - T_o[5]) * SA[5])    # remove air term added in loop
                             + Q_sweat[5]                                   # remove sweat (no evap in water)
                             - (h_feet_water * (T[23] - T_water_K) * SA[5]))  # apply water term
                    # else: Q[23] already correctly set by the loop (air heat transfer)        
        
                # Sensible and latent heat loss from skin (for post-processing)
                SHL_sk = np.zeros(6)
                LHL_sk = np.zeros(6)
                THL_sk = np.zeros(6)
                for i in range(6):    
                    skin_idx = 4 * i + 3
                    if setting == 'footImmersion'and (min_simulation >=  start_min_behavior) and i == 5 and feet_immersed:
                        SHL_sk[5] = h_feet_water * (T[23] - T_water_K) * SA[5]   # water-side heat loss
                        LHL_sk[5] = 0.0                                            # no evaporation in water
                    else:
                        SHL_sk[i] = h_total[i] * (T[skin_idx] - T_o[i]) * SA[i]
                        LHL_sk[i] = Q_sweat[i]
                        
                    THL_sk[i] = SHL_sk[i] + LHL_sk[i]
            
                # Respiratory heat loss
                res_sh = 0.0014 * ((34.0 + 273.15) - T_air_K)            # [W] Respiratory sensible heat loss
                res_lh = 0.0173 * (5.87 - (P_air / 1000.0))              # [W] Respiratory latent heat loss
                RES = (res_sh + res_lh) * Q_total                        # [W] Total respiratory heat loss [W]
                # Apply to trunk core (index 4) and central blood
                Q[4] = Q[4] - RES                                        # [W] Net heat at core node of trunk
                Q[24] = Q_bf.sum()  #Net heat at central blood pool [W] - JOS3 #
            
            
                # --------------------------------------------------------------------------
                # Updated temperature based on net heat balance and Capacitance of each node
                # Differential equation solver: Temperature update (Euler explicit fordward integration, like MATLAB code)
                T_new = T + (Q / C) * dTime # [degC] Updated temperature based on net heat balance and Capacitance 
                # --------------------------------------------------------------------------
                
                
                
                # --------------------------------------------------------------------------
                # Post-processing to estimate: 
                # Mean skin temp, wettedness, total evaporative cooling and water loss
                # --------------------------------------------------------------------------
            
                #Arrays to initialize a area weigthed average
                T_ms_parts = np.zeros(6)    
                To_mean_parts = np.zeros(6) 
                w_sk_parts = np.zeros(6)    
                
                for i in range(6):
                    skin_idx = 4 * i + 3
                    T_ms_parts[i] = T_new[skin_idx] * (SA[i] / SA_total)
                    To_mean_parts[i] = T_o[i] * (SA[i] / SA_total)
                    if (setting == 'fan_with_dousing') and (min_simulation >=  start_min_behavior): # detecting that strategy should be on
                        w_sk_parts[i] = w_eff[i] * (SA[i] / SA_total)   # effective wettedness (includes dousing)
                    else: # For other configurations including control
                        w_sk_parts[i] = Skin_wettedness[i] * (SA[i] / SA_total)
                    
                    
                T_ms = T_ms_parts.sum()       # [K] mean skin temperature
                To_mean = To_mean_parts.sum() # [K] mean operating temperature
                w_sk_mean = w_sk_parts.sum()  # [-] mean skin wettedness
            
                Qsk_latent_total = LHL_sk.sum()     # [W] Total latent heat loss from skin
                Qsk_sensible_total = SHL_sk.sum()   # [W] Total sensible heat loss from skin
                CO = BF.sum()                       # [l/h] Cardiac output 
                Q_storage = (Q_total - 0.22* (Q_total - Q_bm.sum()) + Q_shiv.sum() - LHL_sk.sum() - SHL_sk.sum() - RES)  # Heat storage [W]

            
                WaterLoss1 = (Q_sweat_est/Lh_vap_sweat)*3600 #Liquid sweat secretion (weight loss) per segment [l/h]
                WaterLoss2 = np.sum((0.06 * (Q_sweat_max*DF_SW)/Lh_vap_sweat))*3600 #Insensible sweat/water loss (0.06 proportion of skin wettedness) per segment[l/h]
                # WaterLoss2 = 0.06 * (Q_sweat_max[i]/Lh_vap_sweat)*3600 #Insensible sweat/water loss (0.06 proportion of skin wettedness) per segment[l/h]
                WaterLoss3 = ((res_lh*Q_total)/Lh_vap_sweat)*3600 #Respiration water lost [l/h] (water loss through respiration as we respire moist breath out)
            
                Total_WaterLoss = WaterLoss1 + WaterLoss2 + WaterLoss3 # Total water loss of individual segment [l/hr]
                Total_SweatLoss = WaterLoss1 + WaterLoss2 # Total sweat loss of individual segment [l/hr]
                
                sum_waterLoss_total = np.sum(Total_WaterLoss) # Total water loss [l/hr]
                sum_sweatLoss_total = np.sum(Total_SweatLoss) # Total sweat loss [l/hr]
                
                # --------------------------------------------------------------------------
                # Data output settings
                # --------------------------------------------------------------------------
            
                # Data output at interval
                if (currentTime % outputInterval) == 0.0:
                    idx = resultIndex
            
                    TimeStamp[idx] = currentTime #[s]
            
                    # Physiological parameters
                    T_output[idx, :] = T_new - 273.15       # Temperature at each node [degC]
                    w_sk_output[idx, 0] = w_sk_mean         # Mean skin wettedness [-]
                    Q_storage_output[idx, 0] = Q_storage    # Heat storage [W]
                    T_ms_output[idx, 0] = T_ms - 273.15     # Mean skin temperature[degC]
                                                            
                    BF_skin_output[idx,0] =  BF_skin.sum()/SA.sum()  # Skin blood flow [l/hr.m2]
                    CO_output[idx, 0] =  CO/60.                  # Cardiac output [l/min] Converting values from l/h to l/min
                    
                    if (setting == 'fan_with_dousing') and (min_simulation >=  start_min_behavior): # detecting that strategy should be on
                        Skin_wettedness_output[idx, :] = w_eff             # effective wettedness (physio + dousing)
                    else: # For all the other scenarios including control
                        Skin_wettedness_output[idx, :] = Skin_wettedness  # Skin wettedness of individual segment [-]
                        
                    BF_output[idx, :] = BF                  # blod flow to each node [l/hr]
            
                    SweatLoss_output[idx, :] = Total_SweatLoss # Total sweat loss of individual segment [l/hr]
                    
                    Total_WaterLoss_output[idx,0] = sum_waterLoss_total # Total water loss [l/hr]
                    Total_SweatLoss_output[idx,0] = sum_sweatLoss_total # Total sweat loss [l/hr]
            
            
                    # Heat exchange with environment
                    Qsk_latent_total_output[idx, 0] = Qsk_latent_total       #%Total latent heat loss[W]
                    Qsk_sensible_total_output[idx, 0] = Qsk_sensible_total   #Total sensible heat loss[W]
                    SHL_sk_output[idx, :] = SHL_sk                           #Sensible heat loss for individual body segment [W]
                    LHL_sk_output[idx, :] = LHL_sk                           # Latent heat loss for individual body segment [W]
                    THL_sk_output[idx, :] = THL_sk                           # Total heat loss for individual body segment [W]
                    RES_output[idx, 0] = RES                                 # %Respiratory heat loss[W]
            
                    # Environmental / activity
                    Tair_output[idx, 0] = T_air                  #[degC]
                    MRT_output[idx, 0] = MRT                     #[degC]
                    RH_air_output[idx, 0] = RH_air               #[-] fraction
                    To_output[idx, :] = T_o - 273.15              #Operative temperature for individual body segment [degC]
                    To_mean_output[idx, 0] = To_mean - 273.15    #[degC]
                    v_air_output[idx, 0] = v_air                 #[m/s]
                    met_output[idx, 0] = met                     #[met]     
                    
                    
                    if (setting == 'fan_with_dousing' or setting == 'dousing') and (min_simulation >=  start_min_behavior) and is_dousing_on: # detecting that strategy should be on
                        m_free_output[idx, :]     = m_free.copy()          # free water [g] per segment
                        w_eff_output[idx, :]      = w_eff                  # effective wettedness per segment
                        WRMS_output[idx, :]     = WRMS         # free water [g] per segment
                       
                    if setting == 'footImmersion' and (min_simulation >=  start_min_behavior) and feet_immersed:
                        
                        h_feet_water_output[idx,0] = h_feet_water
                        T_water_output[idx, 0]         = T_water_K - 273.15          # [Â°C]
                        Q_feet_to_water_output[idx, 0] = Q_feet_to_water              # [W]
                        Q_air_to_water_output[idx, 0]  = Q_air_to_water               # [W]
                        
                    #Heat mitigation strategies
                    fan_on_output[idx, 0] = float(is_fan_on)#  1=ON, 0=OFF
                    dousing_on_output[idx, 0] = float(is_dousing_on)   #spray schedule: 1=ON, 0=OFF
                    feet_immersed_output[idx, 0] =  float(feet_immersed)  # 1=ON, 0=OFF
            
                    # Increment the result counter
                    resultIndex += 1
            
                # Update for next time step
                T = T_new #[degC]
            
            
            
            # Trim arrays to actual number of rows
            n = resultIndex
            TimeStamp = (TimeStamp[:n] / 60.0)  # minutes
            # -------------------------------------------------
            # ---------Compute NetQ_storage_output-------------
            # -------------------------------------------------
            NetQ_storage_output = np.zeros(n)
            for i in range(n):
                NetQ_storage_output[i] = Q_storage_output[:i+1, 0].sum()
            
            # -------------------------------------------------
            # ---------Write output to Excel-------------------
            # -------------------------------------------------
            # Build DataFrames (pandas needs 2D columns; expand vectors)
            def df_with_time(colname, arr):
                return pd.DataFrame({"TimeStamp": TimeStamp, colname: arr[:n, 0]})
            
            def df_wide(prefix, arr, count):
                cols = {f"{prefix}{i+1}": arr[:n, i] for i in range(count)}
                cols = {"TimeStamp": TimeStamp,"Datetime": new_index, **cols}
                return pd.DataFrame(cols)
            
            sheet1 = pd.DataFrame({
                "TimeStamp": TimeStamp,
                "Datetime": new_index,
                "Mean skin temperature (°C)": T_ms_output[:n, 0],
                "Core temperature (°C)": T_output[:n, 4],  # Trunk core is node #5 in MATLAB (index 4)
                "Skin wettedness (mean) (-)": w_sk_output[:n, 0],
                "CO_output (l/min)": CO_output[:n, 0],
                "Total water loss (l/h)": Total_WaterLoss_output[:n, 0],
                "Total sweat loss (l/h)": Total_SweatLoss_output[:n, 0]
            })
            
            sheet2 = pd.DataFrame({
                "TimeStamp": TimeStamp,
                "Datetime": new_index,
                "Air temperature (°C)": Tair_output[:n, 0],
                "Mean radiant temperature (°C)": MRT_output[:n, 0],
                "Operating temperature (mean) (°C)": To_mean_output[:n, 0],
                "Relative humidity (-)": RH_air_output[:n, 0],
                "Air speed (m/s)": v_air_output[:n, 0],
                "Metabolic rate (met)": met_output[:n, 0]
            })
            
            sheet3 = pd.DataFrame({
                "TimeStamp": TimeStamp,
                "Datetime": new_index,
                "Sensible heat transfer from skin (W)": Qsk_sensible_total_output[:n, 0],
                "Latent heat loss from skin (W)": Qsk_latent_total_output[:n, 0],
                "Respiratory heat loss (W)": RES_output[:n, 0],
                "Total Heat storage (W)": Q_storage_output[:n, 0]
            })
            
            # Local temperature (25 nodes)
            temp_cols = {f"T{i+1} (°C)": T_output[:n, i] for i in range(25)}
            sheet4 = pd.DataFrame({"TimeStamp": TimeStamp,"Datetime": new_index, **temp_cols})
            
            # Skin wettedness per segment (6)
            sheet5 = df_wide("Skin_wettedness seg ", Skin_wettedness_output, 6)
            
            # Sensible heat loss (6)
            sheet6 = df_wide("SHL skin seg ", SHL_sk_output, 6)
            
            # Latent heat loss (6)
            sheet7 = df_wide("LHL skin seg ", LHL_sk_output, 6)
            
            # Blood flow (24)
            sheet8 = df_wide("BF node ", BF_output, 24)
            
            # Sweat loss (6)
            sheet9 = df_wide("Sweat_loss seg ", SweatLoss_output, 6)
            
            # Heat mitigation strategy -scheduled
            sheet10 = pd.DataFrame({
                "TimeStamp": TimeStamp,
                "Datetime": new_index,
                "Fan (1=ON, 0=OFF)": fan_on_output[:n, 0],
                "Dousing (1=ON, 0=OFF)": dousing_on_output[:n, 0],
                "Feet inmersion (1=ON, 0=OFF)": feet_immersed_output[:n, 0],
            })
            
            with pd.ExcelWriter(path_save + name_simulation + "_output.xlsx", engine="openpyxl") as writer:
                sheet1.to_excel(writer, index=False, sheet_name="Summary")
                sheet2.to_excel(writer, index=False, sheet_name="Ambient TCition")
                sheet3.to_excel(writer, index=False, sheet_name="Heat exchange")
                sheet4.to_excel(writer, index=False, sheet_name="Local temperature")
                sheet5.to_excel(writer, index=False, sheet_name="Local skin wettedness")
                sheet6.to_excel(writer, index=False, sheet_name="Local sensible heat loss")
                sheet7.to_excel(writer, index=False, sheet_name="Local latent heat loss")
                sheet8.to_excel(writer, index=False, sheet_name="Local blood flow")
                sheet9.to_excel(writer, index=False, sheet_name="Local sweat rate")
                sheet10.to_excel(writer, index=False, sheet_name="Schedule Strategies")            
            
            
            end_simulation_time = time.perf_counter()
            elapsed_time = (end_simulation_time - start_simulation_time)/60
            print(f"Elapsed time: {elapsed_time:.4f} minutes")
            
            # -------------------------------------------------
            # -------------------Plots--------------------------
            # -------------------------------------------------
            
                
            # =========================
            # Environmental parameters
            # =========================
            
            fig = plt.figure(figsize=(10,7))
            gs = gridspec.GridSpec(3, 2, hspace=0.5)
            
            # 1) Air temperature
            ax = fig.add_subplot(gs[0])
            ax.plot(TimeStamp, Tair_output, linewidth=1.5)
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Air Temperature (°C)")
            ax.set_title("Air Temperature", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            # 2) Mean radiant temperature
            ax = fig.add_subplot(gs[1])
            ax.plot(TimeStamp, MRT_output, linewidth=1.5)
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Mean radiant temperature (°C)")
            ax.set_title("Mean radiant temperature", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            # 3) Relative humidity
            ax = fig.add_subplot(gs[2])
            ax.plot(TimeStamp, RH_air_output, linewidth=1.5)
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Relative humidity (-)")
            ax.set_title("Relative humidity", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            # 4) Air speed
            ax = fig.add_subplot(gs[3])
            ax.plot(TimeStamp, v_air_output, linewidth=1.5)
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Air speed (m/s)")
            ax.set_title("Air speed", fontsize=12)
            ax.grid(True, alpha=0.3)
            
            # 5) Mean operating temperature
            ax = fig.add_subplot(gs[4])
            ax.plot(TimeStamp, To_mean_output, linewidth=1.5)
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Operating temperature (°C)")
            ax.set_title("Operating temperature", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            # 6) Activity levels during the run
            ax = fig.add_subplot(gs[5])
            ax.plot(TimeStamp, met_output, linewidth=1.5)
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Metabolic heat (METs)")
            ax.set_title("Activity level", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            fig.suptitle("Environmental/Activity parameters", fontsize=12,y=0.94)  
            plt.tight_layout(rect=[0, 0, 1, 0.95])
            plt.savefig(path_save + name_simulation + '_Input_data.png',dpi=400,transparent=False,bbox_inches='tight')   
            plt.show()
            
            # =============================================================================
            # Physiological thermal responses
            # ============================================================================= 
            
            fig = plt.figure(figsize=(9,6))
            gs = gridspec.GridSpec(3,2, hspace=0.4)
            
            # 1) Core temperature
            ax = fig.add_subplot(gs[0])
            ax.plot(TimeStamp, T_output[:, 4], linewidth=1.5, label="Core Temperature (Chest)", color = 'Black')
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Temperature (°C)")
            plt.legend(loc=4)
            
            # 2) Skin temperature
            ax = fig.add_subplot(gs[1])
            ax.plot(TimeStamp, T_ms_output, linewidth=1.5, label="Mean Skin Temperature", color = 'Black')
            ax.axhline(34.5, linewidth=1.5, label="34.5°C", color = 'Lightgrey')
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Temperature (°C)")
            plt.legend(loc=3)
            
            # 3) Mean skin wettedness
            ax = fig.add_subplot(gs[2])
            ax.plot(TimeStamp, w_sk_output, linewidth=1.5, label="All body: skin wettedness", color = 'Navy')
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Skin wettedness (-)")
            plt.legend(loc=4)
            
            # 4) Skin blood flow
            ax = fig.add_subplot(gs[3])
            ax.plot(TimeStamp, BF_skin_output, linewidth=1.5, label="All body: Skin blood flow ", color = 'Black')
            ax.set_xlabel("Time (min)")
            ax.set_ylabel(" Skin blood flow (l/h.m2)")
            # 6-8 l/min https://www.mayoclinicproceedings.org/article/S0025-6196(11)61930-7/fulltext
            #Tartarini 2022... 80 L/(hm2)
            
            ax2 = ax.twinx()
            ax2.plot(TimeStamp,CO_output, label="Cardiac output", color = 'Green')
            ax2.set_ylabel("Cardiac output (l/min)")
            
            lines, labels = ax.get_legend_handles_labels()
            lines2, labels2 = ax2.get_legend_handles_labels()
            # Create a single legend using the combined lists
            ax.legend(lines + lines2, labels + labels2)
             
            # 5) Total sweat secreted (and accumulated over time)
            ax = fig.add_subplot(gs[4])
            ax.plot(TimeStamp,Total_WaterLoss_output , linewidth=1.5, label="Total Water loss", color ='Navy') 
            ax.plot(TimeStamp,Total_SweatLoss_output, linewidth=1.5, label="Total Sweat loss", color ='crimson')
            ax.set_ylabel("Liquid loss (l/h)")
            plt.legend(bbox_to_anchor=[1.1,0.4],loc=3)
            ax2 = ax.twinx()
            ax2.plot(TimeStamp,(Total_WaterLoss_output/60).cumsum(), label="Cumulative Water loss", color ='Navy',ls ='--')
            ax2.plot(TimeStamp,(Total_SweatLoss_output/60).cumsum(), label="Cumulative Sweat loss", color ='crimson',ls ='--')
            ax2.set_ylabel("Total liquid loss over time (L)")
            ax.set_xlabel("Time (min)")
            plt.legend(bbox_to_anchor=[1.1,0.6],loc=3)
            
            fig.suptitle("Physiological responses", fontsize=12,y=0.93)
            
            plt.tight_layout(rect=[0, 0, 1, 0.95])
            plt.savefig(path_save + name_simulation + '_Physiological_responses.png',dpi=300,transparent=False,bbox_inches='tight')   
            plt.show()
            
            # ===========================================
            # Heat exchange with the environment (totals)
            # ===========================================
            fig  = plt.figure( figsize=(10, 7))
            gs = gridspec.GridSpec(3, 2, hspace=0.5)
            
            # 1) Sensible heat transfer (skin total)
            ax = fig.add_subplot(gs[0])
            ax.plot(TimeStamp, Qsk_sensible_total_output, linewidth=1.5)
            ax.axhline(0, linewidth=1.5, color = '0.5')
            ax.set_xlabel("Time (min)")
            ax.set_ylabel(" Sensible heat transfer (W)")
            ax.set_title("C+R -Sensible heat transfer", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            # 2) Latent heat transfer (skin total)
            ax = fig.add_subplot(gs[1])
            ax.plot(TimeStamp, Qsk_latent_total_output, linewidth=1.5)
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Latent heat transfer (W)")
            ax.set_title("Emax - Latent heat transfer", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            # 3) Respiratory heat loss
            ax = fig.add_subplot(gs[2])
            ax.plot(TimeStamp, RES_output, linewidth=1.5)
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Respiratory heat loss (W)")
            ax.set_title("Respiratory heat loss", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            # 4) Body heat storage (instantaneous)
            ax = fig.add_subplot(gs[3])
            ax.plot(TimeStamp, Q_storage_output, linewidth=1.5)
            ax.axhline(0, linewidth=1.5, color = '0.5')
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("NetQ_storage_output (W)")
            ax.set_title("NetQ_storage_output", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            fig.suptitle("Heat exchanges", fontsize=12,y=0.94)
            plt.tight_layout(rect=[0, 0, 1, 0.95])
            plt.savefig(path_save + name_simulation + '_Heat_exchanges.png',dpi=300,transparent=False,bbox_inches='tight')   
            plt.show()
            
    
            # ===========================================
            # Heat mitigation strategies (ON-OFF)
            # ===========================================
            fig  = plt.figure( figsize=(10, 7))
            gs = gridspec.GridSpec(3, 2, hspace=0.5)
            
            # 1) FAN
            ax = fig.add_subplot(gs[0])
            ax.plot(TimeStamp, fan_on_output, linewidth=1.5)
            ax.set_ylim(-0.3,1.3)
            ax.axhline(0, linewidth=1.5, color = '0.5')
            ax.set_xlabel("Time (min)")
            ax.set_ylabel(" 1=ON, 0=OFF")
            ax.set_title("Is fan on?", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            # 2) DOUSING
            ax = fig.add_subplot(gs[1])
            ax.plot(TimeStamp, dousing_on_output, linewidth=1.5)
            ax.axhline(0, linewidth=1.5, color = '0.5')
            ax.set_xlabel("Time (min)")
            ax.set_ylim(-0.3,1.3)
            ax.set_ylabel("1=ON, 0=OFF")
            ax.set_title("Is dousing on?", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            # 3) FEET INMERSION
            ax = fig.add_subplot(gs[2])
            ax.plot(TimeStamp, feet_immersed_output, linewidth=1.5)
            ax.axhline(0, linewidth=1.5, color = '0.5')
            ax.set_xlabel("Time (min)")
            ax.set_ylim(-0.3,1.3)
            ax.set_ylabel("1=ON, 0=OFF")
            ax.set_title("Are feet inmersed?", fontsize=8)
            ax.grid(True, alpha=0.3)
            
            
            fig.suptitle("Heat mitigation strategies schedule", fontsize=12,y=0.94)
            plt.tight_layout(rect=[0, 0, 1, 0.95])
            plt.savefig(path_save + name_simulation + '_Heat_mitigation_schedule.png',dpi=300,transparent=False,bbox_inches='tight')   
            plt.show()
            