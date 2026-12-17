import pandas as pd, re
df = pd.read_csv('data/seed_complaints.csv')
def detect(t):
    t = str(t)
    if re.search(r'[\u0900-\u097F]', t): return 'Devanagari (Hindi/Marathi)'
    if re.search(r'[\u0C00-\u0C7F]', t): return 'Telugu'
    if re.search(r'[\u0B80-\u0BFF]', t): return 'Tamil'
    if re.search(r'[\u0980-\u09FF]', t): return 'Bengali'
    if re.search(r'\b(mein|hai|nahi|ho|gayi|ke|ka|ki|bahut|raha)\b', t.lower()): return 'Hinglish (Code-Mixed)'
    return 'English'
print(df['text'].apply(detect).value_counts())