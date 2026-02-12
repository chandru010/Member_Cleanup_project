import pandas as pd
import numpy as np
import re

FINAL_OUTPUT = "members_final.csv"
QUARANTINE_OUTPUT = "quarantine.csv"


INPUT_FILE = "signup_clean.xlsx"

# Read first column as raw text
df_raw = pd.read_excel(INPUT_FILE, engine="openpyxl", header=None)

# Split by comma
df = df_raw[0].str.split(",", expand=True)

# Set first row as header
df.columns = df.iloc[0]
df = df[1:]

# Clean column names
df.columns = df.columns.str.strip().str.lower()

print("Columns found:", df.columns.tolist())



# ----------------------------
# STANDARDIZE DATES
# ----------------------------
def clean_date(date_value):
    try:
        return pd.to_datetime(date_value, errors="coerce")
    except:
        return pd.NaT

df["signup_date"] = df["signup_date"].apply(clean_date)

# Drop rows with invalid date
df = df.dropna(subset=["signup_date"])

# Convert to YYYY-MM-DD format
df["signup_date"] = df["signup_date"].dt.strftime("%Y-%m-%d")

# ----------------------------
# CLEAN STRINGS
# ----------------------------
for col in ["first_name", "last_name", "email", "plan"]:
    if col in df.columns:
        df[col] = df[col].astype(str).str.strip()

# ----------------------------
# LOW QUALITY LEAD DETECTION
# ----------------------------
def is_low_quality(row):
    test_patterns = r"(test|dummy|abc|asdf|qwerty)"
    
    name = str(row["name"]).lower()
    email = str(row["email"]).lower()

    if re.search(test_patterns, name):
        return True

    if not email or email == "nan":
        return True

    if re.search(test_patterns, email):
        return True

    if len(name.strip()) <= 2:
        return True

    return False

    
    # Very short name
    if len(row["first_name"]) <= 1:
        return True
    
    return False

df["is_low_quality"] = df.apply(is_low_quality, axis=1)

# Split quarantine
quarantine_df = df[df["is_low_quality"] == True].copy()
clean_df = df[df["is_low_quality"] == False].copy()

# Drop helper column
clean_df = clean_df.drop(columns=["is_low_quality"])
quarantine_df = quarantine_df.drop(columns=["is_low_quality"])

# ----------------------------
# MULTI-PLAN LOGIC
# ----------------------------

# Convert date back to datetime for sorting
clean_df["signup_date"] = pd.to_datetime(clean_df["signup_date"])

# Group by email
clean_df.sort_values("signup_date", ascending=False, inplace=True)

multi_plan_flag = (
    clean_df.groupby("email")["plan"]
    .nunique()
    .reset_index()
)

multi_plan_flag["is_multi_plan"] = multi_plan_flag["plan"] > 1
multi_plan_flag = multi_plan_flag[["email", "is_multi_plan"]]

# Keep only most recent signup per email
clean_df = clean_df.drop_duplicates(subset=["email"], keep="first")

# Merge multi-plan flag
clean_df = clean_df.merge(multi_plan_flag, on="email", how="left")

# Convert date back to string
clean_df["signup_date"] = clean_df["signup_date"].dt.strftime("%Y-%m-%d")

# ----------------------------
# SAVE FILES
# ----------------------------
clean_df.to_csv(FINAL_OUTPUT, index=False)
quarantine_df.to_csv(QUARANTINE_OUTPUT, index=False)

print("✅ members_final.csv created successfully")
print("🚫 quarantine.csv created successfully")
