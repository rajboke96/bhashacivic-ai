import pandas as pd
from backend.config import MUMBAI_WARDS
df = pd.read_csv('data/seed_complaints.csv')
print('Missing in config:', set(df['ward']) - set(MUMBAI_WARDS))