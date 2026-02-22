import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
import pickle
import os

# Correct dataset path
data_path = os.path.join("data", "Bengaluru_House_Data.csv")

# Load dataset
df = pd.read_csv(data_path)

# Convert total_sqft to numeric (force errors to NaN, then drop them)
df["total_sqft_int"] = pd.to_numeric(df["total_sqft"], errors="coerce")
df = df.dropna(subset=["total_sqft_int", "bath", "price"])

# Fill missing balcony values with 0 (safe assumption)
if "balcony" in df.columns:
    df["balcony"] = df["balcony"].fillna(0)
else:
    df["balcony"] = 0  # if column is missing

# Features
X = df[["bath", "balcony", "total_sqft_int"]]
y = df["price"]

# Train-test split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train model
model = LinearRegression()
model.fit(X_train, y_train)

# Save trained model
with open("house_price_model.pkl", "wb") as f:
    pickle.dump(model, f)

print("✅ Model trained and saved successfully at house_price_model.pkl")
