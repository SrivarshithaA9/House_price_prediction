import matplotlib.pyplot as plt
import matplotlib.patches as patches

class HousePlan:
    def __init__(self, facing="East"):
        self.facing = facing
        self.fig, self.ax = plt.subplots(figsize=(10, 10))
        self.ax.set_xlim(0, 50)
        self.ax.set_ylim(0, 50)
        self.ax.set_aspect("equal")
        self.ax.axis("off")

    def draw_wall(self, x, y, w, h, color="black", lw=3):
        """Draw wall with thickness"""
        wall = patches.Rectangle((x, y), w, h, linewidth=lw, edgecolor=color, facecolor="none")
        self.ax.add_patch(wall)

    def draw_room(self, x, y, w, h, label):
        """Draw room with boundary and label"""
        self.draw_wall(x, y, w, h)
        self.ax.text(x + w/2, y + h/2, label, ha="center", va="center", fontsize=10, weight="bold")

    def draw_door(self, x, y, w, h, swing="right"):
        """Simple door as an arc"""
        door = patches.Arc((x, y), w, h, theta1=0, theta2=90, color="brown", lw=2)
        self.ax.add_patch(door)

    def draw_window(self, x, y, w, h):
        """Window as blue rectangle"""
        win = patches.Rectangle((x, y), w, h, linewidth=2, edgecolor="blue", facecolor="skyblue", alpha=0.5)
        self.ax.add_patch(win)

    def build(self):
        # Compound wall
        self.draw_wall(0, 0, 50, 50, lw=5)

        # Living room (entrance always here)
        self.draw_room(5, 25, 20, 20, "Living Room")
        self.draw_door(15, 25, 5, 5)  # Main entrance door

        # Bedroom
        self.draw_room(5, 5, 15, 15, "Bedroom")

        # Kitchen
        self.draw_room(25, 25, 15, 15, "Kitchen")
        self.draw_window(25, 35, 5, 1)

        # Bathroom
        self.draw_room(25, 5, 10, 10, "Bathroom")

        # Adjust orientation
        if self.facing == "West":
            self.ax.set_xlim(50, 0)
        elif self.facing == "South":
            self.ax.set_ylim(50, 0)
        elif self.facing == "North":
            pass  # default

        plt.show()


if __name__ == "__main__":
    plan = HousePlan(facing="East")  # change to West/North/South
    plan.build()
