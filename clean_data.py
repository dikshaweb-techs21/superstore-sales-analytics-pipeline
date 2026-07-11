import pandas as pd

# Read with a more permissive encoding
df = pd.read_csv("Sample - Superstore.csv", encoding="cp1252")

print(f"Rows loaded: {len(df)}")
print(df.columns.tolist())

# Clean up any remaining problematic characters column by column
for col in df.select_dtypes(include="object").columns:
    df[col] = df[col].astype(str).str.replace("\xa0", " ", regex=False)  # non-breaking space -> regular space
    df[col] = df[col].str.encode("ascii", errors="ignore").str.decode("ascii")  # strip any remaining non-ASCII chars

print(df.head())

# Save as clean UTF-8 CSV
df.to_csv("superstore_clean.csv", index=False, encoding="utf-8", quoting=1)

print("Saved clean file: superstore_clean.csv")