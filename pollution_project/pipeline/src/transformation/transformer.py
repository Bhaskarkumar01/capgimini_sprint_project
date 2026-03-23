import pandas as pd
import re
from datetime import datetime, timedelta
import numpy as np








def compute_daily_exceedances(
    df: pd.DataFrame,
    pm25_limit: float = 60.0,
    so2_limit: float = 80.0,
    nox_limit: float = 200.0,
)-> pd.DataFrame:
    df = df.copy()

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")
    df["date"] = df["TS"].dt.date

    daily_pollution = (
        df.groupby(["Plant_ID", "date"])[["PM2.5", "SO2", "NOx"]]
        .mean()
        .reset_index()
    )

    daily_pollution["PM25_exceed"] = daily_pollution["PM2.5"] > pm25_limit
    daily_pollution["SO2_exceed"] = daily_pollution["SO2"] > so2_limit
    daily_pollution["NOX_exceed"] = daily_pollution["NOx"] > nox_limit

    return daily_pollution













def compute_aqi(df: pd.DataFrame) -> pd.DataFrame:

    df = df.copy()

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")
    df["Date"] = df["TS"].dt.date

    daily_pollution = (
        df.groupby(["Plant_ID", "Date"])[["PM2.5", "SO2", "NOx"]]
        .mean()
        .reset_index()
    )

    def pm25_subindex(c):
        if c <= 30:
            return (50 / 30) * c
        elif c <= 60:
            return ((100 - 51) / (60 - 31)) * (c - 31) + 51
        elif c <= 90:
            return ((200 - 101) / (90 - 61)) * (c - 61) + 101
        elif c <= 120:
            return ((300 - 201) / (120 - 91)) * (c - 91) + 201
        else:
            return 400

    def so2_subindex(c):
        if c <= 40:
            return (50 / 40) * c
        elif c <= 80:
            return ((100 - 51) / (80 - 41)) * (c - 41) + 51
        elif c <= 380:
            return ((200 - 101) / (380 - 81)) * (c - 81) + 101
        elif c <= 800:
            return ((300 - 201) / (800 - 381)) * (c - 381) + 201
        else:
            return 400

    def nox_subindex(c):
        if c <= 40:
            return (50 / 40) * c
        elif c <= 80:
            return ((100 - 51) / (80 - 41)) * (c - 41) + 51
        elif c <= 180:
            return ((200 - 101) / (180 - 81)) * (c - 81) + 101
        elif c <= 280:
            return ((300 - 201) / (280 - 181)) * (c - 181) + 201
        else:
            return 400

    def aqi_category(aqi):
        if aqi <= 50:
            return "Good"
        elif aqi <= 100:
            return "Satisfactory"
        elif aqi <= 200:
            return "Moderate"
        elif aqi <= 300:
            return "Poor"
        elif aqi <= 400:
            return "Very Poor"
        else:
            return "Severe"

    daily_pollution["PM25_AQI"] = daily_pollution["PM2.5"].apply(pm25_subindex)
    daily_pollution["SO2_AQI"] = daily_pollution["SO2"].apply(so2_subindex)
    daily_pollution["NOx_AQI"] = daily_pollution["NOx"].apply(nox_subindex)

    daily_pollution["AQI"] = daily_pollution[["PM25_AQI", "SO2_AQI", "NOx_AQI"]].max(axis=1)
    daily_pollution["AQI_Category"] = daily_pollution["AQI"].apply(aqi_category)

    return daily_pollution
















def compute_emission_load(df: pd.DataFrame) -> pd.DataFrame:

    df = df.copy()
    pollutants = ["PM2.5", "SO2", "NOx"]

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")
    df = df.sort_values(["Plant_ID", "Stack_ID", "TS"])

    df["time_diff"] = (
        df.groupby(["Plant_ID", "Stack_ID"])["TS"]
        .diff()
        .dt.total_seconds()
    )

    df["time_diff"] = df["time_diff"].fillna(3600)

    if "flow_rate" not in df.columns:
        np.random.seed(42)
        df["flow_rate"] = np.random.uniform(1.5, 3.5, len(df))

    for p in pollutants:
        df[f"{p}_load"] = (df[p] * df["flow_rate"] * df["time_diff"]) / 1e6

    df["date"] = df["TS"].dt.date

    daily_emissions = (
        df.groupby(["Plant_ID", "Stack_ID", "date"])[[f"{p}_load" for p in pollutants]]
        .sum()
        .reset_index()
    )

    return daily_emissions













def compute_rolling_24h(df: pd.DataFrame) -> pd.DataFrame:

    df = df.copy()
    pollutants = ["PM2.5", "SO2", "NOx"]

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")
    df = df.drop_duplicates(subset=["Plant_ID", "Stack_ID", "TS"])
    df = df.sort_values(["Plant_ID", "Stack_ID", "TS"])
    df = df.set_index("TS")

    for p in pollutants:
        df[f"{p}_roll24_avg"] = (
            df.groupby(["Plant_ID", "Stack_ID"])[p]
            .rolling("24h")
            .mean()
            .reset_index(level=[0, 1], drop=True)
        )

        df[f"{p}_roll24_p95"] = (
            df.groupby(["Plant_ID", "Stack_ID"])[p]
            .rolling("24h")
            .quantile(0.95)
            .reset_index(level=[0, 1], drop=True)
        )

    df = df.reset_index()

    return df














def compute_source_contribution(df: pd.DataFrame, master: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    master = master.copy()

    pollutants = ["PM2.5", "SO2", "NOx"]

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")
    master["TS"] = pd.to_datetime(master["TS"], errors="coerce")

    for p in pollutants:
        df[p] = pd.to_numeric(df[p], errors="coerce")

    df["Date"] = df["TS"].dt.date
    master["Date"] = master["TS"].dt.date

    master_daily = (
        master.groupby(["Plant_ID", "Date"])[["Wind_Speed", "Wind_Direction"]]
        .mean()
        .reset_index()
    )

    df_q5 = pd.merge(
        df,
        master_daily,
        on=["Plant_ID", "Date"],
        how="left"
    )

    for p in pollutants:
        df_q5[f"{p}_wind_weighted"] = df_q5[p] * df_q5["Wind_Speed"]

    bins = [0, 45, 90, 135, 180, 225, 270, 315, 360]
    labels = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]

    df_q5["wind_sector"] = pd.cut(
        df_q5["Wind_Direction"],
        bins=bins,
        labels=labels,
        include_lowest=True
    )

    source_contribution = (
        df_q5.groupby(["Plant_ID", "Date", "wind_sector"], observed=True)[
            [f"{p}_wind_weighted" for p in pollutants]
        ]
        .sum()
        .reset_index()
    )

    return source_contribution
















def compute_compliance_rate(
    df: pd.DataFrame,
    pm25_limit: float = 150.0,
    so2_limit: float = 200.0,
    nox_limit: float = 300.0,
) -> pd.DataFrame:
    df = df.copy()

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")
    df = df.dropna(subset=["TS"])
    df["month"] = df["TS"].dt.to_period("M")

    df["PM25_compliant"] = df["PM2.5"] <= pm25_limit
    df["SO2_compliant"] = df["SO2"] <= so2_limit
    df["NOX_compliant"] = df["NOx"] <= nox_limit

    compliance_rate = (
        df.groupby(["Plant_ID", "month"])[["PM25_compliant", "SO2_compliant", "NOX_compliant"]]
        .mean()
        .reset_index()
    )

    compliance_rate[["PM25_compliant", "SO2_compliant", "NOX_compliant"]] *= 100

    compliance_rate["overall_compliance"] = (
        compliance_rate[["PM25_compliant", "SO2_compliant", "NOX_compliant"]]
        .mean(axis=1)
    )

    return compliance_rate
















def detect_pollution_episodes(
    df: pd.DataFrame,
    pm25_limit: float = 150.0,
    so2_limit: float = 200.0,
    nox_limit: float = 300.0,
    min_duration_records: int = 3,
) -> pd.DataFrame:
   
    df = df.copy()

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")
    df = df.dropna(subset=["TS"])
    df = df.sort_values(["Plant_ID", "TS"])

    df["high_pollution"] = (
        (df["PM2.5"] > pm25_limit) |
        (df["SO2"] > so2_limit) |
        (df["NOx"] > nox_limit)
    )

    df["episode_id"] = (
        df.groupby("Plant_ID")["high_pollution"]
        .transform(lambda x: (x != x.shift()).cumsum())
    )

    episodes = df[df["high_pollution"]]

    episode_summary = (
        episodes.groupby(["Plant_ID", "episode_id"])
        .agg(
            episode_start=("TS", "min"),
            episode_end=("TS", "max"),
            duration_records=("TS", "count"),
            max_PM25=("PM2.5", "max"),
            max_SO2=("SO2", "max"),
            max_NOx=("NOx", "max")
        )
        .reset_index()
    )

    episode_summary = episode_summary[
        episode_summary["duration_records"] >= min_duration_records
    ]

    return episode_summary
















def compute_spatial_interpolation(
    df: pd.DataFrame,
    grid_size: int = 100,
    save_plots: bool = True,
    output_dir: str = "outputs"
) -> dict:

    from scipy.interpolate import griddata
    import matplotlib.pyplot as plt
    import os

    df = df.copy()
    pollutants = ["PM2.5", "SO2", "NOx"]

    geo_df = df[["Lat", "Lon"] + pollutants].dropna()

    grid_lon = np.linspace(geo_df["Lon"].min(), geo_df["Lon"].max(), grid_size)
    grid_lat = np.linspace(geo_df["Lat"].min(), geo_df["Lat"].max(), grid_size)
    grid_lon, grid_lat = np.meshgrid(grid_lon, grid_lat)

    points = geo_df[["Lon", "Lat"]].values
    grids = {}

    for pollutant in pollutants:
        values = geo_df[pollutant].values

        grid_values = griddata(points, values, (grid_lon, grid_lat), method="linear")
        grid_values_nearest = griddata(points, values, (grid_lon, grid_lat), method="nearest")
        grid_values[np.isnan(grid_values)] = grid_values_nearest[np.isnan(grid_values)]

        grids[pollutant] = {
            "grid_lon": grid_lon,
            "grid_lat": grid_lat,
            "grid_values": grid_values
        }

        plt.figure(figsize=(7, 5))
        plt.contourf(grid_lon, grid_lat, grid_values, levels=20, cmap="viridis")
        plt.scatter(geo_df["Lon"], geo_df["Lat"], c="black", s=25, label="Sensors")
        plt.colorbar(label=pollutant)
        plt.title(f"Spatial Interpolation Map of {pollutant}")
        plt.xlabel("Lon")
        plt.ylabel("Lat")
        plt.legend()

        if save_plots:
            os.makedirs(output_dir, exist_ok=True)
            plot_path = os.path.join(output_dir, f"q8_spatial_{pollutant.replace('.', '')}.png")
            plt.savefig(plot_path, dpi=150, bbox_inches="tight")
            plt.close()
            print(f"Saved: {plot_path}")
        else:
            plt.show()

    return grids












def compute_health_risk_index(
    df: pd.DataFrame,
    pm25_safe: float = 15.0,
) -> pd.DataFrame:
   
    df = df.copy()

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")
    df["date"] = df["TS"].dt.date

    daily_pm25 = (
        df.groupby(["Plant_ID", "date"])["PM2.5"]
        .mean()
        .reset_index()
    )

    daily_pm25["HRPI_PM25"] = daily_pm25["PM2.5"] / pm25_safe

    def risk_category(x):
        if x < 1:
            return "Low"
        elif x < 2:
            return "Moderate"
        elif x < 4:
            return "High"
        else:
            return "Severe"

    daily_pm25["PM25_health_risk"] = daily_pm25["HRPI_PM25"].apply(risk_category)

    return daily_pm25











def compute_seasonality_profiles(
    df: pd.DataFrame,
    save_plots: bool = True,
    output_dir: str = "outputs"
) -> dict:
    
    import matplotlib.pyplot as plt
    import os

    df = df.copy()
    pollutants = ["PM2.5", "SO2", "NOx"]

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")
    df["hour"] = df["TS"].dt.hour
    df["weekday"] = df["TS"].dt.day_name()

    diurnal_profile = (
        df.groupby("hour")[pollutants]
        .mean()
        .reset_index()
    )

    weekly_profile = (
        df.groupby("weekday")[pollutants]
        .mean()
        .reset_index()
    )

    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekly_profile["weekday"] = pd.Categorical(
        weekly_profile["weekday"],
        categories=day_order,
        ordered=True
    )
    weekly_profile = weekly_profile.sort_values("weekday").reset_index(drop=True)

    diurnal_profile.set_index("hour").plot(figsize=(8, 5))
    plt.title("Diurnal Pollution Profile")
    plt.xlabel("Hour of Day")
    plt.ylabel("Average Concentration")

    if save_plots:
        os.makedirs(output_dir, exist_ok=True)
        plt.savefig(os.path.join(output_dir, "q10_diurnal_profile.png"), dpi=150, bbox_inches="tight")
        plt.close()
        print("Saved: q10_diurnal_profile.png")
    else:
        plt.show()

    weekly_profile.set_index("weekday").plot(figsize=(8, 5))
    plt.title("Weekly Pollution Profile")
    plt.xlabel("Day of Week")
    plt.ylabel("Average Concentration")

    if save_plots:
        plt.savefig(os.path.join(output_dir, "q10_weekly_profile.png"), dpi=150, bbox_inches="tight")
        plt.close()
        print("Saved: q10_weekly_profile.png")
    else:
        plt.show()

    return {
        "diurnal": diurnal_profile,
        "weekly": weekly_profile
    }









def compute_meteorology_join(
    df: pd.DataFrame,
    master: pd.DataFrame,
) -> pd.DataFrame:
    
    df = df.copy()
    master = master.copy()

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce", utc=True).dt.tz_convert("Asia/Kolkata")
    master["TS"] = pd.to_datetime(master["TS"], errors="coerce", dayfirst=True)
    master["TS"] = master["TS"].dt.tz_localize("Asia/Kolkata")

    df_merged = pd.merge(
        df,
        master[["Plant_ID", "TS", "Wind_Speed", "Wind_Direction", "Temperature", "RH"]],
        on=["Plant_ID", "TS"],
        how="left"
    )

    missing = df_merged[["Wind_Speed", "Wind_Direction", "Temperature", "RH"]].isna().sum()
    if missing.any():
        print("Warning — Missing meteorology values after merge:")
        print(missing)
    else:
        print("Meteorology join successful — no missing values.")

    return df_merged










def compute_sector_emission_factors(
    df: pd.DataFrame,
    plant_stack_mapping: pd.DataFrame,
    emission_factors: dict = None,
    unmatched_strategy: str = "drop",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    
    df = df.copy()
    plant_stack_mapping = plant_stack_mapping.copy()

    pollutants = ["PM2.5", "SO2", "NOx"]

    if emission_factors is None:
        emission_factors = {
            "Power": {"PM2.5": 1.4, "SO2": 1.8, "NOx": 2.0},
            "Industry": {"PM2.5": 1.6, "SO2": 1.7, "NOx": 1.9},
            "Transport": {"PM2.5": 1.2, "SO2": 1.0, "NOx": 1.6},
            "Residential": {"PM2.5": 1.8, "SO2": 0.9, "NOx": 1.1}
        }

    df = pd.merge(
        df,
        plant_stack_mapping[["Plant_ID", "Application_Type"]],
        on="Plant_ID",
        how="left"
    )

    unmatched = df[df["Application_Type"].isna()]
    if not unmatched.empty:
        print(f"Unmatched Plant_IDs: {unmatched['Plant_ID'].unique()}")

        if unmatched_strategy == "drop":
            print("Dropping unmatched rows...")
            df = df.dropna(subset=["Application_Type"])
        elif unmatched_strategy == "fill":
            print("Filling unmatched rows with 'Industry'...")
            df["Application_Type"] = df["Application_Type"].fillna("Industry")

    for p in pollutants:
        df[f"{p}_sector_emission"] = df.apply(
            lambda row: row[p] * emission_factors[row["Application_Type"]][p],
            axis=1
        )

    sector_emissions = (
        df.groupby("Application_Type")[[f"{p}_sector_emission" for p in pollutants]]
        .sum()
        .reset_index()
    )

    return df, sector_emissions











def compute_drift_alarms(
    df: pd.DataFrame,
    window: int = 12,
    threshold: float = 2.5,
    min_drift_count: int = 2,
) -> pd.DataFrame:
   
    df = df.copy()

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")
    df = df.sort_values(["Plant_ID", "Stack_ID", "TS"])

    def drift_detector(group, column):
        rolling_mean = group[column].rolling(window, min_periods=window).mean()
        rolling_std = group[column].rolling(window, min_periods=window).std()
        rolling_std = rolling_std.replace(0, np.nan)
        z = (group[column] - rolling_mean) / rolling_std
        return np.where(abs(z) > threshold, 1, 0)

    def apply_drift(group):
        group["PM25_Drift"] = drift_detector(group, "PM2.5")
        group["SO2_Drift"] = drift_detector(group, "SO2")
        group["NOx_Drift"] = drift_detector(group, "NOx")

        group["Overall_Drift"] = (
            group[["PM25_Drift", "SO2_Drift", "NOx_Drift"]]
            .sum(axis=1)
            .ge(min_drift_count)
            .astype(int)
        )

        return group

    df = df.groupby(
        ["Plant_ID", "Stack_ID"],
        group_keys=False
    ).apply(apply_drift)

    print("Drift Detection Summary:")
    print(f"  PM25_Drift    : {df['PM25_Drift'].sum()} alarms")
    print(f"  SO2_Drift     : {df['SO2_Drift'].sum()} alarms")
    print(f"  NOx_Drift     : {df['NOx_Drift'].sum()} alarms")
    print(f"  Overall_Drift : {df['Overall_Drift'].sum()} alarms")

    return df









def compute_gap_fill_metrics(
    df: pd.DataFrame,
) -> pd.DataFrame:
   
    df = df.copy()
    pollutants = ["PM2.5", "SO2", "NOx"]
    results = []

    for p in pollutants:
        raw = df[f"{p}_raw"]
        filled = df[p]

        mask = raw.notna()

        if mask.sum() == 0:
            print(f"Warning — No raw values found for {p}, skipping...")
            continue

        mae = np.mean(np.abs(raw[mask] - filled[mask]))
        rmse = np.sqrt(np.mean((raw[mask] - filled[mask]) ** 2))
        bias = np.mean(filled[mask] - raw[mask])
        corr = raw[mask].corr(filled[mask])

        results.append([p, mae, rmse, bias, corr])

    metrics_table = pd.DataFrame(
        results,
        columns=["Pollutant", "MAE", "RMSE", "Bias", "Correlation"]
    )

    print(metrics_table)

    return metrics_table










def compute_regulatory_reports(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
     
    df = df.copy()
    pollutants = ["PM2.5", "SO2", "NOx"]

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")
    df["Date"] = df["TS"].dt.date

    stack_report = (
        df.groupby(["Plant_ID", "Stack_ID", "Date"])[pollutants]
        .agg(["mean", "max", "min"])
        .reset_index()
    )

    stack_report.columns = [
        "_".join(col).strip("_") for col in stack_report.columns
    ]

    ambient_report = (
        df.groupby(["Plant_ID", "Date"])[pollutants]
        .agg(["mean", "max", "min"])
        .reset_index()
    )

    ambient_report.columns = [
        "_".join(col).strip("_") for col in ambient_report.columns
    ]

    print(f"Stack Report    : {stack_report.shape[0]} rows, {stack_report.shape[1]} columns")
    print(f"Ambient Report  : {ambient_report.shape[0]} rows, {ambient_report.shape[1]} columns")

    return stack_report, ambient_report











def compute_forecast_features(
    df_merged: pd.DataFrame,
    lag_steps: list = [1, 3, 6],
    roll_window: int = 6,
) -> tuple[pd.DataFrame, list]:
     
    df_merged = df_merged.copy()

    df_merged["TS"] = pd.to_datetime(df_merged["TS"], errors="coerce")
    df_merged = df_merged.sort_values(["Plant_ID", "Stack_ID", "TS"])

    for lag in lag_steps:
        df_merged[f"PM25_lag{lag}"] = (
            df_merged.groupby(["Plant_ID", "Stack_ID"])["PM2.5"]
            .shift(lag)
        )

    df_merged[f"PM25_roll_mean{roll_window}"] = (
        df_merged.groupby(["Plant_ID", "Stack_ID"])["PM2.5"]
        .rolling(roll_window)
        .mean()
        .reset_index(level=[0, 1], drop=True)
    )

    df_merged[f"PM25_roll_std{roll_window}"] = (
        df_merged.groupby(["Plant_ID", "Stack_ID"])["PM2.5"]
        .rolling(roll_window)
        .std()
        .reset_index(level=[0, 1], drop=True)
    )

    df_merged["hour"] = df_merged["TS"].dt.hour
    df_merged["day"] = df_merged["TS"].dt.day
    df_merged["month"] = df_merged["TS"].dt.month
    df_merged["dayofweek"] = df_merged["TS"].dt.dayofweek

    features = (
        [f"PM25_lag{lag}" for lag in lag_steps] +
        [f"PM25_roll_mean{roll_window}", f"PM25_roll_std{roll_window}"] +
        ["Wind_Speed", "Wind_Direction", "Temperature", "RH"] +
        ["hour", "day", "month", "dayofweek"]
    )

    print("Forecasting features created:")
    print(df_merged[features].head())

    return df_merged, features










def compute_hotspot_ranking(
    df: pd.DataFrame,
    pm25_limit: float = 150.0,
    so2_limit: float = 200.0,
    nox_limit: float = 300.0,
) -> pd.DataFrame:
     
    df = df.copy()
    pollutants = ["PM2.5", "SO2", "NOx"]

    limits = {
        "PM2.5": pm25_limit,
        "SO2": so2_limit,
        "NOx": nox_limit,
    }

    results = []

    for p in pollutants:
        df[f"high_{p}"] = df[p] > limits[p]

        persistence = (
            df.groupby(["Plant_ID", "Stack_ID"])[f"high_{p}"]
            .mean()
        )

        intensity = (
            df.groupby(["Plant_ID", "Stack_ID"])[p]
            .mean()
        )

        hotspot = pd.concat([persistence, intensity], axis=1)
        hotspot.columns = ["Persistence", "Intensity"]

        hotspot["Pollutant"] = p
        hotspot["Hotspot_Score"] = hotspot["Persistence"] * hotspot["Intensity"]

        results.append(hotspot.reset_index())

    hotspot_ranking = pd.concat(results)

    hotspot_ranking = hotspot_ranking.sort_values(
        "Hotspot_Score",
        ascending=False
    ).reset_index(drop=True)

    print("Top 10 Hotspots:")
    print(hotspot_ranking.head(10))

    return hotspot_ranking











def compute_control_measure_impact(
    df: pd.DataFrame,
    reduction_factor: float = 0.3,
    split_time: pd.Timestamp = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
     
    df = df.copy()
    pollutants = ["PM2.5", "SO2", "NOx"]

    df["TS"] = pd.to_datetime(df["TS"], errors="coerce")

    if split_time is None:
        split_time = df["TS"].min() + (df["TS"].max() - df["TS"].min()) / 2
        print(f"Split time (midpoint): {split_time}")
    else:
        print(f"Split time (provided): {split_time}")

    mask = df["TS"] >= split_time
    for p in pollutants:
        df.loc[mask, p] = df.loc[mask, p] * reduction_factor

    df["Period"] = df["TS"].apply(lambda x: "Pre" if x < split_time else "Post")

    impact = df.groupby("Period")[pollutants].mean()
    print("\nAverage pollutant levels:")
    print(impact)

    reduction = (
        (impact.loc["Pre"] - impact.loc["Post"]) / impact.loc["Pre"]
    ) * 100
    print("\nPercentage Reduction (%):")
    print(reduction)

    return df, impact, reduction.to_frame(name="Reduction_%")


def compute_penalty_estimation(
    df: pd.DataFrame,
    pm25_limit: float = 150.0,
    so2_limit: float = 200.0,
    nox_limit: float = 300.0,
    penalty_rates: dict = None,
) -> pd.DataFrame:
     
    df = df.copy()

    if penalty_rates is None:
        penalty_rates = {
            "PM2.5": 500,
            "SO2": 400,
            "NOx": 450,
        }

    df["PM25_violation"] = df["PM2.5"] > pm25_limit
    df["SO2_violation"] = df["SO2"] > so2_limit
    df["NOX_violation"] = df["NOx"] > nox_limit

    df["Penalty"] = (
        df["PM25_violation"] * penalty_rates["PM2.5"] +
        df["SO2_violation"] * penalty_rates["SO2"] +
        df["NOX_violation"] * penalty_rates["NOx"]
    )

    penalty_summary = (
        df.groupby("Plant_ID")["Penalty"]
        .sum()
        .reset_index()
    )

    penalty_summary = penalty_summary.sort_values(
        "Penalty",
        ascending=False
    ).reset_index(drop=True)

    print("Compliance Penalty Estimation:")
    print(penalty_summary)

    return penalty_summary












def compute_open_data_extract(
    df: pd.DataFrame,
    coord_precision: int = 3,
    stack_id_chars: int = 5,
    lat_col: str = "Lat",
    lon_col: str = "Lon",
    output_dir: str = "outputs",
) -> pd.DataFrame:
     
    import os

    df = df.copy()

    open_data = df[[
        "TS",
        "Plant_ID",
        "Stack_ID",
        "PM2.5",
        "SO2",
        "NOx",
        lat_col,
        lon_col,
    ]].copy()

    open_data[lat_col] = open_data[lat_col].round(coord_precision)
    open_data[lon_col] = open_data[lon_col].round(coord_precision)
    open_data["Stack_ID"] = open_data["Stack_ID"].astype(str).str[:stack_id_chars]

    os.makedirs(output_dir, exist_ok=True)
    save_path = os.path.join(output_dir, "q20_open_data_extract.csv")
    open_data.to_csv(save_path, index=False)

    print(f"Open data extract created successfully — {len(open_data)} rows")
    print(f"Saved to: {save_path}")
    print(open_data.head())

    return open_data