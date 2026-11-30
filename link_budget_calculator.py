# link_budget_calculator.py
# 星地链路预算核心计算模块（模块级函数，公式与规格书 Prompt.md 完全一致）
import numpy as np

# 常量（已在主程序中定义，但为了独立使用，保留默认值）
EARTH_RADIUS_KM = 6378.137
BOLTZMANN_CONST = 198.60   # dBm/Hz/K

# ---------- 公共函数 ----------
def distance_to_ground_station(altitude, elevation):
    elevation_rad = np.radians(elevation)
    r_earth = EARTH_RADIUS_KM
    r_sat = r_earth + altitude
    distance = np.sqrt(r_sat**2 - (r_earth * np.cos(elevation_rad))**2) - r_earth * np.sin(elevation_rad)
    return distance

def free_space_path_loss(frequency, distance):
    return 92.45 + 20 * np.log10(frequency) + 20 * np.log10(distance)

# ---------- TTC 上行链路 ----------
def calculate_TTC_link_cn0(ground_station_eirp, sat_gt, fspl_db, polarization_loss, atmospheric_loss):
    # 地面站EIRP (dBm) + 卫星G/T (dB/K) - FSL - 极化损耗 - 大气损耗 + 198.6
    return ground_station_eirp + sat_gt - fspl_db - polarization_loss - atmospheric_loss + BOLTZMANN_CONST

def calculate_TTC_link_EbN0(TTC_link_cn0, TTC_rate, TTC_power_split_ratio_Loss):
    return TTC_link_cn0 - 10 * np.log10(TTC_rate) + TTC_power_split_ratio_Loss

def calculate_TTC_link_margin(TTC_link_EbN0, EbN0_BPSK_theory, decoding_loss):
    return TTC_link_EbN0 - EbN0_BPSK_theory - decoding_loss

# ---------- 遥测下行链路 ----------
def calculate_Telemetry_link_cn0(sat_eirp, ground_station_gt, fspl_db, polarization_loss, atmospheric_loss):
    # 卫星EIRP (dBm) + 地面站G/T (dB/K) - FSL - 极化损耗 - 大气损耗 + 198.6
    return sat_eirp + ground_station_gt - fspl_db - polarization_loss - atmospheric_loss + BOLTZMANN_CONST

def calculate_Telemetry_link_EbN0(Telemetry_link_cn0, Telemetry_rate, Telemetry_power_split_ratio_Loss):
    return Telemetry_link_cn0 - 10 * np.log10(Telemetry_rate) + Telemetry_power_split_ratio_Loss

def calculate_Telemetry_link_margin(Telemetry_link_EbN0, EbN0_BPSK_theory, decoding_loss):
    return Telemetry_link_EbN0 - EbN0_BPSK_theory - decoding_loss

# ---------- 数传下行链路 ----------
def calculate_Data_Downlink_pn0_Real(sat_eirp, ground_station_gt, fspl_db, polarization_loss, atmospheric_loss):
    # 卫星EIRP (dBm) + 地面站G/T - FSL - 极化损耗 - 大气损耗 + 198.6
    return sat_eirp + ground_station_gt - fspl_db - polarization_loss - atmospheric_loss + BOLTZMANN_CONST

def calculate_Data_Downlink_pn0_Need(Data_Downlink_rate, coding_gain, decoding_loss, EbN0_QPSK_theory):
    # 所需P/N0 = Eb/N0理论 + 10*log10(速率) - 编码增益 + 解码损失
    return EbN0_QPSK_theory + 10 * np.log10(Data_Downlink_rate) - coding_gain + decoding_loss

def calculate_Data_Downlink_link_margin(Data_Downlink_pn0_Real, Data_Downlink_pn0_Need):
    return Data_Downlink_pn0_Real - Data_Downlink_pn0_Need

# ---------- 上注上行链路 ----------
def calculate_Data_Uplink_cn0(ground_station_eirp, sat_gt, fspl_db, polarization_loss, atmospheric_loss):
    # 地面站EIRP (dBm) + 卫星G/T - FSL - 极化损耗 - 大气损耗 + 198.6
    return ground_station_eirp + sat_gt - fspl_db - polarization_loss - atmospheric_loss + BOLTZMANN_CONST

def calculate_Data_Uplink_EbN0(Data_Uplink_cn0, Data_Uplink_rate, Data_Uplink_power_split_ratio_Loss):
    return Data_Uplink_cn0 - 10 * np.log10(Data_Uplink_rate) + Data_Uplink_power_split_ratio_Loss

def calculate_Data_Uplink_link_margin(Data_Uplink_EbN0, EbN0_BPSK_theory, decoding_loss, coding_gain):
    # 上注链路余量 = Eb/N0 + 编码增益 - BPSK理论门限 - 解码损失
    return Data_Uplink_EbN0 + coding_gain - EbN0_BPSK_theory - decoding_loss
