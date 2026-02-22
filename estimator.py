import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
import joblib

# Load dataset
df = pd.read_csv("data/Bengaluru_House_Data.csv")

# Drop rows with missing important values
df = df.dropna(subset=["size", "total_sqft", "bath", "price", "location"])

# ✅ Extract BHK from 'size' column
df["bhk"] = df["size"].apply(lambda x: int(str(x).split(" ")[0]) if isinstance(x, str) else None)

# Drop rows where BHK could not be extracted
df = df.dropna(subset=["bhk"])

# Clean total_sqft (handle ranges like "1200-1500")
def convert_sqft(x):
    try:
        if "-" in str(x):
            tokens = x.split("-")
            return (float(tokens[0]) + float(tokens[1])) / 2
        else:
            return float(x)
    except:
        return None

df["total_sqft"] = df["total_sqft"].apply(convert_sqft)
df = df.dropna(subset=["total_sqft"])

# Final dataframe
data = df[["location", "total_sqft", "bath", "bhk", "price"]].copy()

# Encode categorical 'location'
data["location"] = data["location"].str.strip()
location_dummies = pd.get_dummies(data["location"], drop_first=True)

# Features and target
X = pd.concat([data.drop(["price", "location"], axis=1), location_dummies], axis=1)
y = data["price"]

# Train-test split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train Linear Regression model
model = LinearRegression()
model.fit(X_train, y_train)

# Save model
joblib.dump(model, "house_price_model.pkl")

print("✅ Model trained successfully and saved as house_price_model.pkl")
