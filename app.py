# app.py
import math
import json
import os
import io
import streamlit as st
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, FancyArrow, Arc
from dataclasses import dataclass
from typing import List, Tuple

# =======================================================
#                 GEOMETRY / CORE HELPERS
# =======================================================
Point = Tuple[float, float]

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def rotate_point(p: Point, center: Point, deg: float) -> Point:
    x, y = p
    cx, cy = center
    rad = math.radians(deg)
    cos_a, sin_a = math.cos(rad), math.sin(rad)
    dx, dy = x - cx, y - cy
    return (cx + dx * cos_a - dy * sin_a, cy + dx * sin_a + dy * cos_a)

def rect_to_poly(x, y, w, h) -> List[Point]:
    return [(x, y), (x+w, y), (x+w, y+h), (x, y+h)]

def rotate_poly(poly: List[Point], center: Point, deg: float) -> List[Point]:
    return [rotate_point(p, center, deg) for p in poly]

def poly_center(poly: List[Point]) -> Point:
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    return (sum(xs)/len(xs), sum(ys)/len(ys))

# =======================================================
#                       DATA CLASSES
# =======================================================
@dataclass
class Room:
    name: str
    poly: List[Point]
    color: str = "#f7f7f7"
    label_size: int = 10

@dataclass
class LinearFeature:
    p1: Point
    p2: Point
    color: str
    lw: float

@dataclass
class Door:
    center: Point
    width: float
    orientation: str  # 'N','S','E','W'
    color: str = "#8b5a2b"

# =======================================================
#                     DRAWING HELPERS
# =======================================================
def _wrap_label(text: str, max_chars: int) -> str:
    words = text.split()
    if not words:
        return text
    lines, current = [], words[0]
    for w in words[1:]:
        if len(current) + 1 + len(w) <= max_chars:
            current += " " + w
        else:
            lines.append(current)
            current = w
    lines.append(current)
    return "\n".join(lines)

def draw_room(ax, room: Room, outline="#111", wall_lw=2.4):
    poly = room.poly
    ax.add_patch(Polygon(poly, closed=True, facecolor=room.color, edgecolor=outline, linewidth=wall_lw))
    cx, cy = poly_center(poly)
    min_x, min_y = min(p[0] for p in poly), min(p[1] for p in poly)
    max_x, max_y = max(p[0] for p in poly), max(p[1] for p in poly)
    width = max_x - min_x; height = max_y - min_y
    margin_w = max(0.12 * width, 0.4); margin_h = max(0.12 * height, 0.4)
    avail_w = max(0.1, width - 2 * margin_w); avail_h = max(0.1, height - 2 * margin_h)
    base_font = int(max(6, min(room.label_size, math.floor(min(avail_w, avail_h) * 1.2))))
    max_chars_line = max(6, int(avail_w * 2.5))
    wrapped = _wrap_label(room.name, max_chars_line)
    num_lines = wrapped.count("\n") + 1
    max_font_by_height = int(max(6, (avail_h / (0.9 * num_lines))))
    adaptive_size = min(base_font, max_font_by_height)
    adaptive_size = clamp(adaptive_size, 6, 14)
    ax.text(cx, cy, wrapped, ha="center", va="center", fontsize=adaptive_size, weight="bold")

def draw_linear(ax, feat: LinearFeature):
    ax.plot([feat.p1[0], feat.p2[0]], [feat.p1[1], feat.p2[1]], color=feat.color, linewidth=feat.lw)

def draw_door(ax, door: Door):
    w = door.width; t = 0.5
    x, y = door.center
    if door.orientation == 'S':
        r = Rectangle((x - w/2, y - t/2), w, t, facecolor=door.color, edgecolor="#222", linewidth=1)
        ax.add_patch(r)
        ax.add_patch(Arc((x - w/2, y), w, w, angle=0, theta1=0, theta2=90, color=door.color, linewidth=1))
    elif door.orientation == 'N':
        r = Rectangle((x - w/2, y - t/2), w, t, facecolor=door.color, edgecolor="#222", linewidth=1)
        ax.add_patch(r)
        ax.add_patch(Arc((x + w/2, y), w, w, angle=180, theta1=0, theta2=90, color=door.color, linewidth=1))
    elif door.orientation == 'E':
        r = Rectangle((x - t/2, y - w/2), t, w, facecolor=door.color, edgecolor="#222", linewidth=1)
        ax.add_patch(r)
        ax.add_patch(Arc((x, y - w/2), w, w, angle=90, theta1=0, theta2=90, color=door.color, linewidth=1))
    else:
        r = Rectangle((x - t/2, y - w/2), t, w, facecolor=door.color, edgecolor="#222", linewidth=1)
        ax.add_patch(r)
        ax.add_patch(Arc((x, y + w/2), w, w, angle=270, theta1=0, theta2=90, color=door.color, linewidth=1))

def draw_gate_gap(ax, edge: str, plot_w: float, plot_h: float, gap_w: float, wall_lw=3, color="#000"):
    if edge != 'S':
        ax.plot([0, plot_w], [0, 0], color=color, linewidth=wall_lw)
    else:
        gap_l = (plot_w - gap_w)/2
        ax.plot([0, gap_l], [0, 0], color=color, linewidth=wall_lw)
        ax.plot([gap_l + gap_w, plot_w], [0, 0], color=color, linewidth=wall_lw)
    if edge != 'N':
        ax.plot([0, plot_w], [plot_h, plot_h], color=color, linewidth=wall_lw)
    else:
        gap_l = (plot_w - gap_w)/2
        ax.plot([0, gap_l], [plot_h, plot_h], color=color, linewidth=wall_lw)
        ax.plot([gap_l + gap_w, plot_w], [plot_h, plot_h], color=color, linewidth=wall_lw)
    if edge != 'W':
        ax.plot([0, 0], [0, plot_h], color=color, linewidth=wall_lw)
    else:
        gap_l = (plot_h - gap_w)/2
        ax.plot([0, 0], [0, gap_l], color=color, linewidth=wall_lw)
        ax.plot([0, 0], [gap_l + gap_w, plot_h], color=color, linewidth=wall_lw)
    if edge != 'E':
        ax.plot([plot_w, plot_w], [0, plot_h], color=color, linewidth=wall_lw)
    else:
        gap_l = (plot_h - gap_w)/2
        ax.plot([plot_w, plot_w], [0, gap_l], color=color, linewidth=wall_lw)
        ax.plot([plot_w, plot_w], [gap_l + gap_w, plot_h], color=color, linewidth=wall_lw)

# =======================================================
#                  GENERATORS (facing-aware)
# =======================================================
def generate_ground_floor(
    plot_w: float, plot_h: float,
    setback_front: float, setback_rear: float, setback_left: float, setback_right: float,
    bedrooms: int, bathrooms_on_floor: int, attach_bath_master: bool,
    include_stair: bool, include_utility: bool, facing: str = "South"
):
    """
    Facing-aware ground floor generator.
    bathrooms_on_floor: number of bathrooms to create on this floor (distributed externally)
    """
    bx0 = setback_left; by0 = setback_front
    bw = plot_w - setback_left - setback_right
    bh = plot_h - setback_front - setback_rear

    rooms: List[Room] = []; doors: List[Door] = []; windows: List[LinearFeature] = []

    # Determine parking depth as a proportion of plot depth (larger than before)
    parking_depth = clamp(bh * 0.18, 8.0, 18.0)  # use 18% of depth, within sensible bounds
    # Parking will sit at front (by0 -> by0 + parking_depth)
    parking_poly = rect_to_poly(bx0, by0, bw, parking_depth)
    rooms.append(Room("Parking (Front)", parking_poly, "#e8f0d8", 10))

    # After parking, the "house" starts:
    house_start_y = by0 + parking_depth
    house_bh = by0 + bh - house_start_y  # remaining vertical buildable height for rooms

    # If too little room after parking -> reduce parking_depth proportionally
    if house_bh < 20:
        # scale down parking depth to leave at least 20' for house area
        shortage = 20 - house_bh
        reduce_by = min(parking_depth - 4.0, shortage)  # don't reduce below 4'
        parking_depth -= reduce_by
        parking_poly = rect_to_poly(bx0, by0, bw, parking_depth)
        # update room entry
        rooms[-1] = Room("Parking (Front)", parking_poly, "#e8f0d8", 10)
        house_start_y = by0 + parking_depth
        house_bh = by0 + bh - house_start_y

    # SOUTH canonical (left public column)
    if facing == "South" or facing == "North":
        corr_w = clamp(bw * 0.08, 3.0, 4.0)
        left_w = bw * 0.55
        right_w = bw - corr_w - left_w

        # Row depths adapted to remaining house_bh
        living_d = clamp(house_bh * 0.32, 12, 18)
        dining_d = clamp(house_bh * 0.16, 9, 12)
        kitchen_d = clamp(house_bh * 0.16, 8, 10)
        util_d = 4.0 if include_utility else 0.0
        used_left = living_d + dining_d + kitchen_d + util_d
        if used_left > house_bh:
            scale = house_bh / used_left
            living_d *= scale; dining_d *= scale; kitchen_d *= scale; util_d *= scale

        xL = bx0; y = house_start_y
        living_poly = rect_to_poly(xL, y, left_w, living_d)
        rooms.append(Room("Living", living_poly, "#e7f1ff", 10))
        # Main entrance door now connects parking -> living (center on the parking / living interface)
        doors.append(Door(center=(xL + left_w/2, house_start_y), width=3.5, orientation='S'))
        windows.append(LinearFeature((xL + 2, y + living_d), (xL + left_w - 2, y + living_d), "#1f77b4", 2))
        y += living_d

        dining_poly = rect_to_poly(xL, y, left_w, dining_d)
        rooms.append(Room("Dining", dining_poly, "#fff9e6", 10))
        y += dining_d

        kitchen_poly = rect_to_poly(xL, y, left_w * 0.65, kitchen_d)
        rooms.append(Room("Kitchen", kitchen_poly, "#ffe8d6", 10))
        if include_utility:
            util_poly = rect_to_poly(xL + left_w * 0.65, y, left_w * 0.35, util_d if util_d>0 else kitchen_d*0.4)
            rooms.append(Room("Utility", util_poly, "#f2f2f2", 9))
            ux0, uy0 = util_poly[0]; uw = util_poly[1][0] - ux0; uh = util_poly[2][1] - uy0
            windows.append(LinearFeature((ux0 + 1, uy0 + uh), (ux0 + uw - 1, uy0 + uh), "#1f77b4", 2))
        kx0, ky0 = kitchen_poly[0]; kw = kitchen_poly[1][0] - kx0; kh = kitchen_poly[2][1] - ky0
        windows.append(LinearFeature((kx0 + 1, ky0 + kh), (kx0 + kw - 3, ky0 + kh), "#1f77b4", 2))
        y += kitchen_d + (util_d if include_utility else 0)

        # Right column (Private): Bedrooms + Baths - start at house_start_y
        xR = bx0 + left_w + corr_w; yR = house_start_y
        private_available_bh = by0 + bh - yR

        bed_front_d = clamp(private_available_bh * 0.25, 11, 14)
        bed_front_poly = rect_to_poly(xR, yR, right_w, bed_front_d)
        rooms.append(Room("Bedroom 1", bed_front_poly, "#e6f7e6", 10))
        doors.append(Door(center=(xR - 0.1, yR + bed_front_d/2), width=3.0, orientation='W'))
        windows.append(LinearFeature((xR + 1, yR + bed_front_d), (xR + right_w - 1, yR + bed_front_d), "#1f77b4", 2))
        yR += bed_front_d

        # place the number of bathrooms requested on this floor in the private column,
        # stacking vertically. Use typical bathroom depth clamp.
        common_bath_count = max(0, bathrooms_on_floor)
        for bi in range(common_bath_count):
            common_bath_d = clamp(private_available_bh * 0.12, 6, 8)
            common_bath_poly = rect_to_poly(xR, yR, right_w * 0.55, common_bath_d)
            name_suffix = f" {bi+1}" if common_bath_count > 1 else ""
            rooms.append(Room(f"Common Bath{name_suffix}", common_bath_poly, "#ffd9d9", 9))
            doors.append(Door(center=(xR - 0.1, yR + common_bath_d/2), width=2.6, orientation='W'))
            yR += common_bath_d

        have_mid_bed = bedrooms >= 3
        if have_mid_bed:
            mid_d = clamp(private_available_bh * 0.2, 10, 12)
            mid_poly = rect_to_poly(xR, yR, right_w, mid_d)
            rooms.append(Room("Bedroom 2", mid_poly, "#e6f7e6", 10))
            doors.append(Door(center=(xR - 0.1, yR + mid_d/2), width=3.0, orientation='W'))
            windows.append(LinearFeature((xR + 1, yR + mid_d), (xR + right_w - 1, yR + mid_d), "#1f77b4", 2))
            yR += mid_d

        master_d = max(by0 + bh - yR, 12)
        master_poly = rect_to_poly(xR, yR, right_w, master_d)
        rooms.append(Room("Master Bedroom", master_poly, "#e6f7e6", 10))
        doors.append(Door(center=(xR - 0.1, yR + master_d/2), width=3.0, orientation='W'))
        windows.append(LinearFeature((xR + 1, yR + master_d), (xR + right_w - 1, yR + master_d), "#1f77b4", 2))

        if attach_bath_master:
            att_w = right_w * 0.55; att_d = clamp(master_d * 0.38, 6, 8)
            att_poly = rect_to_poly(xR, yR, att_w, att_d)
            rooms.append(Room("Attached Bath", att_poly, "#ffd9d9", 9))
            doors.append(Door(center=(xR - 0.1, yR + att_d/2), width=2.6, orientation='W'))

        if include_stair:
            st_w = clamp(bw * 0.18, 5.5, 7.0)
            st_d = clamp(house_bh * 0.18, 9.0, 11.0)
            st_x = bx0 + left_w - st_w; st_y = house_start_y + living_d - st_d/2
            stair_poly = rect_to_poly(st_x, st_y, st_w, st_d)
            rooms.append(Room("Stair", stair_poly, "#eee", 9))
            doors.append(Door(center=(st_x + st_w/2, st_y - 0.1), width=3.0, orientation='S'))

        buildable_poly = rect_to_poly(bx0, by0, bw, bh)

        # If facing is North, mirror vertically
        if facing == "North":
            mirrored_rooms = []
            mirrored_doors = []
            mirrored_windows = []
            for r in rooms:
                mirrored = [ (p[0], by0 + bh - (p[1]-by0)) for p in r.poly ]
                mirrored_rooms.append(Room(r.name, mirrored, r.color, r.label_size))
            for d in doors:
                cx, cy = d.center
                newc = (cx, by0 + bh - (cy - by0))
                dir_map = {'S':'N','N':'S','E':'W','W':'E'}
                mirrored_doors.append(Door(newc, d.width, dir_map[d.orientation], d.color))
            for w in windows:
                p1 = (w.p1[0], by0 + bh - (w.p1[1]-by0))
                p2 = (w.p2[0], by0 + bh - (w.p2[1]-by0))
                mirrored_windows.append(LinearFeature(p1, p2, w.color, w.lw))
            buildable_poly = [ (p[0], by0 + bh - (p[1]-by0)) for p in buildable_poly ]
            return mirrored_rooms, mirrored_doors, mirrored_windows, buildable_poly

        return rooms, doors, windows, buildable_poly

    # EAST/WEST custom layouts (add front parking and shift everything down)
    side = facing  # 'East' or 'West'
    public_w = clamp(bw * 0.55, bw * 0.4, bw * 0.75)
    service_w = bw - public_w

    # After a front parking strip, public column y starts at house_start_y
    pub_x = bx0 + service_w if side == "East" else bx0
    pub_y = house_start_y
    svc_x = bx0 if side == "East" else bx0 + public_w
    svc_y = house_start_y

    # Public column split into Living -> Dining -> Kitchen
    living_h = clamp((by0 + bh - house_start_y) * 0.36, 12, 18)
    dining_h = clamp((by0 + bh - house_start_y) * 0.16, 9, 12)
    kitchen_h = clamp((by0 + bh - house_start_y) * 0.16, 8, 10)
    util_h = 4.0 if include_utility else 0.0
    used = living_h + dining_h + kitchen_h + util_h
    if used > (by0 + bh - house_start_y):
        scale = (by0 + bh - house_start_y) / used
        living_h *= scale; dining_h *= scale; kitchen_h *= scale; util_h *= scale

    # Living area
    living_poly = rect_to_poly(pub_x, pub_y, public_w, living_h)
    rooms.append(Room("Living", living_poly, "#e7f1ff", 10))
    # Entrance door connects parking->living (door on east/west edge at center of living)
    if side == "East":
        doors.append(Door(center=(pub_x + public_w, pub_y + living_h/2), width=3.5, orientation='E'))
    else:
        doors.append(Door(center=(pub_x, pub_y + living_h/2), width=3.5, orientation='W'))

    windows.append(LinearFeature((pub_x + 0.8, pub_y + living_h), (pub_x + public_w - 0.8, pub_y + living_h), "#1f77b4", 2))
    yoff = living_h

    dining_poly = rect_to_poly(pub_x, pub_y + yoff, public_w, dining_h)
    rooms.append(Room("Dining", dining_poly, "#fff9e6", 10))
    yoff += dining_h

    kitchen_poly = rect_to_poly(pub_x, pub_y + yoff, public_w * 0.65, kitchen_h)
    rooms.append(Room("Kitchen", kitchen_poly, "#ffe8d6", 10))
    if include_utility:
        util_poly = rect_to_poly(pub_x + public_w * 0.65, pub_y + yoff, public_w * 0.35, util_h if util_h>0 else kitchen_h*0.4)
        rooms.append(Room("Utility", util_poly, "#f2f2f2", 9))
        ux0, uy0 = util_poly[0]; uw = util_poly[1][0] - ux0; uh = util_poly[2][1] - uy0
        windows.append(LinearFeature((ux0 + 1, uy0 + uh), (ux0 + uw - 1, uy0 + uh), "#1f77b4", 2))
    kx0, ky0 = kitchen_poly[0]; kw = kitchen_poly[1][0] - kx0; kh = kitchen_poly[2][1] - ky0
    windows.append(LinearFeature((kx0 + 0.6, ky0 + kh), (kx0 + kw - 0.6, ky0 + kh), "#1f77b4", 2))

    # Service side bedrooms start at svc_y
    sx_x = svc_x; sy = svc_y
    bed_h = clamp((by0 + bh - house_start_y) * 0.28, 10, 13)
    bed1 = rect_to_poly(sx_x, sy, service_w, bed_h)
    rooms.append(Room("Bedroom 1", bed1, "#e6f7e6", 10))
    doors.append(Door(center=(sx_x + service_w, sy + bed_h/2), width=3.0, orientation='E' if side=='East' else 'W'))
    windows.append(LinearFeature((sx_x + 0.8, sy + bed_h), (sx_x + service_w - 0.8, sy + bed_h), "#1f77b4", 2))
    sy += bed_h

    # Create requested number of bathrooms on the service side (stacked)
    cb_d = clamp((by0 + bh - house_start_y) * 0.12, 6, 8)
    for bi in range(max(0, bathrooms_on_floor)):
        cb_poly = rect_to_poly(sx_x, sy, service_w * 0.6, cb_d)
        name_suffix = f" {bi+1}" if bathrooms_on_floor > 1 else ""
        rooms.append(Room(f"Common Bath{name_suffix}", cb_poly, "#ffd9d9", 9))
        doors.append(Door(center=(sx_x + (service_w * 0.6), sy + cb_d/2), width=2.6, orientation='E' if side=='East' else 'W'))
        sy += cb_d

    if bedrooms >= 3:
        b2_d = clamp((by0 + bh - house_start_y) * 0.22, 10, 12)
        b2_poly = rect_to_poly(sx_x, sy, service_w, b2_d)
        rooms.append(Room("Bedroom 2", b2_poly, "#e6f7e6", 10))
        doors.append(Door(center=(sx_x + service_w, sy + b2_d/2), width=3.0, orientation='E' if side=='East' else 'W'))
        windows.append(LinearFeature((sx_x + 0.8, sy + b2_d), (sx_x + service_w - 0.8, sy + b2_d), "#1f77b4", 2))
        sy += b2_d

    master_d = max(by0 + bh - sy, 11)
    master_poly = rect_to_poly(sx_x, sy, service_w, master_d)
    rooms.append(Room("Master Bedroom", master_poly, "#e6f7e6", 10))
    doors.append(Door(center=(sx_x + service_w, sy + master_d/2), width=3.0, orientation='E' if side=='East' else 'W'))
    if attach_bath_master:
        att_w = service_w * 0.6; att_d = clamp(master_d * 0.36, 6, 8)
        att_poly = rect_to_poly(sx_x, sy, att_w, att_d)
        rooms.append(Room("Attached Bath", att_poly, "#ffd9d9", 9))
        doors.append(Door(center=(sx_x + att_w, sy + att_d/2), width=2.6, orientation='E' if side=='East' else 'W'))

    # Stair position near public & service junction (shifted down by parking)
    if include_stair:
        st_w = clamp(bw * 0.12, 4.5, 6.5)
        st_h = clamp((by0 + bh - house_start_y) * 0.18, 8.5, 11.0)
        # place stair near junction
        if side == "East":
            st_x = pub_x - st_w - 0.2
        else:
            st_x = pub_x + public_w + 0.2 - st_w
        st_y = house_start_y + living_h - st_h/2
        stair_poly = rect_to_poly(st_x, st_y, st_w, st_h)
        rooms.append(Room("Stair", stair_poly, "#eee", 9))
        doors.append(Door(center=(st_x + st_w/2, st_y - 0.1), width=3.0, orientation='S'))

    buildable_poly = rect_to_poly(bx0, by0, bw, bh)
    return rooms, doors, windows, buildable_poly

# --------------------------
# First floor generator (facing-aware)
# --------------------------
def generate_first_floor(
    plot_w: float, plot_h: float,
    setback_front: float, setback_rear: float, setback_left: float, setback_right: float,
    bedrooms: int, bathrooms_on_floor: int, include_stair: bool, attach_bath_master: bool, facing: str = "South"
):
    """
    First floor layout adapted to facing:
    bathrooms_on_floor: number of baths to create on this floor.
    """
    bx0 = setback_left; by0 = setback_front
    bw = plot_w - setback_left - setback_right
    bh = plot_h - setback_front - setback_rear
    rooms: List[Room] = []; doors: List[Door] = []; windows: List[LinearFeature] = []

    if facing in ("South", "North"):
        left_w = bw * 0.58
        balc_d = clamp(bh * 0.08, 4.0, 6.0)
        balcony_poly = rect_to_poly(bx0, by0, left_w, balc_d)
        rooms.append(Room("Balcony (Open)", balcony_poly, "#eef7ff", 9))
        lounge_d = clamp(bh * 0.24, 10, 16)
        lounge_poly = rect_to_poly(bx0, by0 + balc_d, left_w, lounge_d)
        rooms.append(Room("Family Lounge", lounge_poly, "#e7fff3", 10))
        study_d = clamp(bh * 0.12, 6.0, 8.0); study_w = left_w * 0.45
        study_poly = rect_to_poly(bx0, by0 + balc_d + lounge_d, study_w, study_d)
        rooms.append(Room("Study / Home Office", study_poly, "#f7f1ff", 9))
        puja_w = left_w - study_w
        puja_poly = rect_to_poly(bx0 + study_w, by0 + balc_d + lounge_d, puja_w, clamp(study_d * 0.65, 4.0, 5.5))
        rooms.append(Room("Puja / Store", puja_poly, "#fff9e6", 9))
        corr_w = clamp(bw * 0.08, 3.0, 4.0); rooms.append(Room("Corridor", rect_to_poly(bx0 + left_w, by0, corr_w, bh), "#f9f9f9", 8))
        xR = bx0 + left_w + corr_w; yR = by0
        bed1_d = clamp(bh * 0.22, 10, 13)
        rooms.append(Room("Bedroom A", rect_to_poly(xR, yR, bw - (left_w + corr_w - bx0), bed1_d), "#e6f7e6", 10))
        doors.append(Door(center=(xR - 0.1, yR + bed1_d/2), width=3.0, orientation='W'))
        yR += bed1_d

        # Create bathrooms_on_floor in the private/right column stacked
        cbath_d = clamp(bh * 0.14, 6.5, 9)
        for bi in range(max(0, bathrooms_on_floor)):
            name_suffix = f" {bi+1}" if bathrooms_on_floor > 1 else ""
            rooms.append(Room(f"Common Bath{name_suffix}", rect_to_poly(xR, yR, (bw - (left_w + corr_w - bx0)) * 0.58, cbath_d), "#ffd9d9", 9))
            doors.append(Door(center=(xR - 0.1, yR + cbath_d/2), width=2.6, orientation='W'))
            yR += cbath_d

        if bedrooms >= 3:
            bed2_d = clamp(bh * 0.2, 10, 12)
            rooms.append(Room("Bedroom B", rect_to_poly(xR, yR, bw - (left_w + corr_w - bx0), bed2_d), "#e6f7e6", 10))
            doors.append(Door(center=(xR - 0.1, yR + bed2_d/2), width=3.0, orientation='W'))
            yR += bed2_d
        master_d = max(by0 + bh - yR, 11.5)
        rooms.append(Room("Master Bedroom (FF)", rect_to_poly(xR, yR, bw - (left_w + corr_w - bx0), master_d), "#e6f7e6", 10))
        doors.append(Door(center=(xR - 0.1, yR + master_d/2), width=3.0, orientation='W'))
        if attach_bath_master:
            att_w = (bw - (left_w + corr_w - bx0)) * 0.58; att_d = clamp(master_d * 0.38, 6, 8)
            rooms.append(Room("Attached Bath (FF)", rect_to_poly(xR, yR, att_w, att_d), "#ffd9d9", 9))
        if include_stair:
            st_w = clamp(bw * 0.18, 5.5, 7.0); st_d = clamp(bh * 0.16, 8.5, 10.5)
            st_x = bx0 + left_w - st_w; st_y = by0 + balc_d + (lounge_d * 0.5) - (st_d * 0.5)
            rooms.append(Room("Stair", rect_to_poly(st_x, st_y, st_w, st_d), "#eee", 9))
            doors.append(Door(center=(st_x + st_w/2, st_y - 0.1), width=3.0, orientation='S'))
        buildable_poly = rect_to_poly(bx0, by0, bw, bh)
        # mirror for North if needed:
        if facing == "North":
            mirrored_rooms = []
            mirrored_doors = []
            mirrored_windows = []
            for r in rooms:
                mirrored = [ (p[0], by0 + bh - (p[1]-by0)) for p in r.poly ]
                mirrored_rooms.append(Room(r.name, mirrored, r.color, r.label_size))
            for d in doors:
                cx, cy = d.center; newc = (cx, by0 + bh - (cy - by0))
                dir_map = {'S':'N','N':'S','E':'W','W':'E'}
                mirrored_doors.append(Door(newc, d.width, dir_map[d.orientation], d.color))
            buildable_poly = [ (p[0], by0 + bh - (p[1]-by0)) for p in buildable_poly ]
            return mirrored_rooms, mirrored_doors, mirrored_windows, buildable_poly
        return rooms, doors, windows, buildable_poly

    # EAST/WEST version: lounge near entrance side
    side = facing
    public_w = clamp(bw * 0.55, bw * 0.4, bw * 0.75)
    service_w = bw - public_w
    if side == "East":
        pub_x = bx0 + service_w; svc_x = bx0; ent_orient = 'E'
    else:
        pub_x = bx0; svc_x = bx0 + public_w; ent_orient = 'W'

    # Balcony (front across public column)
    balc_d = clamp(bh * 0.08, 4.0, 6.0)
    balcony_poly = rect_to_poly(pub_x, by0, public_w, balc_d)
    rooms.append(Room("Balcony (Open)", balcony_poly, "#eef7ff", 9))
    lounge_d = clamp(bh * 0.24, 11.0, 16.0)
    lounge_poly = rect_to_poly(pub_x, by0 + balc_d, public_w, lounge_d)
    rooms.append(Room("Family Lounge", lounge_poly, "#e7fff3", 10))
    study_d = clamp(bh * 0.12, 6.0, 8.0); study_w = public_w * 0.45
    study_poly = rect_to_poly(pub_x, by0 + balc_d + lounge_d, study_w, study_d)
    rooms.append(Room("Study / Home Office", study_poly, "#f7f1ff", 9))
    puja_poly = rect_to_poly(pub_x + study_w, by0 + balc_d + lounge_d, public_w - study_w, clamp(study_d * 0.65, 4.0, 5.5))
    rooms.append(Room("Puja / Store", puja_poly, "#fff9e6", 9))
    # Corridor as full-height thin strip (here for first floor; keep as-is)
    corr_w = clamp(bw * 0.08, 3.0, 4.0)
    if side == "East":
        corr_x = bx0 + public_w  # corridor between public and service
    else:
        corr_x = bx0 + (bw - public_w) - corr_w
    rooms.append(Room("Corridor", rect_to_poly(corr_x, by0, corr_w, bh), "#f9f9f9", 8))

    # Service side bedrooms on other half
    sx = svc_x; sy = by0
    bed1_h = clamp(bh * 0.22, 10, 13)
    rooms.append(Room("Bedroom A", rect_to_poly(sx, sy, service_w, bed1_h), "#e6f7e6", 10))
    doors.append(Door(center=(sx + service_w if side=='West' else sx, sy + bed1_h/2), width=3.0, orientation=('W' if side=='West' else 'E')))
    windows.append(LinearFeature((sx + 0.8, sy + bed1_h), (sx + service_w - 0.8, sy + bed1_h), "#1f77b4", 2))
    sy += bed1_h

    # Create bathrooms_on_floor in service column stacked
    cb_d = clamp(bh * 0.14, 6.5, 9)
    for bi in range(max(0, bathrooms_on_floor)):
        rooms.append(Room(f"Common Bath {bi+1}" if bathrooms_on_floor > 1 else "Common Bath", rect_to_poly(sx, sy, service_w * 0.58, cb_d), "#ffd9d9", 9))
        doors.append(Door(center=(sx + service_w * 0.58 if side=='West' else sx, sy + cb_d/2), width=2.6, orientation=('W' if side=='West' else 'E')))
        sy += cb_d

    if bedrooms >= 3:
        b2_h = clamp(bh * 0.2, 10, 12)
        rooms.append(Room("Bedroom B", rect_to_poly(sx, sy, service_w, b2_h), "#e6f7e6", 10))
        doors.append(Door(center=(sx + service_w if side=='West' else sx, sy + b2_h/2), width=3.0, orientation=('W' if side=='West' else 'E')))
        windows.append(LinearFeature((sx + 0.8, sy + b2_h), (sx + service_w - 0.8, sy + b2_h), "#1f77b4", 2))
        sy += b2_h
    master_h = max(by0 + bh - sy, 11.5)
    rooms.append(Room("Master Bedroom (FF)", rect_to_poly(sx, sy, service_w, master_h), "#e6f7e6", 10))
    doors.append(Door(center=(sx + service_w if side=='West' else sx, sy + master_h/2), width=3.0, orientation=('W' if side=='West' else 'E')))
    if attach_bath_master:
        att_w = service_w * 0.58; att_d = clamp(master_h * 0.38, 6, 8)
        rooms.append(Room("Attached Bath (FF)", rect_to_poly(sx, sy, att_w, att_d), "#ffd9d9", 9))
    if include_stair:
        st_w = clamp(bw * 0.18, 5.5, 7.0); st_d = clamp(bh * 0.16, 8.5, 10.5)
        # place stair near junction of public and corridor
        if side == "East":
            st_x = pub_x - st_w - 0.2
        else:
            st_x = pub_x + public_w + 0.2 - st_w
        st_y = by0 + balc_d + (lounge_d * 0.5) - (st_d * 0.5)
        rooms.append(Room("Stair", rect_to_poly(st_x, st_y, st_w, st_d), "#eee", 9))
        doors.append(Door(center=(st_x + st_w/2, st_y - 0.1), width=3.0, orientation='S'))

    buildable_poly = rect_to_poly(bx0, by0, bw, bh)
    return rooms, doors, windows, buildable_poly

# --------------------------
# Second floor generator (facing-aware)
# --------------------------
def generate_second_floor(
    plot_w: float, plot_h: float,
    setback_front: float, setback_rear: float, setback_left: float, setback_right: float,
    bathrooms_on_floor: int, include_stair: bool, facing: str = "South"
):
    bx0 = setback_left; by0 = setback_front
    bw = plot_w - setback_left - setback_right
    bh = plot_h - setback_front - setback_rear
    rooms: List[Room] = []; doors: List[Door] = []; windows: List[LinearFeature] = []

    # Use similar ideas: if East/West, keep entrances/circulation aligned
    left_w = bw * 0.62
    terr_d = clamp(bh * 0.28, 12.0, 18.0)
    terrace_poly = rect_to_poly(bx0, by0, left_w, terr_d)
    rooms.append(Room("Terrace (Open)", terrace_poly, "#f0fff0", 10))
    lounge_d = clamp(bh * 0.16, 7.5, 10.0)
    lounge_poly = rect_to_poly(bx0, by0 + terr_d, left_w, lounge_d)
    rooms.append(Room("Pergola / Sit-out", lounge_poly, "#e7fff3", 9))
    hall_d = max(bh - terr_d - lounge_d, 11.0)
    hall_poly = rect_to_poly(bx0, by0 + terr_d + lounge_d, left_w, hall_d)
    rooms.append(Room("Multipurpose Hall", hall_poly, "#e7f1ff", 10))
    corr_w = clamp(bw * 0.08, 3.0, 4.0)
    rooms.append(Room("Corridor", rect_to_poly(bx0 + left_w, by0, corr_w, bh), "#f9f9f9", 8))
    xR = bx0 + left_w + corr_w; yR = by0
    serv_d = clamp(bh * 0.18, 8.5, 11.0)
    rooms.append(Room("Guest/Servant Room", rect_to_poly(xR, yR, bw - (left_w + corr_w - bx0), serv_d), "#fff9e6", 9))
    doors.append(Door(center=(xR - 0.1, yR + serv_d/2), width=3.0, orientation='W'))
    yR += serv_d
    wash_d = clamp(bh * 0.12, 5.5, 7.5)
    rooms.append(Room("Wash / Utility", rect_to_poly(xR, yR, (bw - (left_w + corr_w - bx0)) * 0.6, wash_d), "#ffd9d9", 9))
    doors.append(Door(center=(xR - 0.1, yR + wash_d/2), width=2.6, orientation='W'))
    yR += wash_d
    store_d = clamp(bh * 0.1, 4.5, 6.5)
    rooms.append(Room("Store", rect_to_poly(xR, yR, (bw - (left_w + corr_w - bx0)) * 0.6, store_d), "#f7f1ff", 9))
    doors.append(Door(center=(xR - 0.1, yR + store_d/2), width=2.6, orientation='W'))
    yR += store_d

    # Place bathrooms_on_floor as needed in the right column after store (stacked)
    cb_d = clamp(bh * 0.12, 5.5, 7.5)
    for bi in range(max(0, bathrooms_on_floor)):
        rooms.append(Room(f"Common Bath {bi+1}" if bathrooms_on_floor > 1 else "Common Bath", rect_to_poly(xR, yR, (bw - (left_w + corr_w - bx0)) * 0.6, cb_d), "#ffd9d9", 9))
        doors.append(Door(center=(xR - 0.1, yR + cb_d/2), width=2.6, orientation='W'))
        yR += cb_d

    rem_d = max(by0 + bh - yR, 8.0)
    if rem_d > 0.1:
        rooms.append(Room("Rear Terrace", rect_to_poly(xR, yR, bw - (left_w + corr_w - bx0), rem_d), "#f0fff0", 9))
    if include_stair:
        st_w = clamp(bw * 0.18, 5.5, 7.0); st_d = clamp(bh * 0.16, 8.5, 10.5)
        st_x = bx0 + left_w - st_w; st_y = by0 + terr_d + (lounge_d * 0.5) - (st_d * 0.5)
        rooms.append(Room("Stair", rect_to_poly(st_x, st_y, st_w, st_d), "#eee", 9))
        doors.append(Door(center=(st_x + st_w/2, st_y - 0.1), width=3.0, orientation='S'))
    buildable_poly = rect_to_poly(bx0, by0, bw, bh)
    return rooms, doors, windows, buildable_poly

# --------------------------
# Third floor generator (NEW) - different design (Guest + Gym + Terrace + Studio)
# --------------------------
def generate_third_floor(
    plot_w: float, plot_h: float,
    setback_front: float, setback_rear: float, setback_left: float, setback_right: float,
    bathrooms_on_floor: int, include_stair: bool, facing: str = "South"
):
    bx0 = setback_left; by0 = setback_front
    bw = plot_w - setback_left - setback_right
    bh = plot_h - setback_front - setback_rear

    rooms: List[Room] = []; doors: List[Door] = []; windows: List[LinearFeature] = []

    # Split left half large: Gym + Studio + small terrace; right half: Guest + Bath + small verandah
    left_w = bw * 0.58
    gym_d = clamp(bh * 0.26, 10.0, 14.0)
    gym_poly = rect_to_poly(bx0, by0, left_w, gym_d)
    rooms.append(Room("Gym", gym_poly, "#ffeef0", 10))
    windows.append(LinearFeature((bx0 + 1, by0 + gym_d), (bx0 + left_w - 1, by0 + gym_d), "#1f77b4", 2))

    studio_d = clamp(bh * 0.18, 7.0, 11.0)
    studio_poly = rect_to_poly(bx0, by0 + gym_d, left_w * 0.6, studio_d)
    rooms.append(Room("Artist Studio / Work", studio_poly, "#f0f7ff", 9))
    veranda_poly = rect_to_poly(bx0 + left_w * 0.6, by0 + gym_d, left_w * 0.4, clamp(studio_d * 0.6, 4.0, 6.0))
    rooms.append(Room("Mini Verandah", veranda_poly, "#eef7ee", 9))
    yoff = gym_d + studio_d

    terrace_h = max(bh - yoff, 9.0)
    terrace_poly = rect_to_poly(bx0, by0 + yoff, left_w, terrace_h)
    rooms.append(Room("Open Terrace (Left)", terrace_poly, "#f0fff0", 10))

    # Right side: Guest room + Bath + Tea / Verandah
    corr_w = clamp(bw * 0.08, 3.0, 4.0)
    xR = bx0 + left_w + corr_w
    guest_h = clamp(bh * 0.45, 10.0, 14.0)
    guest_poly = rect_to_poly(xR, by0, bw - (left_w + corr_w - bx0), guest_h)
    rooms.append(Room("Guest Room", guest_poly, "#fff9e6", 10))
    doors.append(Door(center=(xR - 0.1, by0 + guest_h/2), width=3.0, orientation='W'))
    yR = by0 + guest_h

    # Guest Bath (keep at least one) and then additional bathrooms_on_floor stacked if requested
    bath_h = clamp(bh * 0.12, 5.5, 8.0)
    # First, the primary guest bath
    rooms.append(Room("Guest Bath", rect_to_poly(xR, yR, (bw - (left_w + corr_w - bx0)) * 0.6, bath_h), "#ffd9d9", 9))
    doors.append(Door(center=(xR - 0.1, yR + bath_h/2), width=2.6, orientation='W'))
    yR += bath_h

    # If additional bathrooms requested for this floor, add them stacked below
    for bi in range(max(0, bathrooms_on_floor - 1)):  # -1 because Guest Bath already counted
        rooms.append(Room(f"Common Bath {bi+1}" if (bathrooms_on_floor-1) > 1 else "Common Bath", rect_to_poly(xR, yR, (bw - (left_w + corr_w - bx0)) * 0.6, bath_h), "#ffd9d9", 9))
        doors.append(Door(center=(xR - 0.1, yR + bath_h/2), width=2.6, orientation='W'))
        yR += bath_h

    rem_d = max(by0 + bh - yR, 6.0)
    if rem_d > 0.5:
        rooms.append(Room("Tea / Verandah", rect_to_poly(xR, yR, bw - (left_w + corr_w - bx0), rem_d), "#f7f1ff", 9))

    if include_stair:
        st_w = clamp(bw * 0.14, 4.0, 6.0); st_d = clamp(bh * 0.12, 7.0, 9.0)
        st_x = bx0 + left_w - st_w - 0.2
        st_y = by0 + gym_d - st_d/2
        stair_poly = rect_to_poly(st_x, st_y, st_w, st_d)
        rooms.append(Room("Stair", stair_poly, "#eee", 9))
        doors.append(Door(center=(st_x + st_w/2, st_y - 0.1), width=3.0, orientation='S'))

    buildable_poly = rect_to_poly(bx0, by0, bw, bh)
    # simple facing flip for North
    if facing == "North":
        mirrored_rooms = []
        mirrored_doors = []
        mirrored_windows = []
        for r in rooms:
            mirrored = [ (p[0], by0 + bh - (p[1]-by0)) for p in r.poly ]
            mirrored_rooms.append(Room(r.name, mirrored, r.color, r.label_size))
        for d in doors:
            cx, cy = d.center; newc = (cx, by0 + bh - (cy - by0))
            dir_map = {'S':'N','N':'S','E':'W','W':'E'}
            mirrored_doors.append(Door(newc, d.width, dir_map[d.orientation], d.color))
        for w in windows:
            p1 = (w.p1[0], by0 + bh - (w.p1[1]-by0))
            p2 = (w.p2[0], by0 + bh - (w.p2[1]-by0))
            mirrored_windows.append(LinearFeature(p1, p2, w.color, w.lw))
        buildable_poly = [ (p[0], by0 + bh - (p[1]-by0)) for p in buildable_poly ]
        return mirrored_rooms, mirrored_doors, mirrored_windows, buildable_poly

    return rooms, doors, windows, buildable_poly

# --------------------------
# Fourth floor generator (NEW) - different design (Roof Garden + Solar + Utility + Lounge)
# --------------------------
def generate_fourth_floor(
    plot_w: float, plot_h: float,
    setback_front: float, setback_rear: float, setback_left: float, setback_right: float,
    bathrooms_on_floor: int, include_stair: bool, facing: str = "South"
):
    bx0 = setback_left; by0 = setback_front
    bw = plot_w - setback_left - setback_right
    bh = plot_h - setback_front - setback_rear

    rooms: List[Room] = []; doors: List[Door] = []; windows: List[LinearFeature] = []

    # Large central terrace / garden, a small sun-room and a service/solar zone
    left_w = bw * 0.62
    garden_d = clamp(bh * 0.48, 12.0, 20.0)
    garden_poly = rect_to_poly(bx0, by0, left_w, garden_d)
    rooms.append(Room("Roof Garden", garden_poly, "#e8ffe8", 10))

    lounge_d = clamp(bh * 0.18, 7.0, 11.0)
    lounge_poly = rect_to_poly(bx0, by0 + garden_d, left_w * 0.6, lounge_d)
    rooms.append(Room("Sun Lounge", lounge_poly, "#fff7e6", 9))
    studio_poly = rect_to_poly(bx0 + left_w * 0.6, by0 + garden_d, left_w * 0.4, clamp(lounge_d * 0.8, 4.0, 6.0))
    rooms.append(Room("Greenhouse / Planting Shed", studio_poly, "#eef7ff", 9))

    corr_w = clamp(bw * 0.08, 3.0, 4.0)
    xR = bx0 + left_w + corr_w
    svc_w = bw - left_w - corr_w
    service_h = clamp(bh * 0.28, 6.0, 12.0)
    service_poly = rect_to_poly(xR, by0, svc_w, service_h)
    rooms.append(Room("Service / Solar Unit", service_poly, "#f2f2f2", 9))
    doors.append(Door(center=(xR - 0.1, by0 + service_h/2), width=2.6, orientation='W'))
    yR = by0 + service_h
    utility_h = clamp(bh * 0.12, 5.0, 9.0)
    rooms.append(Room("Laundry / Utility", rect_to_poly(xR, yR, svc_w, utility_h), "#ffd9d9", 9))
    doors.append(Door(center=(xR - 0.1, yR + utility_h/2), width=2.6, orientation='W'))
    yR += utility_h
    if by0 + bh - yR > 2.0:
        rooms.append(Room("Open Service Area", rect_to_poly(xR, yR, svc_w, by0 + bh - yR), "#f7f1ff", 9))
        # place bathrooms_on_floor in service area if requested (small items)
    # add bathrooms_on_floor as small rooms on this floor's service side if any
    bath_d = clamp(bh * 0.08, 5.0, 8.0)
    add_y = yR
    for bi in range(max(0, bathrooms_on_floor)):
        rooms.append(Room(f"Common Bath {bi+1}" if bathrooms_on_floor > 1 else "Common Bath", rect_to_poly(xR, add_y, svc_w * 0.6, bath_d), "#ffd9d9", 9))
        doors.append(Door(center=(xR - 0.1, add_y + bath_d/2), width=2.6, orientation='W'))
        add_y += bath_d

    if include_stair:
        st_w = clamp(bw * 0.14, 4.0, 6.0); st_d = clamp(bh * 0.12, 7.0, 9.0)
        st_x = bx0 + left_w - st_w - 0.2
        st_y = by0 + garden_d - st_d/2
        stair_poly = rect_to_poly(st_x, st_y, st_w, st_d)
        rooms.append(Room("Stair", stair_poly, "#eee", 9))
        doors.append(Door(center=(st_x + st_w/2, st_y - 0.1), width=3.0, orientation='S'))

    buildable_poly = rect_to_poly(bx0, by0, bw, bh)
    if facing == "North":
        mirrored_rooms = []
        mirrored_doors = []
        mirrored_windows = []
        for r in rooms:
            mirrored = [ (p[0], by0 + bh - (p[1]-by0)) for p in r.poly ]
            mirrored_rooms.append(Room(r.name, mirrored, r.color, r.label_size))
        for d in doors:
            cx, cy = d.center; newc = (cx, by0 + bh - (cy - by0))
            dir_map = {'S':'N','N':'S','E':'W','W':'E'}
            mirrored_doors.append(Door(newc, d.width, dir_map[d.orientation], d.color))
        buildable_poly = [ (p[0], by0 + bh - (p[1]-by0)) for p in buildable_poly ]
        return mirrored_rooms, mirrored_doors, mirrored_windows, buildable_poly

    return rooms, doors, windows, buildable_poly

# =======================================================
#                ROTATION HELPER (kept, unused)
# =======================================================
def rotate_everything(rooms: List[Room], doors: List[Door], windows: List[LinearFeature],
                      plot_w: float, plot_h: float, facing: str):
    angle_map = {'South': 0, 'East': 90, 'North': 180, 'West': 270}
    deg = angle_map.get(facing, 0)
    if deg == 0:
        return rooms, doors, windows
    cx, cy = plot_w/2, plot_h/2
    r2 = []
    for r in rooms:
        rp = rotate_poly(r.poly, (cx, cy), deg)
        r2.append(Room(r.name, rp, r.color, r.label_size))
    d2 = []; dirs = ['S','E','N','W']
    for d in doors:
        new_c = rotate_point(d.center, (cx, cy), deg)
        idx = dirs.index(d.orientation); new_idx = (idx + deg//90) % 4
        d2.append(Door(new_c, d.width, dirs[new_idx], d.color))
    w2 = []
    for w in windows:
        p1 = rotate_point(w.p1, (cx, cy), deg); p2 = rotate_point(w.p2, (cx, cy), deg)
        w2.append(LinearFeature(p1, p2, w.color, w.lw))
    return r2, d2, w2

# =======================================================
#              SAVE / LOAD / COST / EXPORT UTILS
# =======================================================
SAVE_DIR = "saved_plans"
os.makedirs(SAVE_DIR, exist_ok=True)

def plan_to_serializable(rooms: List[Room], doors: List[Door], windows: List[LinearFeature], buildable):
    def pts(poly):
        return [[float(p[0]), float(p[1])] for p in poly]
    return {
        "rooms": [{"name": r.name, "poly": pts(r.poly), "color": r.color} for r in rooms],
        "doors": [{"center":[float(d.center[0]), float(d.center[1])], "width": d.width, "orientation": d.orientation} for d in doors],
        "windows": [{"p1":[float(w.p1[0]), float(w.p1[1])], "p2":[float(w.p2[0]), float(w.p2[1])], "lw": w.lw} for w in windows],
        "buildable": pts(buildable)
    }

def save_plan_files(plan_meta: dict, fig, name: str):
    json_path = os.path.join(SAVE_DIR, f"{name}.json")
    with open(json_path, "w") as f:
        json.dump(plan_meta, f, indent=2)
    png_path = os.path.join(SAVE_DIR, f"{name}.png")
    buf = io.BytesIO()
    fig.savefig(buf, bbox_inches="tight", dpi=150)
    buf.seek(0)
    with open(png_path, "wb") as f:
        f.write(buf.getbuffer())
    return json_path, png_path

def list_saved_plans():
    files = os.listdir(SAVE_DIR)
    plans = {}
    for fn in files:
        if fn.endswith(".json"):
            key = fn[:-5]
            plans[key] = {"json": os.path.join(SAVE_DIR, fn),
                          "png": os.path.join(SAVE_DIR, f"{key}.png") if os.path.exists(os.path.join(SAVE_DIR, f"{key}.png")) else None}
    return plans

def load_saved_plan(name: str):
    json_path = os.path.join(SAVE_DIR, f"{name}.json")
    if not os.path.exists(json_path): return None
    with open(json_path, "r") as f: return json.load(f)

def fig_to_png_bytes(fig):
    buf = io.BytesIO(); fig.savefig(buf, bbox_inches="tight", dpi=150); buf.seek(0); return buf.getvalue()

MATERIAL_COST_PER_SQFT = {"Standard (Brick/Concrete)":2000,"Premium (AAC/High finish)":3000,"Budget (Basic finish)":1500}
COST_BREAKDOWN = {"Foundation":0.12,"Walls":0.30,"Roofing":0.20,"Finishing":0.38}
def estimate_cost(total_build_area_sqft: float, material_key: str):
    cpsf = MATERIAL_COST_PER_SQFT.get(material_key, MATERIAL_COST_PER_SQFT["Standard (Brick/Concrete)"])
    total_cost = total_build_area_sqft * cpsf
    breakdown = {k: round(v * total_cost) for k, v in COST_BREAKDOWN.items()}
    breakdown["Total"] = round(total_cost)
    return breakdown

# =======================================================
#                       STREAMLIT UI
# =======================================================
st.set_page_config(page_title="Construction-ready Floor Plan (Project)", layout="wide")
st.title("🏗 Construction-Style Floor Plan — Project Edition (Facing-aware)")

with st.form("plan_form"):
    colA, colB, colC, colD = st.columns(4)
    with colA:
        plot_w = st.number_input("Plot Width (ft)", 24, 200, 40)
        bedrooms = st.selectbox("Bedrooms (BHK)", [2, 3], index=0)
    with colB:
        plot_h = st.number_input("Plot Depth (ft)", 30, 240, 60)
        bathrooms = st.selectbox("Bathrooms (total)", [1, 2, 3, 4, 5], index=1)
    with colC:
        facing = st.selectbox("Facing", ["South", "East", "North", "West"], index=0)
        attach_master = st.checkbox("Attached Bath for Master", True)
    with colD:
        include_stair = st.checkbox("Include Staircase (inside)", True)
        include_utility = st.checkbox("Include Utility (Ground)", True)
    col1, col2, col3 = st.columns([2,2,3])
    with col1:
        floors = st.number_input("Number of Floors", 1, 5, 1)  # changed max to 5
    with col2:
        material = st.selectbox("Material Standard", list(MATERIAL_COST_PER_SQFT.keys()), index=0)
    with col3:
        project_name = st.text_input("Project Name (for saving)", value=f"plan_{plot_w}x{plot_h}_{bedrooms}bhk")
    st.markdown("*Setbacks (inside compound wall):*")
    c1, c2, c3, c4 = st.columns(4)
    with c1: sb_front = st.number_input("Front setback (ft)", 0.0, 40.0, 10.0, 0.5)
    with c2: sb_rear  = st.number_input("Rear setback (ft)", 0.0, 40.0, 5.0, 0.5)
    with c3: sb_left  = st.number_input("Left setback (ft)", 0.0, 40.0, 3.0, 0.5)
    with c4: sb_right = st.number_input("Right setback (ft)", 0.0, 40.0, 3.0, 0.5)
    gate_w = st.slider("Main Gate Width (ft)", 6, 18, 10)
    show_dims = st.checkbox("Show guide dimensions", False)
    show_furniture = st.checkbox("Show simple furniture overlay (optional)", False)
    submit = st.form_submit_button("Generate Plan")

if submit:
    bw = plot_w - sb_left - sb_right; bh = plot_h - sb_front - sb_rear
    if bw <= 14 or bh <= 20:
        st.error("Buildable area too small after setbacks. Increase plot size or reduce setbacks.")
    else:
        # Distribute bathrooms across floors fairly
        baths_each = bathrooms // floors
        extra = bathrooms % floors
        floors_plans = []; total_buildable_area = 0.0
        for fl in range(1, floors+1):
            # decide how many bathrooms on this floor
            idx = fl - 1
            baths_for_floor = baths_each + (1 if idx < extra else 0)
            if fl == 1:
                rooms, doors, windows, buildable = generate_ground_floor(
                    plot_w, plot_h, sb_front, sb_rear, sb_left, sb_right,
                    bedrooms, baths_for_floor, attach_master, include_stair, include_utility, facing=facing
                )
            elif fl == 2:
                rooms, doors, windows, buildable = generate_first_floor(
                    plot_w, plot_h, sb_front, sb_rear, sb_left, sb_right,
                    bedrooms, baths_for_floor, include_stair, attach_master, facing=facing
                )
            elif fl == 3:
                # second-floor style (3rd physical floor)
                rooms, doors, windows, buildable = generate_second_floor(
                    plot_w, plot_h, sb_front, sb_rear, sb_left, sb_right,
                    baths_for_floor, include_stair, facing=facing
                )
            elif fl == 4:
                # third-floor style (unique)
                rooms, doors, windows, buildable = generate_third_floor(
                    plot_w, plot_h, sb_front, sb_rear, sb_left, sb_right,
                    baths_for_floor, include_stair, facing=facing
                )
            else:  # fl == 5
                # fourth-floor style (unique rooftop/garden)
                rooms, doors, windows, buildable = generate_fourth_floor(
                    plot_w, plot_h, sb_front, sb_rear, sb_left, sb_right,
                    baths_for_floor, include_stair, facing=facing
                )
            # No rotation step needed — generators produce facing-aware plans
            floors_plans.append((rooms, doors, windows, buildable))
            bx0, by0 = buildable[0]; bw_ = buildable[1][0] - bx0; bh_ = buildable[2][1] - by0
            total_buildable_area += bw_ * bh_
        cost_breakdown = estimate_cost(total_buildable_area, material)
        st.sidebar.header("Plan Summary")
        st.sidebar.write(f"Project: *{project_name}*")
        st.sidebar.write(f"Plot: *{plot_w} x {plot_h} ft*")
        st.sidebar.write(f"Buildable area (per floor): *{round(total_buildable_area / floors,1)} sqft*")
        st.sidebar.write(f"Floors: *{floors}*")
        st.sidebar.write(f"Facing: *{facing}*")
        st.sidebar.write("*Cost estimate*")
        st.sidebar.write(f"Material: *{material}*")
        st.sidebar.write(f"Total (approx): ₹ {cost_breakdown['Total']:,}")
        for k,v in cost_breakdown.items():
            if k != "Total":
                st.sidebar.write(f"{k}: ₹ {v:,}")

        tabs = st.tabs([f"Floor {i}" for i in range(1, floors+1)] + ["Downloads", "Saved Plans"])
        gate_edge = {'South':'S','East':'E','North':'N','West':'W'}[facing]
        figs_per_floor = []

        for idx in range(floors):
            with tabs[idx]:
                rooms, doors, windows, buildable = floors_plans[idx]
                fig, ax = plt.subplots(figsize=(9,7)); ax.set_aspect('equal')
                draw_gate_gap(ax, gate_edge, plot_w, plot_h, gap_w=gate_w, wall_lw=3.0, color="#000")
                if show_dims:
                    ax.add_patch(Polygon(buildable, closed=True, fill=False, edgecolor="#888", linestyle="--", linewidth=1.2))
                for r in rooms: draw_room(ax, r)
                for d in doors: draw_door(ax, d)
                for w in windows: draw_linear(ax, w)
                if show_furniture:
                    for r in rooms:
                        rx = (r.poly[1][0] - r.poly[0][0]); ry = (r.poly[2][1] - r.poly[0][1])
                        cx, cy = poly_center(r.poly)
                        if r.name in ["Living", "Family Lounge"]:
                            sx, sy = rx * 0.4, ry * 0.18
                            ax.add_patch(Rectangle((cx - sx/2, cy - sy/2), sx, sy, facecolor="#cfa", edgecolor="#6a4"))
                            ax.text(cx, cy - sy/2 - 0.3, "Sofa", ha="center", va="top", fontsize=8)
                        if "Bedroom" in r.name:
                            bx, by = rx * 0.5, ry * 0.25
                            ax.add_patch(Rectangle((cx - bx/2, cy - by/2), bx, by, facecolor="#ffe0e0", edgecolor="#d22"))
                            ax.text(cx, cy - by/2 - 0.2, "Bed", ha="center", va="top", fontsize=7)
                        if "Study" in r.name or "Studio" in r.name:
                            dx, dy = rx * 0.35, ry * 0.18
                            ax.add_patch(Rectangle((cx - dx/2, cy - dy/2), dx, dy, facecolor="#e0f0ff", edgecolor="#227"))
                            ax.text(cx, cy - dy/2 - 0.2, "Desk", ha="center", va="top", fontsize=7)
                ax.add_patch(FancyArrow(plot_w - 6, plot_h - 10, 0, 6, width=0.6, head_width=2, head_length=2, color="#444"))
                ax.text(plot_w - 6, plot_h - 2.5, "N", ha="center", va="center", fontsize=10, weight="bold")
                ax.set_xlim(-1, plot_w + 1); ax.set_ylim(-1, plot_h + 1); ax.axis('off')
                st.pyplot(fig)
                figs_per_floor.append(fig)
                png_bytes = fig_to_png_bytes(fig)
                st.download_button(label=f"Download Floor {idx+1} PNG", data=png_bytes, file_name=f"{project_name}_floor{idx+1}.png", mime="image/png")
                st.markdown("*Rooms on this floor:*")
                for r in rooms:
                    minx = min(p[0] for p in r.poly); maxx = max(p[0] for p in r.poly)
                    miny = min(p[1] for p in r.poly); maxy = max(p[1] for p in r.poly)
                    area = round((maxx-minx)*(maxy-miny),1)
                    st.write(f"- {r.name} — approx {area} sq.ft")
                if st.button(f"Save Floor {idx+1} Plan as '{project_name}_floor{idx+1}'"):
                    serial = plan_to_serializable(rooms, doors, windows, buildable)
                    meta = {"project_name": project_name, "plot_w": plot_w, "plot_h": plot_h,
                            "bedrooms": bedrooms, "bathrooms": bathrooms, "facing": facing, "floor": idx+1,
                            "buildable_area": round((buildable[1][0]-buildable[0][0])*(buildable[2][1]-buildable[0][1]),1),
                            "material": material}
                    plan_meta = {"meta": meta, "plan": serial}
                    json_path, png_path = save_plan_files(plan_meta, fig, f"{project_name}_floor{idx+1}")
                    st.success(f"Saved: {json_path} and {png_path}")

        with tabs[-2]:
            st.header("Downloads")
            if figs_per_floor:
                st.download_button("Download First Floor PNG", data=fig_to_png_bytes(figs_per_floor[0]), file_name=f"{project_name}_floor1.png", mime="image/png")
            combined = {"project":{"name":project_name,"plot":{"w":plot_w,"h":plot_h},"floors":floors,"bedrooms":bedrooms,"bathrooms":bathrooms,"facing":facing,"setbacks":{"front":sb_front,"rear":sb_rear,"left":sb_left,"right":sb_right},"material":material},"plans":[]}
            for (rooms,doors,windows,buildable) in floors_plans:
                combined["plans"].append(plan_to_serializable(rooms, doors, windows, buildable))
            json_bytes = json.dumps(combined, indent=2).encode("utf-8")
            st.download_button("Download Project JSON", data=json_bytes, file_name=f"{project_name}_project.json", mime="application/json")
            st.subheader("Cost Summary")
            st.write(f"Estimated Total Cost (all floors combined): ₹ {cost_breakdown['Total']:,}")
            for k,v in cost_breakdown.items():
                if k != "Total":
                    st.write(f"{k}: ₹ {v:,}")

        with tabs[-1]:
            st.header("Saved Plans (local)")
            plans = list_saved_plans()
            if not plans:
                st.info("No saved plans yet. Use 'Save' on a floor to store it locally.")
            else:
                for name, paths in plans.items():
                    col1, col2, col3 = st.columns([1,3,1])
                    with col1:
                        st.write(f"{name}")
                    with col2:
                        if paths["png"]:
                            st.image(paths["png"], width=220)
                        else:
                            st.write("No preview")
                    with col3:
                        if st.button(f"Load {name}"):
                            loaded = load_saved_plan(name)
                            if loaded:
                                st.json(loaded.get("meta", {}))
                                st.download_button("Download JSON", data=json.dumps(loaded, indent=2).encode("utf-8"), file_name=f"{name}.json", mime="application/json")
                                if os.path.exists(os.path.join(SAVE_DIR, f"{name}.png")):
                                    with open(os.path.join(SAVE_DIR, f"{name}.png"), "rb") as f:
                                        st.download_button("Download PNG", data=f.read(), file_name=f"{name}.png", mime="image/png")
                            else:
                                st.error("Failed to load saved plan.")