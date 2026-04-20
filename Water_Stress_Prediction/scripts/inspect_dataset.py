import pandas as pd

path = 'dataset/jalgaon_water_stress_data.csv'
df = pd.read_csv(path)
print('Columns:', list(df.columns))
print('\nSample rows:')
print(df.head().to_string())
print('\nUnique stress_label:', df['stress_label'].unique())
print('\nCounts:\n', df['stress_label'].value_counts())
