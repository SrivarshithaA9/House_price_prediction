import pickle
import os

MODEL_PATH = os.path.join("models", "house_price_model.pkl")

def load_model():
    with open(MODEL_PATH, "rb") as f:
        model = pickle.load(f)
    return model

def predict_price(model, features):
    return model.predict([features])[0]
