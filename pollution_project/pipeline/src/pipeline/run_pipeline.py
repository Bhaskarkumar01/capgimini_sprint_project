import pandas as pd
audit_log = []

df = pd.read_csv("C:/Users/KIIT/Desktop/pollution_project/pipeline/data/raw/dirty_pollution_dataset_project_final___new.csv")




# q1
from pipeline.src.cleaning.cleaner import (datetime_normalization,unit_standardization
                                           ,standardize_status,coordinate_parsing
                                           ,unit_conversion_standardization,concentration_integrity_check
                                           ,validate_stack_mapping,merge_duplicates
                                           ,apply_sensor_calibration,filter_outliers_hampel
                                           ,fill_missing_gaps,apply_maintenance_logs
                                           ,handle_limit_of_detection,normalize_status
                                           ,tag_data_sources, convert_to_ist
                                           , clean_pii_notes,apply_regulatory_thresholds
                                           ,perform_lab_qc)




#1
clean_df = datetime_normalization(df, audit_log)
#2
clean_df=unit_standardization(df, audit_log)
#3
clean_df=standardize_status(df, audit_log)
#4
clean_df=coordinate_parsing(df,audit_log)
#14
clean_df=unit_conversion_standardization(df,audit_log)
#5
clean_df=concentration_integrity_check(df,audit_log)
#13
plant_stack = pd.read_csv("C:/Users/KIIT/Desktop/pollution_project/pipeline/data/raw/plant_stack_mapping_updated.csv")
clean_df=validate_stack_mapping(df,plant_stack,audit_log)
# q6
# from pipeline.src.cleaning.cleaner  import merge_duplicates

# '''
# to run this code we have to run the q5 so that those columns will convertedinto the numeric
# '''
# clean_df=concentration_integrity_check(df,audit_log)
# validate_concentration_integrity(clean_df)
clean_df=merge_duplicates(df,audit_log)
# validate_duplicate_merge(clean_df)
#7
clean_df=apply_sensor_calibration(df,audit_log)
#8
clean_df=filter_outliers_hampel(df,audit_log)
#9
clean_df=fill_missing_gaps(df,audit_log)
#10
maintenance_logs = pd.read_csv("C:/Users/KIIT/Desktop/pollution_project/pipeline/data/raw/maintenance_logs_with_stack_new - Copy.csv")
clean_df=apply_maintenance_logs(df,maintenance_logs,audit_log)
#11
clean_df=handle_limit_of_detection(df,audit_log)
#12
clean_df= normalize_status(df,audit_log)
lookup_df=plant_stack
clean_df= tag_data_sources(df,lookup_df,audit_log)
#17
clean_df= convert_to_ist(df,audit_log)
#18
clean_df= clean_pii_notes(df,audit_log)
#19
clean_df=apply_regulatory_thresholds(df,audit_log)




clean_df.to_csv("cleaned_data")
clean_df.to_csv("C:/Users/KIIT/Desktop/pollution_project/pipeline/data/cleaned/cleaned.csv", index=False)



#16
from pipeline.utils.generate_entry2  import  create_entry2_with_errors
entry2_df=create_entry2_with_errors(df)


clean_df=perform_lab_qc(df,entry2_df,audit_log)





#20
audit_df = pd.DataFrame(audit_log)
audit_df.to_csv("C:/Users/KIIT/Desktop/pollution_project/pipeline/data/audit/audit_file.csv", index=False)







'''
transformation

'''




import pandas as pd

path_output="C:/Users/KIIT/Desktop/pollution_project/pipeline/output/"
from pipeline.src.transformation.transformer  import   (compute_daily_exceedances,compute_aqi
                                                        ,compute_emission_load,compute_rolling_24h,
                                                        compute_source_contribution,    compute_compliance_rate
                                                        ,detect_pollution_episodes, compute_spatial_interpolation
                                                        ,compute_health_risk_index,compute_seasonality_profiles
                                                        ,compute_meteorology_join,compute_sector_emission_factors
                                                        ,compute_drift_alarms,compute_gap_fill_metrics
                                                        , compute_regulatory_reports, compute_forecast_features,
                                                        compute_hotspot_ranking, compute_control_measure_impact,
                                                        compute_penalty_estimation,compute_open_data_extract
                                                        )




df = pd.read_csv("C:/Users/KIIT/Desktop/pollution_project/pipeline/data/cleaned/cleaned.csv")
print(df.info())



#1
result = compute_daily_exceedances(df, pm25_limit=60, so2_limit=80, nox_limit=200)
result.to_csv(f"{path_output}+q1_daily_exceedances.csv", index=False)
print("Saved successfully for question 1")

#2
q2_result = compute_aqi(df)
q2_result.to_csv(f"{path_output}q2_aqi.csv", index=False)



#3
q3_result = compute_emission_load(df)
q3_result.to_csv(f"{path_output}q3_emission_load.csv", index=False)


#4
q4_result = compute_rolling_24h(df)
q4_result.to_csv(f"{path_output}q4_rolling_24h.csv", index=False)



#5
master=pd.read_csv("C:/Users/KIIT/Desktop/pollution_project/pipeline/data/raw/Master_For_5_11 (1).csv")

q5_result = compute_source_contribution(df, master)
q5_result.to_csv(f"{path_output}q5_source_contribution.csv", index=False)


#6
q6_result = compute_compliance_rate(df, pm25_limit=150, so2_limit=200, nox_limit=300)
q6_result.to_csv(f"{path_output}q6_compliance_rate.csv", index=False)



#7
q7_result = detect_pollution_episodes(df, pm25_limit=150, so2_limit=200, nox_limit=300, min_duration_records=3)
q7_result.to_csv(f"{path_output}q7_pollution_episodes.csv", index=False)


#8
q8_grids = compute_spatial_interpolation(df, grid_size=100, save_plots=True, output_dir=path_output)



#9
q9_result = compute_health_risk_index(df, pm25_safe=15.0)
q9_result.to_csv(f"{path_output}q9_health_risk_index.csv", index=False)





#10
q10_profiles = compute_seasonality_profiles(df, save_plots=True, output_dir=path_output)
q10_profiles["diurnal"].to_csv(f"{path_output}q10_diurnal_profile.csv", index=False)
q10_profiles["weekly"].to_csv(f"{path_output}q10_weekly_profile.csv", index=False)



#11
df_merged = compute_meteorology_join(df, master)
df_merged.to_csv(f"{path_output}q11_meteorology_join.csv", index=False)



#12
plant_stack_mapping=pd.read_csv("C:/Users/KIIT/Desktop/pollution_project/pipeline/data/raw/plant_stack_mapping_updated.csv")

df_with_sectors, q12_sector_summary = compute_sector_emission_factors(
        df,
        plant_stack_mapping,
        unmatched_strategy="drop"
    )
q12_sector_summary.to_csv(f"{path_output}q12_sector_emissions.csv", index=False)



#13
q13_result = compute_drift_alarms(df, window=12, threshold=2.5, min_drift_count=2)
q13_result.to_csv(f"{path_output}q13_drift_alarms.csv", index=False)


#14
q14_result = compute_gap_fill_metrics(df)
q14_result.to_csv(f"{path_output}q14_gap_fill_metrics.csv", index=False)



#15
q15_stack, q15_ambient = compute_regulatory_reports(df)
q15_stack.to_csv(f"{path_output}q15_stack_report.csv", index=False)
q15_ambient.to_csv(f"{path_output}q15_ambient_report.csv", index=False)


df_merged=pd.read_csv(f"{path_output}q11_meteorology_join.csv")


#16
q16_df, q16_features = compute_forecast_features(
        df_merged,
        lag_steps=[1, 3, 6],
        roll_window=6
    )
q16_df.to_csv(f"{path_output}q16_forecast_features.csv", index=False)



#17
q17_result = compute_hotspot_ranking(df, pm25_limit=150, so2_limit=200, nox_limit=300)
q17_result.to_csv(f"{path_output}q17_hotspot_ranking.csv", index=False)



# 18
q18_df, q18_impact, q18_reduction = compute_control_measure_impact(
        df,
        reduction_factor=0.3,
        split_time=None        
    )
q18_impact.to_csv(f"{path_output}q18_impact.csv")
q18_reduction.to_csv(f"{path_output}q18_reduction.csv")


#19
q19_result =compute_penalty_estimation(
        df,
        pm25_limit=150,
        so2_limit=200,
        nox_limit=300,
        penalty_rates={"PM2.5": 500, "SO2": 400, "NOx": 450}
    )
q19_result.to_csv(f"{path_output}q19_penalty_estimation.csv", index=False)



#20
q20_result = compute_open_data_extract(
        df,
        coord_precision=3,
        stack_id_chars=5,
        lat_col="Lat",
        lon_col="Lon",
        output_dir=path_output
    )