def create_entry2_with_errors(df):
   
   
    entry2 = df[['Record_ID', 'Stack_ID', 'PM2.5', 'SO2', 'NOx']].copy()
    entry2.columns = ['Record_ID', 'Stack_ID', 'PM2.5_E2', 'SO2_E2', 'NOx_E2']

   
    if 10 in entry2.index:
        entry2.loc[10, 'PM2.5_E2'] += 5.5 
    if 50 in entry2.index:
        entry2.loc[50, 'SO2_E2'] = 999.9  
    if 100 in entry2.index:
        entry2.loc[100, 'NOx_E2'] = 0.0   
    return entry2