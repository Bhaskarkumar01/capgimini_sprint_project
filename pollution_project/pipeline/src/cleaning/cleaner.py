import pandas as pd
import re
from datetime import datetime, timedelta
import numpy as np
import warnings


def normalize_time(ts):
    ts = str(ts)

    m = re.search(r'(\d{1,2}):(\d{2})$', ts)

    if m:
        h = int(m.group(1))
        mnt = int(m.group(2))

        extra_h = mnt // 60
        mnt = mnt % 60
        h = h + extra_h

        day_add = h // 24
        h = h % 24

        ts = re.sub(r'\d{1,2}:\d{2}$', f"{h:02d}:{mnt:02d}", ts)

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            dt = pd.to_datetime(ts, errors='coerce')

        if pd.isna(dt):
            d, t = ts.split()
            dt = datetime.strptime(d, "%d/%m/%Y")

        dt = dt + timedelta(days=day_add)

        return dt

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        return pd.to_datetime(ts, errors="coerce")













def datetime_normalization(df, audit_log):
  
    for i, row in df.iterrows():
        old_val = row["TS"]
        new_val = normalize_time(old_val)

        if str(old_val) != str(new_val):
            audit_log.append({
                "Record_ID": row["Record_ID"],
                "Column": "TS",
                "Old_Value": old_val,
                "New_Value": new_val,
                "Reason": "Datetime normalization"
            })

            df.at[i, "TS"] = new_val

        df["TS"] = pd.to_datetime(df["TS"], errors="coerce")

    return df







def unit_standardization(df, audit_log):
   
    replacements = {
        "µg/m³": "ug/m3",
        "ug/m³": "ug/m3",
        "UG/M3": "ug/m3",
        "μg/m3": "ug/m3"
    }

    for i, row in df.iterrows():
        old_val = str(row["Unit"])
        clean_val = old_val.strip()
        new_val = replacements.get(clean_val, clean_val)

        if old_val != new_val:
            audit_log.append({
                "Record_ID": row["Record_ID"],
                "Column": "Unit",
                "Old_Value": old_val,
                "New_Value": new_val,
                "Reason": "Unit standardization"
            })

        df.at[i, "Unit"] = new_val

    return df








def standardize_status(df, audit_log):
    
    for i, row in df.iterrows():
        old_val = str(row["Status"])
        new_val = old_val.strip().title()

        if old_val != new_val:
            audit_log.append({
                "Record_ID": row["Record_ID"],
                "Column": "Status",
                "Old_Value": old_val,
                "New_Value": new_val,
                "Reason": "Whitespace and casing standardization"
            })
            df.at[i, "Status"] = new_val

    return df





def coordinate_parsing(df, audit_log):
   
    coords = df["Lat,Lon"].str.split(",", expand=True)

    df["Lat"] = pd.to_numeric(coords[0], errors="coerce")
    df["Lon"] = pd.to_numeric(coords[1], errors="coerce")

    lat_invalid = (df["Lat"] < -90) | (df["Lat"] > 90)
    lon_invalid = (df["Lon"] < -180) | (df["Lon"] > 180)
    missing = df["Lat"].isna() | df["Lon"].isna()

    out_of_range_mask = lat_invalid | lon_invalid | missing



    invalid_rows = df[out_of_range_mask]
    for _, row in invalid_rows.iterrows():
        audit_log.append({
            "Record_ID": row["Record_ID"],
            "Column": "Lat,Lon",
            "Old_Value": row["Lat,Lon"],
            "New_Value": "None",
            "Reason": "Coordinate out of physical range or malformed"
        })

    df.loc[out_of_range_mask, ["Lat", "Lon"]] = None
    df = df.drop(columns=["Lat,Lon"])

    return df






def unit_conversion_standardization(df, audit_log):
   
    mask = df['Unit'].str.strip() == 'mg/Nm3'
    cols_to_convert = ['PM2.5', 'SO2', 'NOx']

    for i, row in df[mask].iterrows():
        for col in cols_to_convert:
            old_val = row[col]
            numeric_val = pd.to_numeric(old_val, errors='coerce')

            if pd.notnull(numeric_val):
                new_val = numeric_val * 1000

                audit_log.append({
                    "Record_ID": row["Record_ID"],
                    "Column": col,
                    "Old_Value": old_val,
                    "New_Value": new_val,
                    "Reason": "Converted from mg/Nm3 to ug/m3"
                })
                df.at[i, col] = new_val

    df.loc[mask, 'Unit'] = 'ug/m3'

    return df







def concentration_integrity_check(df, audit_log):
  
    limits = {"PM2.5": 1000, "SO2": 2000, "NOx": 2000}

    for col, limit in limits.items():
        df[col] = pd.to_numeric(df[col], errors='coerce')
        invalid_mask = (df[col] < 0) | (df[col] > limit)

        invalid_rows = df[invalid_mask]
        for _, row in invalid_rows.iterrows():
            audit_log.append({
                "Record_ID": row["Record_ID"],
                "Column": col,
                "Old_Value": row[col],
                "New_Value": None,
                "Reason": f"Concentration out of possible range (0-{limit})"
            })

        df.loc[invalid_mask, col] = None

    return df








def validate_stack_mapping(df, stack_master, audit_log):
    
    df['Stack_ID'] = df['Stack_ID'].astype(str).str.strip().str.upper()
    df['Plant_ID'] = df['Plant_ID'].astype(str).str.strip().str.upper()

    stack_master['Stack_ID'] = stack_master['Stack_ID'].astype(str).str.strip().str.upper()
    stack_master['Plant_ID_Master'] = stack_master['Plant_ID'].astype(str).str.strip().str.upper()

    df = df.merge(
        stack_master[['Stack_ID', 'Plant_ID_Master']],
        on='Stack_ID',
        how='left'
    )

    mismatch_mask = (df['Plant_ID'] != df['Plant_ID_Master']) | (df['Plant_ID_Master'].isna())

    mismatch_rows = df[mismatch_mask]
    for _, row in mismatch_rows.iterrows():
        reason = "Stack ID not found in Master" if pd.isna(row['Plant_ID_Master']) else "Mismatched Plant ID corrected"
        audit_log.append({
            "Record_ID": row["Record_ID"],
            "Column": "Plant_ID",
            "Old_Value": row["Plant_ID"],
            "New_Value": row["Plant_ID_Master"],
            "Reason": f"Scenario 13: {reason}"
        })

    df['Plant_ID'] = df['Plant_ID_Master']
    df.drop(columns=['Plant_ID_Master'], inplace=True)

    return df







def merge_duplicates(df, audit_log):
    
    pollutant_cols = ['PM2.5', 'SO2', 'NOx']
    other_cols = [c for c in df.columns if c not in pollutant_cols and c not in ['Plant_ID', 'TS']]

    duplicate_count = df.duplicated(subset=['Plant_ID', 'TS'], keep=False).sum()

    if duplicate_count > 0:
        df_merged = df.groupby(['Plant_ID', 'TS'], as_index=False).agg({
            'PM2.5': 'mean',
            'SO2': 'mean',
            'NOx': 'mean',
            **{col: 'first' for col in other_cols}
        })




        

        audit_log.append({
            "Record_ID": "MULTIPLE",
            "Column": "Plant_ID, TS",
            "Old_Value": f"{len(df)} rows",
            "New_Value": f"{len(df_merged)} rows",
            "Reason": f"Scenario 6: Merged {duplicate_count} duplicate records using mean aggregation."
        })
        return df_merged

    return df






def apply_sensor_calibration(df, audit_log):
    
    CALIBRATION_PARAMS = {
        "PM2.5": {"zero": 2.5, "span": 1.02},
        "SO2": {"zero": 1.5, "span": 1.03},
        "NOx": {"zero": 2.0, "span": 1.01}
    }

    for col, params in CALIBRATION_PARAMS.items():
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce')
        original_values = df[col].copy()

        df[col] = (df[col] - params['zero']) * params['span']
        df[col] = df[col].clip(lower=0)

        audit_log.append({
            "Record_ID": "ALL_ROWS",
            "Column": col,
            "Old_Value": "Raw Sensor Data",
            "New_Value": f"Calibrated (Zero:{params['zero']}, Span:{params['span']})",
            "Reason": "Scenario 7: Routine sensor span/zero calibration adjustment."
        })

    return df









def filter_outliers_hampel(df, audit_log):
    
    pollutant_cols = ['PM2.5', 'SO2', 'NOx']
    window_size = 7

    for col in pollutant_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')

        rolling_median = df.groupby("Plant_ID")[col].transform(
            lambda x: x.rolling(window_size, center=True, min_periods=1).median()
        )

        rolling_std = df.groupby("Plant_ID")[col].transform(
            lambda x: x.rolling(window_size, center=True, min_periods=1).std()
        )

        diff = (df[col] - rolling_median).abs()
        threshold = 3 * rolling_std + 1e-6
        outlier_mask = diff > threshold

        outlier_rows = df[outlier_mask]
        for _, row in outlier_rows.iterrows():
            audit_log.append({
                "Record_ID": row["Record_ID"],
                "Column": col,
                "Old_Value": row[col],
                "New_Value": rolling_median.loc[_],
                "Reason": "Scenario 8: Statistical outlier (Hampel Filter)"
            })

        df.loc[outlier_mask, col] = rolling_median[outlier_mask]

    return df











def fill_missing_gaps(df, audit_log):
  
    df["PM2.5_raw"] = df["PM2.5"]
    df["SO2_raw"] = df["SO2"]
    df["NOx_raw"] = df["NOx"]
    pollutants = ["PM2.5", "SO2", "NOx"]

    for p in pollutants:
        df[f"{p}_was_missing"] = df[p].isnull()
        df[p] = df.groupby("Plant_ID")[p].transform(lambda x: x.fillna(x.median()))

        if df[p].isnull().any():
            global_val = df[p].median()
            df[p] = df[p].fillna(global_val)

        missing_count = df[f"{p}_was_missing"].sum()
        if missing_count > 0:
            audit_log.append({
                "Record_ID": "MULTIPLE",
                "Column": p,
                "Old_Value": "NaN",
                "New_Value": "Imputed Median",
                "Reason": f"Scenario 9: Filled {missing_count} gaps with Plant/Global fallback."
            })

    return df









def apply_maintenance_logs(df, maintenance_df, audit_log):
   
    df['TS'] = pd.to_datetime(df['TS'], dayfirst=True, errors='coerce')
    maintenance_df['Start_Time'] = pd.to_datetime(maintenance_df['Start_Time'], dayfirst=True, errors='coerce')
    maintenance_df['End_Time'] = pd.to_datetime(maintenance_df['End_Time'], dayfirst=True, errors='coerce')

    df['Maint_Reason'] = "None"
    df = df.dropna(subset=['TS'])

    for _, row in maintenance_df.iterrows():
        mask = (
            (df['Stack_ID'] == row['Stack_ID']) &
            (df['TS'] >= row['Start_Time']) &
            (df['TS'] <= row['End_Time'])
        )

        if mask.any():
            df.loc[mask, 'Status'] = 'Maint'
            df.loc[mask, 'Maint_Reason'] = row['Reason']

            audit_log.append({
                "Record_ID": "MULTIPLE",
                "Column": "Status",
                "Old_Value": "Ok",
                "New_Value": "Maint",
                "Reason": f"Scenario 10: Maintenance match - {row['Reason']}"
            })
    return df














def handle_limit_of_detection(df, audit_log):
   
    LOD = {'PM2.5': 1, 'SO2': 2, 'NOx': 3}

    for col, lod in LOD.items():
        df[col] = pd.to_numeric(df[col], errors='coerce')
        below_lod_mask = df[col] < lod
        df[f"{col}_below_LOD"] = below_lod_mask
        df.loc[below_lod_mask, col] = lod / 2

        count = below_lod_mask.sum()
        if count > 0:
            audit_log.append({
                "Record_ID": "MULTIPLE",
                "Column": col,
                "Old_Value": f"< {lod}",
                "New_Value": lod / 2,
                "Reason": f"Scenario 11: Adjusted {count} values below LOD to half-LOD."
            })

    return df











def normalize_status(df, audit_log):
    
    status_map = {
        "Run": "OK",
        "Working": "OK",
        "Operational": "OK",
        "Online": "OK",
        "Ok": "OK",
        "Error": "FAULT",
        "Faulty": "FAULT",
        "Broken": "FAULT",
        "Off": "FAULT",
        "Maint": "MAINT",
        "Maintenance": "MAINT"
    }

    original_counts = df['Status'].value_counts().to_dict()

    df['Status'] = df['Status'].map(status_map).fillna("FAULT").str.upper()

    audit_log.append({
        "Record_ID": "ALL_ROWS",
        "Column": "Status",
        "Old_Value": str(original_counts),
        "New_Value": str(df['Status'].value_counts().to_dict()),
        "Reason": "Scenario 12: Status normalization to regulatory categories."
    })

    return df












def tag_data_sources(df, lookup_df, audit_log):
    
    lookup = lookup_df[['Stack_ID', 'Plant_ID', 'Data_Source']].drop_duplicates()

    df = df.merge(
        lookup,
        left_on=['Stack_ID', 'Plant_ID'],
        right_on=['Stack_ID', 'Plant_ID'],
        how='left'
    )

    missing_mask = df['Data_Source'].isna()
    missing_count = missing_mask.sum()

    if missing_count > 0:
        df['Data_Source'] = df['Data_Source'].fillna('Ambient')
        audit_log.append({
            "Record_ID": "MULTIPLE",
            "Column": "Data_Source",
            "Old_Value": "NaN",
            "New_Value": "Ambient",
            "Reason": f"Scenario 15: {missing_count} rows tagged as Ambient (not in master table)"
        })

    if 'Plant_ID' in df.columns:
        df.drop(columns=['Plant_ID'], inplace=True)

    return df













def convert_to_ist(df, audit_log):
   
    df['TS'] = pd.to_datetime(df['TS'], dayfirst=True, errors='coerce')
    initial_nulls = df['TS'].isna().sum()

    if df['TS'].dt.tz is None:
        df['TS'] = df['TS'].dt.tz_localize('Asia/Kolkata')
    else:
        df['TS'] = df['TS'].dt.tz_convert('Asia/Kolkata')

    df['TS_Display'] = df['TS'].dt.tz_localize(None).dt.strftime('%Y-%m-%d %H:%M:%S')

    audit_log.append({
        "Record_ID": "ALL_ROWS",
        "Column": "TS",
        "Old_Value": "Mixed/Naive",
        "New_Value": "Asia/Kolkata (IST)",
        "Reason": f"Scenario 17: Time standardized. {initial_nulls} unparseable dates coerced to NaT."
    })

    return df













def clean_pii_notes(df, audit_log):
    
    def redact(text):
        if not isinstance(text, str):
            return text
        text = re.sub(r'\S+@\S+\.\S+', '[EMAIL REDACTED]', text)
        text = re.sub(r'\b\d{10}\b', '[PHONE REDACTED]', text)
        text = re.sub(
            r'(?i)(by|engineer|inspected by):\s*[A-Z][a-z]+(\s+[A-Z][a-z]+)?',
            r'\1: [NAME REDACTED]',
            text
        )
        return text

    df['Inspection_Notes'] = df['Inspection_Notes'].apply(redact)

    audit_log.append({
        "Record_ID": "ALL_ROWS",
        "Column": "Inspection_Notes",
        "Old_Value": "Original Text",
        "New_Value": "Redacted Text",
        "Reason": "Scenario 18: Removed PII (Phone/Email/Names) for data privacy compliance."
    })
    return df











def apply_regulatory_thresholds(df, audit_log):
  
    if 'Data_Source' not in df.columns:
        df['Data_Source'] = 'Ambient'

    threshold_map = {
        'PM2.5': {'Stack': 150, 'Ambient': 60},
        'SO2': {'Stack': 600, 'Ambient': 80},
        'NOx': {'Stack': 300, 'Ambient': 80}
    }

    for p in ['PM2.5', 'SO2', 'NOx']:
        df[p] = pd.to_numeric(df[p], errors='coerce')
        df[f'{p}_Limit'] = df['Data_Source'].map(threshold_map[p])
        df[f'{p}_Violation'] = df[p] > df[f'{p}_Limit']

        v_count = df[f'{p}_Violation'].sum()
        audit_log.append({
            "Record_ID": "Multiple",
            "Column": f"{p}_Violation",
            "Old_Value": "None",
            "New_Value": str(v_count),
            "Reason": f"Scenario 19: Flagged {v_count} legal exceedances for {p}."
        })

    return df













def perform_lab_qc(df, entry2_df, audit_log):
   
    cols = ['PM2.5', 'SO2', 'NOx']

    df_unique = df.drop_duplicates(subset=['Record_ID'])
    entry2_unique = entry2_df.drop_duplicates(subset=['Record_ID'])

    qc_merge = df_unique[['Record_ID'] + cols].merge(
        entry2_unique[['Record_ID'] + [f'{c}_E2' for c in cols]],
        on='Record_ID',
        how='left'
    )

    for col in cols:
        e1, e2 = col, f'{col}_E2'

        mismatch_map = (qc_merge[e1] != qc_merge[e2])
        status_series = pd.Series(
            np.where(mismatch_map, 'CONFLICT', 'MATCH'),
            index=qc_merge['Record_ID']
        )

        df[f'{col}_QC_Status'] = df['Record_ID'].map(status_series).fillna('MATCH')

        conflict_mask = df[f'{col}_QC_Status'] == 'CONFLICT'
        df.loc[conflict_mask, col] = np.nan

        err_count = conflict_mask.sum()
        if err_count > 0:
            audit_log.append({
                "Record_ID": "Multiple",
                "Column": col,
                "Old_Value": "Unverified",
                "New_Value": "NaN",
                "Reason": f"Scenario 16: {err_count} digitization conflicts flagged."
            })

    return df