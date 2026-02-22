import streamlit as st
from utils import load_model, predict_price

# Load model
model = load_model()

# Streamlit UI
st.set_page_config(page_title="House Plan Estimator", layout="wide")

st.title("🏠 House Plan Estimator")
st.write("Enter details of your house to estimate the price & plan.")

# Input form
with st.form("house_form"):
    area = st.number_input("Total Area (sq ft)", min_value=500, max_value=10000, value=1200, step=50)
    bedrooms = st.number_input("Number of Bedrooms", min_value=1, max_value=10, value=3)
    bathrooms = st.number_input("Number of Bathrooms", min_value=1, max_value=10, value=2)
    floors = st.number_input("Number of Floors", min_value=1, max_value=5, value=1)

    submitted = st.form_submit_button("Estimate Price")

if submitted:
    features = [area, bedrooms, bathrooms, floors]
    price = predict_price(model, features)
    st.success(f"💰 Estimated House Price: **₹{price:,.2f}**")
