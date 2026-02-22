import matplotlib.pyplot as plt
import random

def generate_house_plan(sqft, bhk, bath, balcony):
    # Allocate areas proportionally
    hall_area = int(sqft * 0.25)
    kitchen_area = int(sqft * 0.1)
    bedroom_area = int((sqft * 0.4) / bhk)
    bath_area = int((sqft * 0.15) / bath) if bath > 0 else 0
    balcony_area = int((sqft * 0.1) / balcony) if balcony > 0 else 0

    # Create figure
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.set_xlim(0, 40)
    ax.set_ylim(0, 30)
    ax.set_title("Generated House Plan", fontsize=14, weight="bold")
    ax.axis("off")

    # Starting point
    x, y = 0, 0

    # Draw Hall
    ax.add_patch(plt.Rectangle((x, y), 20, 10, fill=None, edgecolor="blue", linewidth=2))
    ax.text(x+10, y+5, f"Hall\n{hall_area} sqft", ha="center", va="center")

    # Draw Kitchen
    ax.add_patch(plt.Rectangle((20, y), 10, 10, fill=None, edgecolor="green", linewidth=2))
    ax.text(25, y+5, f"Kitchen\n{kitchen_area} sqft", ha="center", va="center")

    # Draw Bedrooms
    for i in range(bhk):
        ax.add_patch(plt.Rectangle((x, 10+i*5), 15, 5, fill=None, edgecolor="brown", linewidth=2))
        ax.text(x+7.5, 12.5+i*5, f"Bedroom {i+1}\n{bedroom_area} sqft", ha="center", va="center")

    # Draw Bathrooms
    for i in range(bath):
        ax.add_patch(plt.Rectangle((15, 10+i*5), 5, 5, fill=None, edgecolor="red", linewidth=2))
        ax.text(17.5, 12.5+i*5, f"Bath {i+1}\n{bath_area} sqft", ha="center", va="center", fontsize=8)

    # Draw Balconies
    for i in range(balcony):
        ax.add_patch(plt.Rectangle((25, 10+i*3), 5, 3, fill=None, edgecolor="purple", linewidth=2))
        ax.text(27.5, 11.5+i*3, f"Balcony\n{balcony_area} sqft", ha="center", va="center", fontsize=8)

    plt.show()
