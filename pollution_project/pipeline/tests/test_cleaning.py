import pandas as pd
import re




def test_unit_standardization(df_cleaned):
    valid_units = ["ug/m3", "mg/Nm3"]

    for u in df_cleaned["Unit"]:
        assert u in valid_units

def test_status_standardization(df_cleaned):

    valid = ["OK", "FAULT", "MAINT", "ERROR"]

    for s in df_cleaned["Status"]:
        assert s in valid


def test_coordinate_parsing(df_cleaned):

    for lat in df_cleaned["Lat"]:
        if pd.notna(lat):
            assert -90 <= lat <= 90

    for lon in df_cleaned["Lon"]:
        if pd.notna(lon):
            assert -180 <= lon <= 180


def test_unit_conversion(df_cleaned):

    for u in df_cleaned["Unit"]:
        assert u == "ug/m3"


def test_concentration_integrity(df_cleaned):

    cols = ["PM2.5", "SO2", "NOx"]

    for col in cols:
        for v in df_cleaned[col]:
            if pd.notna(v):
                assert v >= 0

def test_mapping_integrity(df_cleaned, stack_master):

    for i in range(len(df_cleaned)):

        stack = df_cleaned["Stack_ID"][i]

        master_row = stack_master[stack_master["Stack_ID"] == stack]

        if not master_row.empty:
            master_plant = master_row["Plant_ID"].values[0]

            assert df_cleaned["Plant_ID"][i] == master_plant






def test_duplicate_merge(df_cleaned):

    dup = df_cleaned.duplicated(subset=["Plant_ID", "TS"])
    assert dup.sum() == 0


def test_sensor_calibration(df_cleaned):

    cols = ["PM2.5", "SO2", "NOx"]

    for col in cols:
        for v in df_cleaned[col]:
            if pd.notna(v):
                assert v >= 0


def test_gap_filling(df_cleaned):

    cols = ["PM2.5", "SO2", "NOx"]

    for col in cols:
        assert df_cleaned[col].isna().sum() == 0


def test_maintenance_logs(df_cleaned):

    for i in range(len(df_cleaned)):
        if df_cleaned["Status"][i] == "Maint":
            assert df_cleaned["Maint_Reason"][i] != "None"


def test_status_normalization(df_cleaned):

    allowed = ["OK", "FAULT", "MAINT"]

    for s in df_cleaned["Status"]:
        assert s in allowed


def test_source_tagging(df_cleaned):

    assert df_cleaned["Data_Source"].isna().sum() == 0


def test_pii_redaction(df_cleaned):

    text = " ".join(df_cleaned["Inspection_Notes"].fillna("").astype(str))

    email = re.search(r"\S+@\S+\.\S+", text)
    phone = re.search(r"\b\d{10}\b", text)

    assert email is None
    assert phone is None











