#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
 FreeCellarHVAC.py  --  Geothermal Earth-Tube Cellar + House Ventilation System
================================================================================

A 100% standalone monolith that builds, animates and simulates a complete
geothermal earth-tube HVAC system for a house with two distinct zones:

  1. FREE CELLAR  -- A root cellar / cold storage room buried underground,
     cooled passively by earth-tube heat exchangers (air drawn through buried
     pipes in dirt). A vacuum pump replaces the cellar air every 4 days using
     ONLY earth-cooled air from the tubes. No compressor needed in cellar mode.

  2. HOUSE VENTILATION  -- A whole-house fresh-air ventilation system that
     draws tempered air through the same earth-tube network, providing
     natural cooling in summer and pre-warmed air in winter. Health benefits
     from continuous fresh-air exchange in the enclosed house space.

  3. AC MODE (summer only)  -- A small internal refrigerant loop activates
     ONLY when used as an AC unit in summer. This is NOT the regular cellar
     fridge mode -- it's a supplementary cooling boost for the house living
     space when earth-tube cooling alone can't keep up.

Built on the same proven architecture as SE.py (HOHEV-H2 Marine Rotary Digital
Twin): every dimension is real (metres / SI), every subsystem is physically
modeled, and the entire system is rendered to scale in 3D.

Four modes (cycle with TAB): SYSTEM, CELLAR, TUBES, SAVINGS

Dependencies:  numpy, pygame   Run:  python FreeCellarHVAC.py
Press  H  for controls,  I  for the full informational specification panel.
================================================================================
"""

import math
import os
import warnings

warnings.filterwarnings("ignore")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import numpy as np
import pygame
import pygame.gfxdraw
import math


# =============================================================================
# SECTION 1 -- ENGINEERING SPECIFICATION (to scale, metres / SI)
# =============================================================================

HOUSE = {
    "length_m":         15.0, "width_m":          13.0, "wall_height_m":     3.0,
    "roof_pitch_deg":   25.0, "foundation_depth_m": 2.5, "floor_area_m2":   195.0,
    "ceiling_height_m":  2.7, "occupants":          4,   "air_changes_hr":     0.5,
}

DIMS = {
    "tube_count": 6, "tube_d_m": 0.20, "tube_wall_mm": 5.0, "tube_length_m": 30.0,
    "tube_depth_m": 2.0, "tube_spacing_m": 1.5, "tube_inlet_height_m": 0.8,
    "tube_outlet_height_m": 0.5, "tube_material": "HDPE corrugated dual-wall",
    "tube_slope_pct": 0.5,
    "cellar_length_m": 4.0, "cellar_width_m": 3.0, "cellar_height_m": 2.4,
    "cellar_depth_m": 2.0, "cellar_wall_mm": 200.0, "cellar_insulation_mm": 100.0,
    "cellar_door_w_m": 0.9, "cellar_door_h_m": 2.0, "cellar_volume_m3": 28.8,
    "vacuum_pump_flow_cfm": 45.0, "vacuum_pump_watts": 120.0,
    "vacuum_cycle_days": 4.0, "vacuum_cycle_hours": 2.0,
    "vacuum_pump_d_m": 0.15, "vacuum_pump_l_m": 0.35, "vacuum_pipe_d_m": 0.10,
    "plenum_length_m": 8.0, "plenum_width_m": 0.6, "plenum_height_m": 0.4,
    "supply_ducts": 4, "supply_duct_d_m": 0.15, "return_ducts": 2, "return_duct_d_m": 0.20,
    "vent_fan_watts": 80.0, "vent_fan_flow_cfm": 150.0,
    "ac_compressor_watts": 800.0, "ac_refrigerant": "R-410A",
    "ac_condenser_d_m": 0.40, "ac_condenser_h_m": 0.60,
    "ac_evaporator_d_m": 0.35, "ac_evaporator_h_m": 0.50,
    "ac_cooling_capacity_w": 3500.0, "ac_seer": 16.0,
    "ac_refrigerant_lines_d_m": 0.012, "ac_mode_threshold_c": 27.0,
    "condensate_drains": 6, "condensate_pipe_d_m": 0.025,
    "condensate_tank_l": 50.0, "condensate_tank_d_m": 0.35, "condensate_tank_h_m": 0.52,
    "filter_count": 2, "filter_w_m": 0.50, "filter_h_m": 0.30, "filter_d_m": 0.10,
    "filter_merv": 13,
    "soil_type": "Loam (typical)", "soil_density_kg_m3": 1500.0,
    "soil_specific_heat_j_kgk": 800.0, "soil_thermal_cond_w_mk": 0.8,
    "frost_line_m": 0.9, "water_table_m": 5.0,
    "chimney_height_m": 4.0, "chimney_d_m": 0.30, "chimney_collector_m2": 2.0,
}

SYS_DISP = 1.0 / 20.0
CELLAR_DISP = 1.0 / 6.0
TUBE_DISP = 1.0 / 35.0

def scs(m):
    return m * SYS_DISP

SOIL_TEMP_SUMMER_C = 14.0
SOIL_TEMP_WINTER_C = 8.0
SOIL_TEMP_ANNUAL_C = 11.0
AMBIENT_SUMMER_C = 30.0
AMBIENT_WINTER_C = -5.0
AMBIENT_SPRING_C = 18.0
AIR_DENSITY = 1.225
AIR_SPECIFIC_HEAT = 1005.0
WATER_VAPOR_HEAT = 2260.0
CFM_TO_M3S = 0.000472

EARTH_TUBE = {
    "effectiveness_summer": 0.85, "effectiveness_winter": 0.80,
    "pressure_drop_pa": 45.0, "condensate_summer_l_day": 2.5,
    "condensate_winter_l_day": 0.0,
}
CELLAR = {
    "target_temp_c": 6.0, "target_humidity_pct": 92.0,
    "thermal_mass_kj_k": 500.0, "infiltration_ach": 0.05,
    "vacuum_replacement_frac": 0.95,
}
VENT = {
    "target_temp_summer_c": 24.0, "target_temp_winter_c": 21.0,
    "target_humidity_pct": 50.0, "heat_recovery_eff": 0.00,
    "fresh_air_cfm": 150.0, "filter_efficiency": 0.85,
}
AC_MODE = {
    "activation_temp_c": 27.0, "cooling_capacity_w": 3500.0,
    "power_consumption_w": 800.0, "seer": 16.0, "cop": 4.0,
    "dehumidification_l_hr": 1.5,
}
FINANCE = {
    "electricity_price_kwh": 0.16, "traditional_ac_kwh_year": 3600.0,
    "traditional_fridge_kwh_year": 400.0, "earth_tube_system_cost": 8000.0,
    "traditional_ac_cost": 5000.0, "traditional_fridge_cost": 1200.0,
    "system_lifespan_years": 30.0, "ac_lifespan_years": 15.0,
    "fridge_lifespan_years": 12.0, "maintenance_per_year": 100.0,
    "traditional_maintenance_year": 250.0,
    "food_waste_pct_fridge": 30.0, "food_waste_pct_cellar": 8.0,
    "avg_household_food_spent_year": 4800.0,
    "health_cost_reduction_year": 420.0,
    "water_recovery_value_year": 36.0,
    "solar_chimney_savings_year": 45.0,
}
HEALTH = {
    "fresh_air_ach": 0.5, "co2_reduction_ppm": 350.0,
    "particulate_reduction_pct": 85.0, "volatile_organic_reduction_pct": 40.0,
    "pathogen_reduction_pct": 60.0, "humidity_stability_pct": 30.0,
    "health_cost_savings_year": 420.0,
    "sick_days_reduced_year": 4.0,
    "sleep_quality_improvement_pct": 15.0,
}

# =============================================================================
# SECTION 2 -- COLORS & THEME
# =============================================================================

BG_TOP=(10,16,26); BG_BOT=(3,5,9)
C_HOUSE=(140,120,95); C_HOUSE_DK=(90,75,55); C_ROOF=(70,50,40)
C_FOUNDATION=(100,100,110); C_CELLAR=(80,80,90); C_CELLAR_INT=(110,105,95)
C_DIRT=(90,65,40); C_DIRT_DK=(60,42,25); C_GRASS=(50,90,45); C_GRASS_DK=(35,65,30)
C_TUBE=(60,80,70); C_TUBE_INT=(40,55,48); C_PIPE=(160,165,170); C_PIPE_VAC=(120,100,80)
C_PUMP=(180,90,70); C_PUMP_DK=(130,60,45); C_PLENUM=(120,125,130); C_DUCT=(140,145,150)
C_DUCT_RET=(160,130,100); C_AC_COND=(80,80,85); C_AC_EVAP=(70,90,110); C_AC_LINE=(180,200,220)
C_FILTER=(200,190,100); C_COND_TANK=(90,130,160); C_CHIMNEY=(120,100,80); C_CHIMNEY_TOP=(200,100,50)
C_AIR_COOL=(90,180,255); C_AIR_WARM=(255,140,60); C_AIR_FRESH=(90,220,130); C_VACUUM=(180,100,200)
C_TEXT=(224,230,238); C_TEXT_DIM=(150,160,175); C_ACCENT=(90,200,255)
C_GOOD=(90,220,130); C_WARN=(255,200,60); C_BAD=(255,90,90); C_H2=(120,230,170)
C_SUN=(255,210,90); C_PANEL=(16,22,32); C_PANEL_HI=(28,38,54)
C_SKY1=(58,104,158); C_SKY2=(150,190,224); C_HEALTH=(100,255,150); C_SAVINGS=(100,220,130)
C_FOOD_CARROT=(230,140,40); C_FOOD_POTATO=(180,150,100); C_FOOD_APPLE=(200,50,50)
C_FOOD_CABBAGE=(100,180,80); C_FOOD_GARLIC=(220,220,200); C_FOOD_CHEESE=(240,220,100)
C_SENSOR=(60,200,220); C_DRAIN=(70,90,110); C_LED=(255,240,180); C_INSUL=(220,200,160)
C_INTERIOR=(160,150,130); C_STAIR=(130,120,100); C_FROST_LINE=(120,180,255); C_WATER_TABLE=(60,100,160)
C_AIRFLOW=(100,200,255); C_INLET_SCREEN=(170,170,160); C_TUBE_GRAD_COOL=(60,120,200)
C_TUBE_GRAD_WARM=(200,100,60); C_LANDSCAPE=(40,80,35); C_PATH=(170,160,140)
C_MOSS=(50,75,35); C_MOSS_DK=(35,55,25); C_LICHEN=(130,140,90); C_PEBBLE=(120,115,110)
C_METAL=(160,165,170); C_METAL_DK=(110,115,120); C_COPPER=(180,120,60); C_COPPER_PATINA=(100,160,150)
C_STONE=(105,100,95); C_STONE_DK=(75,72,68); C_RUST=(140,75,40); C_SHUTTER=(60,50,40)
C_HERB=(80,120,60); C_HERB_DK=(55,90,45); C_GALV=(130,135,140); C_WEATHER_VANE=(80,80,85)

# =============================================================================
# SECTION 3 -- MINI 3D ENGINE (software renderer, painter's algorithm)
# =============================================================================

VISUAL_DETAIL = 1.6

def rot_x(a):
    c,s=math.cos(a),math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]],dtype=float)
def rot_y(a):
    c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]],dtype=float)
def rot_z(a):
    c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]],dtype=float)

class Mesh:
    def __init__(self,verts,faces,color,name="",spin=1.0,group="default",
                 pivot=(0.,0.,0.),tilt=(0.,0.),hot=False,selectable=False):
        self.verts=np.asarray(verts,dtype=float); self.faces=faces; self.color=color
        self.name=name; self.spin=spin; self.group=group
        self.pivot=np.asarray(pivot,dtype=float); self.tilt=tilt; self.hot=hot
        self.chamber_index=None; self.selectable=selectable
    def world_verts(self,angle,selector_radius=None):
        v=self.verts
        if self.spin: v=v@rot_z(angle*self.spin).T
        rx,ry=self.tilt
        if rx or ry: v=v@(rot_x(rx)@rot_y(ry)).T
        pivot=self.pivot.copy()
        if self.selectable and selector_radius is not None: pivot[0]=selector_radius
        return v+pivot

def _detail_seg(seg): return max(8,int(round(seg*VISUAL_DETAIL)))

def _annulus_cylinder(r_out,r_in,z0,z1,seg=44):
    seg=_detail_seg(seg); verts,faces=[],[]
    ang=np.linspace(0,2*np.pi,seg,endpoint=False)
    for z in (z0,z1):
        for a in ang: verts.append((r_out*math.cos(a),r_out*math.sin(a),z))
        for a in ang: verts.append((r_in*math.cos(a),r_in*math.sin(a),z))
    def oo(layer,i): return layer*(2*seg)+(i%seg)
    def ii(layer,i): return layer*(2*seg)+seg+(i%seg)
    for i in range(seg):
        faces.append((oo(0,i),oo(0,i+1),oo(1,i+1),oo(1,i)))
        faces.append((ii(0,i),ii(1,i),ii(1,i+1),ii(0,i+1)))
        faces.append((oo(0,i),ii(0,i),ii(0,i+1),oo(0,i+1)))
        faces.append((oo(1,i),oo(1,i+1),ii(1,i+1),ii(1,i)))
    return verts,faces

def _solid_cylinder(r,z0,z1,seg=40):
    seg=_detail_seg(seg); verts,faces=[],[]
    ang=np.linspace(0,2*np.pi,seg,endpoint=False)
    for z in (z0,z1):
        for a in ang: verts.append((r*math.cos(a),r*math.sin(a),z))
    c0=len(verts); verts.append((0,0,z0)); c1=len(verts); verts.append((0,0,z1))
    for i in range(seg):
        a,b=i,(i+1)%seg; faces.append((a,b,seg+b,seg+a)); faces.append((c0,b,a)); faces.append((c1,seg+a,seg+b))
    return verts,faces

def _box(cx,cy,cz,sx,sy,sz):
    hx,hy,hz=sx/2,sy/2,sz/2
    v=[(cx-hx,cy-hy,cz-hz),(cx+hx,cy-hy,cz-hz),(cx+hx,cy+hy,cz-hz),(cx-hx,cy+hy,cz-hz),
       (cx-hx,cy-hy,cz+hz),(cx+hx,cy-hy,cz+hz),(cx+hx,cy+hy,cz+hz),(cx-hx,cy+hy,cz+hz)]
    f=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
    return v,f

def _pipe(p0,p1,r,col,seg=8):
    p0=np.asarray(p0,float); p1=np.asarray(p1,float)
    axis=p1-p0; L=np.linalg.norm(axis)
    if L<1e-9: return Mesh(*_solid_cylinder(r,0,0.001,seg=seg),col)
    axis=axis/L
    tmp=np.array([0,0,1.0]) if abs(axis[2])<0.9 else np.array([1.0,0,0])
    u=np.cross(axis,tmp); u=u/(np.linalg.norm(u) or 1); w=np.cross(axis,u)
    verts,faces=[],[]; ring=np.linspace(0,2*np.pi,seg,endpoint=False)
    for end in (p0,p1):
        for a in ring: verts.append(tuple(end+r*math.cos(a)*u+r*math.sin(a)*w))
    for i in range(seg):
        a,b=i,(i+1)%seg; faces.append((a,b,seg+b,seg+a))
    return Mesh(verts,faces,col,spin=0.0)

class Part:
    def __init__(self,key,name,meshes,specs,order,explode,color):
        self.key=key; self.name=name; self.meshes=meshes; self.specs=specs
        self.order=order; self.explode=np.asarray(explode,dtype=float); self.color=color
        n=np.linalg.norm(self.explode)
        self.popdir=self.explode/n if n>1e-6 else np.array([0.,0.,1.]); self.fire_anchor=None

def _static(v,f,col,name="",group="static"): return Mesh(v,f,col,name=name,spin=0.0,group=group)
def remap_yz(v): return [(p[0],p[2],p[1]) for p in v]
def _mix(c1,c2,t): return (int(c1[0]+(c2[0]-c1[0])*t),int(c1[1]+(c2[1]-c1[1])*t),int(c1[2]+(c2[2]-c1[2])*t))
def clamp(x,lo=0.0,hi=1.0): return max(lo,min(hi,x))

# =============================================================================
# SECTION 4 -- GEOMETRY BUILDERS (house, cellar, earth-tubes, AC, to scale)
# Coord frame: +X = east (right), +Y = up, +Z = north (toward viewer)
# Ground level at Y = 0.
# =============================================================================

def build_system_parts():
    parts = []
    hw = scs(HOUSE["width_m"] / 2)
    hl = scs(HOUSE["length_m"] / 2)
    wh = scs(HOUSE["wall_height_m"])
    fd = scs(HOUSE["foundation_depth_m"])
    pitch = math.radians(HOUSE["roof_pitch_deg"])
    roof_rise = hw * math.tan(pitch)

    # --- GROUND ---
    ground = []
    gv, gf = _box(0.0, scs(-0.05), 0.0, scs(40.0), scs(0.1), scs(40.0))
    ground.append(_static(gv, gf, C_GRASS, "ground surface"))
    # Landscaping: trees around the property with multi-layer canopy
    for tx, tz, ts in [(-15, -12, 1.2), (15, -10, 1.0), (-14, 12, 1.1), (16, 11, 0.9), (-18, 0, 1.3)]:
        # Trunk
        tv, tf = _solid_cylinder(scs(0.15 * ts), 0, scs(1.5 * ts), seg=10)
        tv = remap_yz(tv)
        trunk = _static(tv, tf, C_HOUSE_DK, "tree trunk")
        trunk.pivot = np.array([scs(tx), 0.0, scs(tz)])
        ground.append(trunk)
        # Lichen patches on trunk (2-3 small greenish-gray spots)
        for li2 in range(3):
            la = li2 * 2 * math.pi / 3 + tx * 0.3
            lpx = math.cos(la) * scs(0.16 * ts)
            lpz = math.sin(la) * scs(0.16 * ts)
            lpy = scs(0.3 + li2 * 0.4) * ts
            lv2, lf2 = _box(scs(tx) + lpx, lpy, scs(tz) + lpz, scs(0.04), scs(0.06), scs(0.02))
            ground.append(_static(lv2, lf2, C_LICHEN, "tree lichen %d" % (li2 + 1)))
        # Moss ring at tree base
        mv2, mf2 = _box(scs(tx), scs(0.03), scs(tz), scs(0.35 * ts), scs(0.04), scs(0.35 * ts))
        ground.append(_static(mv2, mf2, C_MOSS, "tree base moss"))
        # Multi-layer canopy (3 stacked cylinders)
        for li, (cy_off, cy_r, cy_h) in enumerate([(1.2, 0.6, 1.0), (1.7, 0.5, 0.8), (2.1, 0.35, 0.6)]):
            lv, lf = _solid_cylinder(scs(cy_r * ts), scs(cy_off * ts), scs((cy_off + cy_h) * ts), seg=12)
            lv = remap_yz(lv)
            # Vary green slightly per layer
            layer_col = (C_LANDSCAPE[0] + li * 5, C_LANDSCAPE[1] + li * 8, C_LANDSCAPE[2] + li * 3)
            leaves = _static(lv, lf, layer_col, "tree canopy layer %d" % (li + 1))
            leaves.pivot = np.array([scs(tx), 0.0, scs(tz)])
            ground.append(leaves)
    # Path from house to tube inlets
    pv, pf = _box(scs(-5.0), scs(0.01), scs(-8.0), scs(10.0), scs(0.02), scs(1.5))
    ground.append(_static(pv, pf, C_PATH, "garden path"))
    # Bushes around the house
    bush_col = (35, 70, 30)
    for bx, bz, bs in [(-12, -8, 0.6), (12, -7, 0.5), (-11, 8, 0.7), (13, 8, 0.5), (-16, -5, 0.4), (16, 5, 0.4)]:
        bv, bf = _solid_cylinder(scs(0.3 * bs), 0, scs(0.5 * bs), seg=10)
        bv = remap_yz(bv)
        bush = _static(bv, bf, bush_col, "bush")
        bush.pivot = np.array([scs(bx), 0.0, scs(bz)])
        ground.append(bush)
    # Decorative rocks with moss patches
    for rx, rz, rs in [(-8, -10, 0.3), (10, -9, 0.25), (-9, 10, 0.35), (11, 10, 0.2)]:
        rv, rf = _box(scs(rx), scs(0.05), scs(rz), scs(0.3 * rs), scs(0.15 * rs), scs(0.25 * rs))
        ground.append(_static(rv, rf, C_STONE, "landscape rock"))
        # Moss patch on top of rock
        mv, mf = _box(scs(rx), scs(0.05 + 0.075 * rs), scs(rz), scs(0.2 * rs), scs(0.03), scs(0.18 * rs))
        ground.append(_static(mv, mf, C_MOSS, "rock moss"))
    # Scattered pebbles around rocks and path
    rng = __import__('random').Random(1337)
    for _ in range(8):
        px = scs(rng.uniform(-18, 18))
        pz = scs(rng.uniform(-12, 12))
        ps = scs(rng.uniform(0.02, 0.06))
        pv2, pf2 = _box(px, scs(0.02), pz, ps, scs(0.03), ps)
        pcol = (C_PEBBLE[0] + rng.randint(-15, 15), C_PEBBLE[1] + rng.randint(-15, 15), C_PEBBLE[2] + rng.randint(-15, 15))
        ground.append(_static(pv2, pf2, pcol, "pebble"))
    # Garden flowers along path with stems
    flower_colors = [(220, 60, 60), (220, 180, 50), (180, 80, 200), (240, 240, 100), (255, 130, 60)]
    for fi in range(10):
        fx = scs(-5.0 + fi * 1.0)
        fz = scs(-7.0 + rng.uniform(-0.3, 0.3))
        # Stem
        stv, stf = _box(fx, scs(0.06), fz, scs(0.015), scs(0.12), scs(0.015))
        ground.append(_static(stv, stf, C_HERB_DK, "flower stem %d" % (fi + 1)))
        # Bloom
        fc = flower_colors[fi % len(flower_colors)]
        fv2, ff2 = _box(fx, scs(0.14), fz, scs(0.07), scs(0.06), scs(0.07))
        ground.append(_static(fv2, ff2, fc, "garden flower %d" % (fi + 1)))
    # Wildflower clusters (3 flowers per cluster in random spots)
    for wc_x, wc_z in [(-13, -3), (14, 3)]:
        wc_cols = [(255, 180, 50), (200, 100, 200), (255, 240, 100)]
        for wi in range(3):
            wox = wc_x + rng.uniform(-0.4, 0.4)
            woz = wc_z + rng.uniform(-0.4, 0.4)
            wsv, wsf = _box(scs(wox), scs(0.04), scs(woz), scs(0.01), scs(0.08), scs(0.01))
            ground.append(_static(wsv, wsf, C_HERB_DK, "wildflower stem"))
            wbv, wbf = _box(scs(wox), scs(0.10), scs(woz), scs(0.05), scs(0.04), scs(0.05))
            ground.append(_static(wbv, wbf, wc_cols[wi], "wildflower bloom"))
    # Ground color variation patches (darker grass spots)
    for gp_x, gp_z, gp_s in [(-10, -5, 2.0), (6, 8, 1.5), (-3, -10, 1.8), (12, -3, 1.3)]:
        gpv, gpf = _box(scs(gp_x), scs(-0.03), scs(gp_z), scs(gp_s), scs(0.01), scs(gp_s))
        ground.append(_static(gpv, gpf, C_GRASS_DK, "grass variation"))
    # Small stone path edging
    for ei in range(4):
        ex = scs(-5.0 + ei * 2.4)
        ez = scs(-7.8)
        esv, esf = _box(ex, scs(0.03), ez, scs(0.08), scs(0.06), scs(0.08))
        ground.append(_static(esv, esf, C_STONE_DK, "path edging stone %d" % (ei + 1)))
    # Fence posts along front edge
    fence_col = (130, 110, 85)
    for fx in range(-18, 19, 6):
        fpv, fpf = _box(scs(fx), scs(0.6), scs(-14), scs(0.06), scs(1.2), scs(0.06))
        ground.append(_static(fpv, fpf, fence_col, "fence post"))
    # Fence rails along front
    rv2, rf2 = _box(0.0, scs(0.4), scs(-14), scs(37.0), scs(0.04), scs(0.04))
    ground.append(_static(rv2, rf2, fence_col, "fence rail"))
    rv3, rf3 = _box(0.0, scs(0.9), scs(-14), scs(37.0), scs(0.04), scs(0.04))
    ground.append(_static(rv3, rf3, fence_col, "fence rail"))
    parts.append(Part("ground", "GROUND SURFACE + LANDSCAPING", ground,
                      ["grass surface at grade (Y=0)",
                       "soil: %s, density %.0f kg/m3" % (DIMS["soil_type"], DIMS["soil_density_kg_m3"]),
                       "frost line: %.1f m, water table: %.1f m" % (DIMS["frost_line_m"], DIMS["water_table_m"]),
                       "5 trees (with lichen + moss), 6 bushes, 4 mossy rocks, pebbles",
                       "wildflower clusters, garden flowers with stems, stone path edging"],
                      0, (0, -0.5, 0), C_GRASS))

    # --- HOUSE ---
    house = []
    for sz in (-1, 1):
        v, f = _box(0.0, wh / 2, sz * hl, hw * 2, wh, scs(0.3))
        house.append(_static(v, f, C_HOUSE if sz > 0 else C_HOUSE_DK, "wall %s" % ("front" if sz > 0 else "back")))
    for sx in (-1, 1):
        v, f = _box(sx * hw, wh / 2, 0.0, scs(0.3), wh, hl * 2)
        house.append(_static(v, f, C_HOUSE_DK if sx > 0 else C_HOUSE, "wall %s" % ("east" if sx > 0 else "west")))
    for sx in (-1, 1):
        rv = [(-hw * sx, wh, -hl), (0.0, wh + roof_rise, -hl),
              (0.0, wh + roof_rise, hl), (-hw * sx, wh, hl)]
        house.append(_static(rv, [(0, 1, 2, 3)], C_ROOF, "roof plane %s" % ("W" if sx > 0 else "E")))
    # Roof shingle rows for texture
    shingle_col = (50, 35, 28)
    n_shingles = 6
    for si in range(n_shingles):
        t = si / n_shingles
        y_shingle = wh + roof_rise * t
        x_off = hw * (1 - t)
        for sx in (-1, 1):
            sv = [(sx * x_off, y_shingle, -hl), (sx * x_off, y_shingle + scs(0.04), -hl),
                  (sx * x_off, y_shingle + scs(0.04), hl), (sx * x_off, y_shingle, hl)]
            house.append(_static(sv, [(0, 1, 2, 3)], shingle_col, "shingle row %d %s" % (si + 1, "W" if sx > 0 else "E")))
    # Roof ridge cap
    rv2 = [(-scs(0.05), wh + roof_rise - scs(0.02), -hl), (scs(0.05), wh + roof_rise - scs(0.02), -hl),
           (scs(0.05), wh + roof_rise + scs(0.06), hl), (-scs(0.05), wh + roof_rise + scs(0.06), hl)]
    house.append(_static(rv2, [(0, 1, 2, 3)], (60, 45, 35), "roof ridge cap"))
    fv, ff = _box(0.0, scs(-fd / 2), 0.0, hw * 2 + scs(0.2), fd, hl * 2 + scs(0.2))
    house.append(_static(fv, ff, C_FOUNDATION, "foundation"))
    # Front door with frame
    dv, df = _box(-hw * 0.7, scs(1.0), hl, scs(1.0), scs(2.0), scs(0.1))
    house.append(_static(dv, df, C_HOUSE_DK, "front door"))
    # Door frame
    frv, frf = _box(-hw * 0.7 - scs(0.06), scs(1.0), hl + scs(0.01), scs(1.12), scs(2.12), scs(0.04))
    house.append(_static(frv, frf, (100, 80, 60), "door frame"))
    # Door knob
    knv, knf = _solid_cylinder(scs(0.03), 0, scs(0.06), seg=8)
    knv = remap_yz(knv)
    knob = _static(knv, knf, (220, 200, 100), "door knob")
    knob.pivot = np.array([-hw * 0.7 + scs(0.35), scs(1.0), hl + scs(0.06)])
    house.append(knob)
    # Windows with frames and glass
    for zc, xc in [(-hl * 0.5, -hw * 0.3), (-hl * 0.5, hw * 0.3), (hl * 0.5, -hw * 0.3), (hl * 0.5, hw * 0.3)]:
        # Window glass
        wv, wf = _box(xc, scs(1.5), zc, scs(0.8), scs(0.8), scs(0.05))
        house.append(_static(wv, wf, (120, 180, 220), "window glass"))
        # Window frame
        fr_wv, fr_wf = _box(xc, scs(1.5), zc, scs(0.88), scs(0.88), scs(0.03))
        house.append(_static(fr_wv, fr_wf, (100, 80, 60), "window frame"))
        # Window cross mullions
        mv, mf = _box(xc, scs(1.5), zc, scs(0.04), scs(0.8), scs(0.06))
        house.append(_static(mv, mf, (100, 80, 60), "window mullion V"))
        mv2, mf2 = _box(xc, scs(1.5), zc, scs(0.8), scs(0.04), scs(0.06))
        house.append(_static(mv2, mf2, (100, 80, 60), "window mullion H"))
    # Gutters along roof eaves
    gutter_col = (130, 125, 115)
    for sz in (-1, 1):
        gv2, gf2 = _box(0.0, wh - scs(0.05), sz * hl, hw * 2 + scs(0.1), scs(0.06), scs(0.08))
        house.append(_static(gv2, gf2, gutter_col, "gutter %s" % ("front" if sz > 0 else "back")))
    # Downspouts at corners
    for sx in (-1, 1):
        dv2, df2 = _solid_cylinder(scs(0.04), 0, scs(2.5), seg=8)
        dv2 = remap_yz(dv2)
        ds = _static(dv2, df2, gutter_col, "downspout %s" % ("E" if sx > 0 else "W"))
        ds.pivot = np.array([sx * (hw + scs(0.05)), scs(1.25), hl])
        house.append(ds)
    # Interior walls
    for sz in (-1, 1):
        v, f = _box(0.0, wh * 0.45, sz * scs(1.5), hw * 2 - scs(0.4), wh * 0.9, scs(0.1))
        house.append(_static(v, f, C_INTERIOR, "interior wall %s" % ("front" if sz > 0 else "back")))
    for sx in (-1, 1):
        v, f = _box(sx * scs(2.0), wh * 0.45, 0.0, scs(0.1), wh * 0.9, hl * 2 - scs(0.4))
        house.append(_static(v, f, C_INTERIOR, "interior wall %s" % ("E" if sx > 0 else "W")))
    # Staircase to cellar (from house floor down to cellar)
    for i in range(6):
        step_y = scs(-i * 0.4) - scs(0.1)
        v, f = _box(scs(8.0) - scs(0.5), step_y, scs(0.5 + i * 0.3), scs(0.8), scs(0.1), scs(0.3))
        house.append(_static(v, f, C_STAIR, "cellar stair %d" % (i + 1)))
    # Chimney/flue
    v, f = _solid_cylinder(scs(0.15), wh + roof_rise, wh + roof_rise + scs(0.8), seg=12)
    v = remap_yz(v)
    flue = _static(v, f, C_CHIMNEY, "house flue")
    flue.pivot = np.array([-hw * 0.3, wh, hl * 0.2])
    house.append(flue)
    # Horizontal siding lines on walls
    siding_col = (120, 100, 75)
    for si in range(5):
        sy = scs(0.5 + si * 0.5)
        for sz in (-1, 1):
            sv, sf = _box(0.0, sy, sz * hl, hw * 2 + scs(0.02), scs(0.03), scs(0.02))
            house.append(_static(sv, sf, siding_col, "siding line %d %s" % (si + 1, "front" if sz > 0 else "back")))
    # Front porch with steps, posts, and overhang
    porch_col = (110, 90, 70)
    pv2, pf2 = _box(-hw * 0.7, scs(0.02), hl + scs(0.3), scs(1.4), scs(0.04), scs(0.8))
    house.append(_static(pv2, pf2, porch_col, "porch deck"))
    for si in range(2):
        sty = scs(0.02 - si * 0.08)
        sv3, sf3 = _box(-hw * 0.7, sty, hl + scs(0.3 + si * 0.2), scs(1.4), scs(0.06), scs(0.2))
        house.append(_static(sv3, sf3, porch_col, "porch step %d" % (si + 1)))
    for px in (-hw * 0.7 - scs(0.5), -hw * 0.7 + scs(0.5)):
        ppv, ppf = _solid_cylinder(scs(0.04), 0, scs(2.0), seg=8)
        ppv = remap_yz(ppv)
        post = _static(ppv, ppf, (100, 80, 60), "porch post")
        post.pivot = np.array([px, scs(0.04), hl + scs(0.6)])
        house.append(post)
    pov, pof = _box(-hw * 0.7, scs(2.0), hl + scs(0.3), scs(1.4), scs(0.04), scs(0.8))
    house.append(_static(pov, pof, C_ROOF, "porch overhang"))
    # Roof vent
    rvv, rvf = _box(0.0, wh + roof_rise * 0.5, -hl * 0.3, scs(0.3), scs(0.15), scs(0.2))
    house.append(_static(rvv, rvf, (80, 70, 60), "roof vent"))
    # Foundation texture lines
    found_col = (90, 90, 100)
    for fi in range(3):
        fy = scs(-fd * (0.2 + fi * 0.25))
        for sz in (-1, 1):
            fv3, ff3 = _box(0.0, fy, sz * hl, hw * 2 + scs(0.04), scs(0.02), scs(0.02))
            house.append(_static(fv3, ff3, found_col, "foundation line %d %s" % (fi + 1, "front" if sz > 0 else "back")))
    # Window sills
    sill_col = (90, 75, 55)
    for zc, xc in [(-hl * 0.5, -hw * 0.3), (-hl * 0.5, hw * 0.3), (hl * 0.5, -hw * 0.3), (hl * 0.5, hw * 0.3)]:
        sv4, sf4 = _box(xc, scs(1.05), zc, scs(0.92), scs(0.04), scs(0.08))
        house.append(_static(sv4, sf4, sill_col, "window sill"))
    # Address plaque
    apv, apf = _box(-hw * 0.7 + scs(0.3), scs(1.3), hl + scs(0.06), scs(0.2), scs(0.12), scs(0.02))
    house.append(_static(apv, apf, (180, 160, 120), "address plaque"))
    # Metal gutters along roof eaves (front and back)
    for sz in (-1, 1):
        gv2, gf2 = _box(0.0, wh - scs(0.02), sz * hl, hw * 2 + scs(0.1), scs(0.06), scs(0.06))
        house.append(_static(gv2, gf2, C_GALV, "gutter %s" % ("front" if sz > 0 else "back")))
    # Downspouts (2: front-left and front-right corners)
    for dx in (-hw + scs(0.1), hw - scs(0.1)):
        spv, spf = _solid_cylinder(scs(0.03), 0, wh, seg=8)
        spv = remap_yz(spv)
        spout = _static(spv, spf, C_GALV, "downspout")
        spout.pivot = np.array([dx, 0.0, hl])
        house.append(spout)
        # Elbow at bottom
        epv, epf = _box(dx, scs(0.03), hl + scs(0.15), scs(0.06), scs(0.06), scs(0.15))
        house.append(_static(epv, epf, C_GALV, "downspout elbow"))
    # Window shutters (pairs on each window)
    for zc, xc in [(-hl * 0.5, -hw * 0.3), (-hl * 0.5, hw * 0.3), (hl * 0.5, -hw * 0.3), (hl * 0.5, hw * 0.3)]:
        for sx2 in (-1, 1):
            shx = xc + sx2 * scs(0.5)
            shv, shf = _box(shx, scs(1.5), zc, scs(0.08), scs(0.8), scs(0.04))
            house.append(_static(shv, shf, C_SHUTTER, "window shutter"))
            # Shutter slats (2 horizontal lines)
            for si2 in range(3):
                slv, slf = _box(shx, scs(1.2 + si2 * 0.3), zc, scs(0.09), scs(0.02), scs(0.05))
                house.append(_static(slv, slf, (40, 35, 28), "shutter slat"))
    # Weather vane on roof peak (rooster-style: horizontal bar + arrow)
    wv_base_y = wh + roof_rise + scs(0.15)
    wv_post_v, wv_post_f = _solid_cylinder(scs(0.015), 0, scs(0.2), seg=6)
    wv_post_v = remap_yz(wv_post_v)
    wv_post = _static(wv_post_v, wv_post_f, C_METAL, "weather vane post")
    wv_post.pivot = np.array([0.0, wv_base_y, -hl * 0.2])
    house.append(wv_post)
    # Weather vane arrow (horizontal bar)
    wv_bar_v, wv_bar_f = _box(0.0, wv_base_y + scs(0.2), -hl * 0.2, scs(0.3), scs(0.02), scs(0.02))
    house.append(_static(wv_bar_v, wv_bar_f, C_WEATHER_VANE, "weather vane bar"))
    # Arrow head (triangle)
    wv_head = [(scs(0.15), wv_base_y + scs(0.2), -hl * 0.2),
               (scs(0.22), wv_base_y + scs(0.22), -hl * 0.2),
               (scs(0.15), wv_base_y + scs(0.24), -hl * 0.2)]
    house.append(_static(wv_head, [(0, 1, 2)], C_WEATHER_VANE, "weather vane arrow"))
    # Copper roof flashing along ridge
    cf_v, cf_f = _box(0.0, wh + roof_rise + scs(0.03), 0.0, scs(0.12), scs(0.03), hl * 2)
    house.append(_static(cf_v, cf_f, C_COPPER, "ridge flashing"))
    # Metal kick plate on door bottom
    kv, kf = _box(-hw * 0.7, scs(0.15), hl + scs(0.07), scs(0.9), scs(0.15), scs(0.02))
    house.append(_static(kv, kf, C_METAL_DK, "door kick plate"))
    # Door panels (2 vertical recessed panels)
    door_panel_col = (90, 72, 52)
    for dpi in range(2):
        dpx = -hw * 0.7 + scs(0.2 + dpi * 0.45)
        dpv, dpf = _box(dpx, scs(0.9), hl + scs(0.08), scs(0.35), scs(1.4), scs(0.01))
        house.append(_static(dpv, dpf, door_panel_col, "door panel %d" % (dpi + 1)))
    # Door top window (small transom)
    twv, twf = _box(-hw * 0.7, scs(2.05), hl + scs(0.06), scs(0.6), scs(0.2), scs(0.02))
    house.append(_static(twv, twf, (120, 180, 220), "door transom"))
    # Corner boards at all 4 house corners
    corner_col = (100, 82, 60)
    for cx2, cz2 in [(-hw, -hl), (hw, -hl), (-hw, hl), (hw, hl)]:
        cbv, cbf = _box(cx2, wh / 2, cz2, scs(0.08), wh + scs(0.02), scs(0.08))
        house.append(_static(cbv, cbf, corner_col, "corner board"))
    # Window glass reflection lines (diagonal highlight on each window)
    refl_col = (180, 210, 235)
    for zc, xc in [(-hl * 0.5, -hw * 0.3), (-hl * 0.5, hw * 0.3), (hl * 0.5, -hw * 0.3), (hl * 0.5, hw * 0.3)]:
        rv4, rf4 = _box(xc - scs(0.15), scs(1.5), zc, scs(0.04), scs(0.8), scs(0.06))
        house.append(_static(rv4, rf4, refl_col, "window reflection"))
    # Chimney crown (wider cap with lip)
    ch_crown_v, ch_crown_f = _solid_cylinder(scs(0.18), wh + roof_rise + scs(0.75), wh + roof_rise + scs(0.82), seg=12)
    ch_crown_v = remap_yz(ch_crown_v)
    ch_crown = _static(ch_crown_v, ch_crown_f, (90, 80, 70), "chimney crown")
    ch_crown.pivot = np.array([-hw * 0.3, wh, hl * 0.2])
    house.append(ch_crown)
    parts.append(Part("house", "HOUSE STRUCTURE", house,
                      ["%.0f m x %.0f m, %.0f m walls" % (HOUSE["length_m"], HOUSE["width_m"], HOUSE["wall_height_m"]),
                       "floor area: %.0f m2 (%.0f sq ft)" % (HOUSE["floor_area_m2"], HOUSE["floor_area_m2"] * 10.764),
                       "roof pitch: %.0f deg, occupants: %d" % (HOUSE["roof_pitch_deg"], HOUSE["occupants"]),
                       "foundation depth: %.1f m" % HOUSE["foundation_depth_m"],
                       "interior: 4 rooms, staircase to cellar, flue chimney",
                       "exterior: siding, porch, shutters, gutters+downspouts, weather vane"],
                      1, (0, 0.8, 0), C_HOUSE))

    # --- CELLAR ---
    cellar = []
    cl = scs(DIMS["cellar_length_m"] / 2)
    cw = scs(DIMS["cellar_width_m"] / 2)
    ch = scs(DIMS["cellar_height_m"])
    cd = scs(DIMS["cellar_depth_m"])
    cx = scs(3.0)
    cy = scs(-DIMS["cellar_depth_m"] - DIMS["cellar_height_m"] / 2)
    for sz in (-1, 1):
        v, f = _box(cx, cy, sz * cl, cw * 2, ch, scs(0.2))
        cellar.append(_static(v, f, C_CELLAR, "cellar wall %s" % ("N" if sz > 0 else "S")))
        vi, fi = _box(cx, cy, sz * cl + sz * scs(0.01), cw * 2, ch, scs(0.04))
        cellar.append(_static(vi, fi, C_INSUL, "XPS insulation %s" % ("N" if sz > 0 else "S")))
    for sx in (-1, 1):
        v, f = _box(cx + sx * cw, cy, 0.0, scs(0.2), ch, cl * 2)
        cellar.append(_static(v, f, C_CELLAR, "cellar wall %s" % ("E" if sx > 0 else "W")))
        vi, fi = _box(cx + sx * cw + sx * scs(0.01), cy, 0.0, scs(0.04), ch, cl * 2)
        cellar.append(_static(vi, fi, C_INSUL, "XPS insulation %s" % ("E" if sx > 0 else "W")))
    v, f = _box(cx, cy - ch / 2, 0.0, cw * 2, scs(0.15), cl * 2)
    cellar.append(_static(v, f, C_CELLAR_INT, "cellar floor"))
    v, f = _box(cx, cy + ch / 2, 0.0, cw * 2, scs(0.15), cl * 2)
    cellar.append(_static(v, f, C_CELLAR_INT, "cellar ceiling"))
    dv, df = _box(cx, scs(0.0), 0.0, scs(0.9), scs(0.15), scs(0.9))
    cellar.append(_static(dv, df, C_HOUSE_DK, "cellar access hatch (at grade)"))
    for sx in (-1, 1):
        v, f = _box(cx + sx * (cw + scs(0.5)), scs(-DIMS["cellar_depth_m"] / 2 - DIMS["cellar_height_m"] / 2), 0.0, scs(1.0), scs(DIMS["cellar_depth_m"] + DIMS["cellar_height_m"]), cl * 2 + scs(1.0))
        cellar.append(_static(v, f, C_DIRT, "soil %s" % ("E" if sx > 0 else "W")))
    parts.append(Part("cellar", "FREE CELLAR (underground)", cellar,
                      ["%.0f m x %.0f m x %.0f m = %.1f m3" % (DIMS["cellar_length_m"], DIMS["cellar_width_m"],
                                                                DIMS["cellar_height_m"], DIMS["cellar_volume_m3"]),
                       "ceiling depth: %.1f m below grade, floor: %.1f m" % (DIMS["cellar_depth_m"], DIMS["cellar_depth_m"] + DIMS["cellar_height_m"]),
                       "walls: %.0f mm concrete + %.0f mm XPS insulation" % (DIMS["cellar_wall_mm"], DIMS["cellar_insulation_mm"]),
                       "target: %.0f C, %.0f%% RH" % (CELLAR["target_temp_c"], CELLAR["target_humidity_pct"]),
                       "air replaced every %.0f days by vacuum pump" % DIMS["vacuum_cycle_days"],
                       "sensors: temp + humidity, LED lighting, floor drainage"],
                      2, (1.0, -0.6, 0), C_CELLAR))

    # --- EARTH-TUBE NETWORK ---
    tubes = []
    n_tubes = DIMS["tube_count"]
    tube_d = scs(DIMS["tube_d_m"])
    tube_l = scs(DIMS["tube_length_m"])
    spacing = scs(DIMS["tube_spacing_m"])
    tube_start_x = scs(-12.0)
    tube_end_x = scs(18.0)
    for i in range(n_tubes):
        zc = scs(-5.0) + i * spacing
        v, f = _solid_cylinder(tube_d / 2, 0, tube_l, seg=16)
        v = np.asarray(v, float) @ rot_x(math.pi / 2).T
        tm = _static(v.tolist(), f, C_TUBE, "earth tube %d" % (i + 1))
        tm.pivot = np.array([tube_start_x + tube_l / 2, scs(-DIMS["tube_depth_m"]), zc])
        tubes.append(tm)
        v, f = _solid_cylinder(tube_d / 2, 0, scs(DIMS["tube_inlet_height_m"] + DIMS["tube_depth_m"]), seg=12)
        v = remap_yz(v)
        inlet = _static(v, f, C_TUBE, "inlet stack %d" % (i + 1))
        inlet.pivot = np.array([tube_start_x, 0.0, zc])
        tubes.append(inlet)
        # Inlet screen
        sv, sf = _solid_cylinder(tube_d / 2 * 1.1, scs(DIMS["tube_inlet_height_m"] - 0.05),
                                 scs(DIMS["tube_inlet_height_m"]), seg=12)
        sv = remap_yz(sv)
        screen = _static(sv, sf, C_INLET_SCREEN, "inlet screen %d" % (i + 1))
        screen.pivot = np.array([tube_start_x, 0.0, zc])
        tubes.append(screen)
        v, f = _solid_cylinder(scs(0.15), scs(DIMS["tube_inlet_height_m"]),
                               scs(DIMS["tube_inlet_height_m"] + 0.15), seg=12)
        v = remap_yz(v)
        hood = _static(v, f, C_HOUSE_DK, "inlet hood %d" % (i + 1))
        hood.pivot = np.array([tube_start_x, 0.0, zc])
        tubes.append(hood)
        v, f = _solid_cylinder(tube_d / 2, 0, scs(DIMS["tube_outlet_height_m"] + DIMS["tube_depth_m"]), seg=12)
        v = remap_yz(v)
        outlet = _static(v, f, C_TUBE, "outlet riser %d" % (i + 1))
        outlet.pivot = np.array([tube_end_x, 0.0, zc])
        tubes.append(outlet)
        v, f = _box(tube_start_x + tube_l / 2, scs(-DIMS["tube_depth_m"]), zc, tube_l + scs(0.5), scs(0.6), scs(0.8))
        tubes.append(_static(v, f, C_DIRT_DK, ""))
    v, f = _solid_cylinder(scs(0.25), 0, scs(3.0), seg=16)
    v = np.asarray(v, float) @ rot_x(math.pi / 2).T
    manifold = _static(v.tolist(), f, C_PLENUM, "outlet manifold")
    manifold.pivot = np.array([tube_end_x + scs(1.5), scs(DIMS["tube_outlet_height_m"]),
                               scs(-5.0) + (n_tubes - 1) * spacing / 2])
    tubes.append(manifold)
    parts.append(Part("tubes", "EARTH-TUBE HEAT EXCHANGER NETWORK", tubes,
                      ["%d parallel tubes, %.0f m each, buried %.1f m deep" % (n_tubes, DIMS["tube_length_m"], DIMS["tube_depth_m"]),
                       "tube: %.0f mm %s" % (DIMS["tube_d_m"] * 1000, DIMS["tube_material"]),
                       "spacing: %.1f m, total length: %.0f m" % (DIMS["tube_spacing_m"], n_tubes * DIMS["tube_length_m"]),
                       "inlets: screened + rain hoods at %.1f m above grade" % DIMS["tube_inlet_height_m"],
                       "soil temp: %.0f C (summer) / %.0f C (winter)" % (SOIL_TEMP_SUMMER_C, SOIL_TEMP_WINTER_C),
                       "effectiveness: %.0f%% / %.0f%%" % (EARTH_TUBE["effectiveness_summer"] * 100, EARTH_TUBE["effectiveness_winter"] * 100)],
                      3, (-1.0, -0.8, 0.5), C_TUBE))

    # --- VACUUM PUMP ---
    pump = []
    pd = scs(DIMS["vacuum_pump_d_m"] / 2)
    pl = scs(DIMS["vacuum_pump_l_m"])
    v, f = _solid_cylinder(pd, -pl / 2, pl / 2, seg=20)
    v = np.asarray(v, float) @ rot_x(math.pi / 2).T
    pm = _static(v.tolist(), f, C_PUMP, "vacuum pump body")
    pm.pivot = np.array([cx, cy + scs(0.5), cl + scs(0.3)])
    pump.append(pm)
    v, f = _solid_cylinder(pd * 0.7, pl / 2, pl / 2 + scs(0.15), seg=16)
    v = np.asarray(v, float) @ rot_x(math.pi / 2).T
    motor = _static(v.tolist(), f, C_PUMP_DK, "pump motor")
    motor.pivot = np.array([cx, cy + scs(0.5), cl + scs(0.3)])
    pump.append(motor)
    # Pump mounting bracket
    bv, bf = _box(cx, cy + scs(0.35), cl + scs(0.3), scs(0.3), scs(0.06), scs(0.2))
    pump.append(_static(bv, bf, (70, 70, 75), "pump bracket"))
    # Pressure gauge (small cylinder on top)
    gv, gf = _solid_cylinder(scs(0.06), pl / 2 + scs(0.16), pl / 2 + scs(0.22), seg=10)
    gv = np.asarray(gv, float) @ rot_x(math.pi / 2).T
    gauge = _static(gv.tolist(), gf, (200, 200, 200), "pressure gauge")
    gauge.pivot = np.array([cx, cy + scs(0.5), cl + scs(0.3)])
    pump.append(gauge)
    # Exhaust port
    ev, ef = _solid_cylinder(scs(0.04), pl / 2 + scs(0.22), pl / 2 + scs(0.3), seg=8)
    ev = np.asarray(ev, float) @ rot_x(math.pi / 2).T
    exhaust = _static(ev.tolist(), ef, (100, 100, 105), "exhaust port")
    exhaust.pivot = np.array([cx, cy + scs(0.5), cl + scs(0.3)])
    pump.append(exhaust)
    pump.append(_pipe((cx, cy + scs(0.5), cl + scs(0.3)), (cx, cy + scs(0.5), cl - scs(0.2)),
                      scs(DIMS["vacuum_pipe_d_m"] / 2), C_PIPE_VAC, seg=8))
    pump.append(_pipe((cx, cy + scs(0.5), cl + scs(0.3)),
                      (tube_end_x + scs(1.5), scs(DIMS["tube_outlet_height_m"]),
                       scs(-5.0) + (n_tubes - 1) * spacing / 2),
                      scs(DIMS["vacuum_pipe_d_m"] / 2), C_PIPE_VAC, seg=8))
    vac_kwh_yr = DIMS["vacuum_pump_watts"] * DIMS["vacuum_cycle_hours"] * 365.0 / DIMS["vacuum_cycle_days"] / 1000.0
    parts.append(Part("vacuum", "VACUUM PUMP (cellar air replacement)", pump,
                      ["flow: %.0f CFM, power: %.0f W" % (DIMS["vacuum_pump_flow_cfm"], DIMS["vacuum_pump_watts"]),
                       "runs %.0f hrs every %.0f days" % (DIMS["vacuum_cycle_hours"], DIMS["vacuum_cycle_days"]),
                       "replaces %.0f%% of cellar air per cycle" % (CELLAR["vacuum_replacement_frac"] * 100),
                       "draws ONLY earth-cooled tube air into cellar",
                       "annual energy: %.1f kWh ($%.2f)" % (vac_kwh_yr, vac_kwh_yr * FINANCE["electricity_price_kwh"])],
                      4, (0.5, 0.3, 0.8), C_PUMP))

    # --- VENTILATION PLENUM + DUCTS ---
    vent = []
    pl_l = scs(DIMS["plenum_length_m"])
    pl_w = scs(DIMS["plenum_width_m"])
    pl_h = scs(DIMS["plenum_height_m"])
    # Main plenum box
    v, f = _box(0.0, wh + scs(0.2), 0.0, pl_l, pl_h, pl_w)
    vent.append(_static(v, f, C_PLENUM, "main plenum"))
    # Fan housing (cylinder inside plenum)
    v, f = _solid_cylinder(scs(0.15), wh + scs(0.15), wh + scs(0.25), seg=16)
    v = remap_yz(v)
    fh = _static(v, f, (90, 90, 100), "fan housing")
    fh.pivot = np.array([0.0, wh + scs(0.2), 0.0])
    vent.append(fh)
    # Fan blades in housing
    for bi in range(4):
        ang_b = bi * math.pi / 2
        bvx = math.cos(ang_b) * scs(0.12)
        bvz = math.sin(ang_b) * scs(0.12)
        bv, bf = _box(bvx * 0.5, wh + scs(0.19), bvz * 0.5, scs(0.12), scs(0.01), scs(0.03))
        vent.append(_static(bv, bf, (70, 70, 80), "vent fan blade %d" % (bi + 1)))
    # Damper plate (angled baffle)
    dv2, df2 = _box(scs(0.3), wh + scs(0.2), scs(0.5), scs(0.04), pl_h * 0.8, pl_w * 0.7)
    vent.append(_static(dv2, df2, (100, 100, 110), "damper plate"))
    # Mixing chamber divider
    mv2, mf2 = _box(scs(-0.3), wh + scs(0.2), scs(-0.5), scs(0.04), pl_h * 0.9, pl_w * 0.8)
    vent.append(_static(mv2, mf2, (80, 85, 95), "mixing chamber divider"))
    for i in range(DIMS["supply_ducts"]):
        xc = (i - 1.5) * scs(3.0)
        v, f = _solid_cylinder(scs(DIMS["supply_duct_d_m"] / 2), 0, scs(4.0), seg=12)
        v = np.asarray(v, float) @ rot_x(math.pi / 2).T
        duct = _static(v.tolist(), f, C_DUCT, "supply duct %d" % (i + 1))
        duct.pivot = np.array([xc, wh - scs(0.3), scs(2.0)])
        vent.append(duct)
    for i in range(DIMS["return_ducts"]):
        xc = (i - 0.5) * scs(4.0)
        v, f = _solid_cylinder(scs(DIMS["return_duct_d_m"] / 2), 0, scs(5.0), seg=12)
        v = np.asarray(v, float) @ rot_x(math.pi / 2).T
        duct = _static(v.tolist(), f, C_DUCT_RET, "return duct %d" % (i + 1))
        duct.pivot = np.array([xc, wh - scs(0.3), -scs(2.0)])
        vent.append(duct)
    vent.append(_pipe((tube_end_x + scs(1.5), scs(DIMS["tube_outlet_height_m"]),
                       scs(-5.0) + (n_tubes - 1) * spacing / 2),
                      (0.0, wh + scs(0.2), 0.0), scs(0.12), C_DUCT, seg=8))
    parts.append(Part("vent", "VENTILATION PLENUM + DUCTS", vent,
                      ["plenum: %.0f m x %.1f m x %.1f m" % (DIMS["plenum_length_m"], DIMS["plenum_width_m"], DIMS["plenum_height_m"]),
                       "%d supply ducts (%.0f mm), %d return ducts (%.0f mm)" % (
                           DIMS["supply_ducts"], DIMS["supply_duct_d_m"] * 1000,
                           DIMS["return_ducts"], DIMS["return_duct_d_m"] * 1000),
                       "vent fan: %.0f CFM, %.0f W" % (DIMS["vent_fan_flow_cfm"], DIMS["vent_fan_watts"]),
                       "fresh air: %.1f ACH (ASHRAE 62.2)" % HOUSE["air_changes_hr"]],
                      5, (0, 1.0, -0.3), C_PLENUM))

    # --- AIR FILTERS ---
    filters = []
    for i in range(DIMS["filter_count"]):
        xc = (i - 0.5) * scs(1.0)
        v, f = _box(xc, wh + scs(0.1), scs(3.0), scs(DIMS["filter_w_m"]), scs(DIMS["filter_h_m"]), scs(DIMS["filter_d_m"]))
        filters.append(_static(v, f, C_FILTER, "MERV-13 filter %d" % (i + 1)))
    parts.append(Part("filters", "AIR FILTERS (MERV-13)", filters,
                      ["%d MERV-13 filters" % DIMS["filter_count"],
                       "removes pollen, dust, bacteria, mold spores",
                       "efficiency: %.0f%% particle removal" % (VENT["filter_efficiency"] * 100),
                       "health: CO2 -%.0f ppm, particulates -%.0f%%" % (HEALTH["co2_reduction_ppm"], HEALTH["particulate_reduction_pct"])],
                      6, (0, 1.2, 0.4), C_FILTER))

    # --- AC UNIT ---
    ac = []
    # Base pad (concrete)
    v, f = _box(hw + scs(1.0), scs(-0.03), -hl + scs(1.0), scs(0.7), scs(0.06), scs(0.7))
    ac.append(_static(v, f, (120, 120, 115), "AC base pad"))
    # Condenser housing
    v, f = _box(hw + scs(1.0), scs(0.3), -hl + scs(1.0), scs(0.5), scs(0.6), scs(0.5))
    ac.append(_static(v, f, C_AC_COND, "AC condenser (exterior)"))
    # Metal condenser coil fins (vertical strips on sides)
    for fi2 in range(6):
        fx2 = (fi2 - 2.5) * scs(0.08)
        for sz2 in (-1, 1):
            fv3, ff3 = _box(hw + scs(1.0) + sz2 * scs(0.26), scs(0.3), fx2, scs(0.01), scs(0.5), scs(0.03))
            ac.append(_static(fv3, ff3, C_METAL, "condenser fin"))
    # Copper refrigerant line (visible section)
    ac.append(_pipe((hw + scs(1.0), scs(0.5), -hl + scs(1.0)),
                    (hw + scs(0.8), scs(0.4), -hl + scs(0.8)),
                    scs(0.015), C_COPPER, seg=6))
    # Condensate drip pan under evaporator
    dpv, dpf = _box(0.0, wh + scs(0.12), scs(1.5), scs(DIMS["ac_evaporator_d_m"] + 0.05), scs(0.04), scs(0.2))
    ac.append(_static(dpv, dpf, C_METAL_DK, "drip pan"))
    # Drip pan drain line
    ac.append(_pipe((scs(0.15), wh + scs(0.12), scs(1.55)),
                    (scs(0.15), wh - scs(0.1), scs(1.55)),
                    scs(0.01), C_COPPER_PATINA, seg=5))
    # Rust streaks on base pad
    for ri2 in range(3):
        rx2 = (ri2 - 1) * scs(0.15)
        rv3, rf3 = _box(hw + scs(1.0) + rx2, scs(0.0), -hl + scs(1.0) + scs(0.25),
                        scs(0.04), scs(0.02), scs(0.02))
        ac.append(_static(rv3, rf3, C_RUST, "rust streak %d" % (ri2 + 1)))
    # Condenser fan with blades
    v, f = _annulus_cylinder(scs(0.22), scs(0.05), scs(0.55), scs(0.65), seg=20)
    fan = Mesh(v, f, C_PUMP_DK, name="condenser fan housing", group="acfan")
    fan.pivot = np.array([hw + scs(1.0), scs(0.3) + scs(0.6), -hl + scs(1.0)])
    ac.append(fan)
    # Fan blades (5 blades as thin boxes)
    for bi in range(5):
        ang_b = bi * 2 * math.pi / 5
        bvx = math.cos(ang_b) * scs(0.18)
        bvz = math.sin(ang_b) * scs(0.18)
        bv, bf = _box(bvx * 0.5, scs(0.62), bvz * 0.5, scs(0.18), scs(0.02), scs(0.04))
        blade = _static(bv, bf, (80, 80, 85), "fan blade %d" % (bi + 1))
        blade.pivot = np.array([hw + scs(1.0), scs(0.3) + scs(0.6), -hl + scs(1.0)])
        blade.group = "acfan"
        ac.append(blade)
    # Compressor box inside condenser
    v, f = _box(hw + scs(0.85), scs(0.15), -hl + scs(0.85), scs(0.2), scs(0.25), scs(0.2))
    ac.append(_static(v, f, (60, 60, 65), "compressor"))
    # Fan guard grille (concentric ring on top of condenser fan)
    guard_v, guard_f = _annulus_cylinder(scs(0.21), scs(0.07), scs(0.66), scs(0.67), seg=16)
    guard = Mesh(guard_v, guard_f, (50, 50, 55), name="fan guard ring", group="acfan")
    guard.pivot = np.array([hw + scs(1.0), scs(0.3) + scs(0.6), -hl + scs(1.0)])
    ac.append(guard)
    # Fan guard center hub
    hub_v, hub_f = _solid_cylinder(scs(0.04), scs(0.66), scs(0.68), seg=8)
    hub_v = remap_yz(hub_v)
    hub = _static(hub_v, hub_f, (50, 50, 55), "fan guard hub")
    hub.pivot = np.array([hw + scs(1.0), scs(0.3) + scs(0.6), -hl + scs(1.0)])
    ac.append(hub)
    # Service valve (small cylinder on side of condenser)
    sv_v, sv_f = _solid_cylinder(scs(0.03), 0, scs(0.08), seg=8)
    sv_v = remap_yz(sv_v)
    valve = _static(sv_v, sv_f, (180, 180, 80), "service valve")
    valve.pivot = np.array([hw + scs(1.0) + scs(0.26), scs(0.35), -hl + scs(0.8)])
    ac.append(valve)
    # Refrigerant line mounting brackets (2 small metal clips)
    for bi in range(2):
        bt = bi * 0.4
        brv, brf = _box(hw + scs(0.5 + bt), scs(0.3 + bt * 0.5), -hl + scs(0.9 + bt * 0.3),
                       scs(0.04), scs(0.04), scs(0.04))
        ac.append(_static(brv, brf, C_METAL_DK, "refrigerant bracket %d" % (bi + 1)))
    # Refrigerant lines with insulation sleeve
    ac.append(_pipe((hw + scs(1.0), scs(0.5), -hl + scs(1.0)),
                    (hw - scs(0.2), wh + scs(0.2), scs(1.5)),
                    scs(DIMS["ac_refrigerant_lines_d_m"] / 2), C_AC_LINE, seg=6))
    # Insulation sleeve (thicker, darker)
    ac.append(_pipe((hw + scs(1.0), scs(0.5), -hl + scs(1.0)),
                    (hw - scs(0.2), wh + scs(0.2), scs(1.5)),
                    scs(DIMS["ac_refrigerant_lines_d_m"] / 2 + scs(0.01)), (40, 40, 45), seg=6))
    # Evaporator coil in plenum
    v, f = _box(0.0, wh + scs(0.2), scs(1.5), scs(DIMS["ac_evaporator_d_m"]), scs(DIMS["ac_evaporator_h_m"]), scs(0.15))
    ac.append(_static(v, f, C_AC_EVAP, "AC evaporator (in plenum)"))
    # Evaporator fins (thin vertical strips)
    for fi in range(4):
        fx = scs((fi - 1.5) * 0.08)
        fv2, ff2 = _box(fx, wh + scs(0.2), scs(1.5), scs(0.02), scs(DIMS["ac_evaporator_h_m"] * 0.9), scs(0.14))
        ac.append(_static(fv2, ff2, (140, 150, 155), "evap fin %d" % (fi + 1)))
    parts.append(Part("ac", "AC UNIT (summer supplementary)", ac,
                      ["capacity: %.0f W (%.0f BTU/hr)" % (AC_MODE["cooling_capacity_w"], AC_MODE["cooling_capacity_w"] * 3.412),
                       "power: %.0f W, SEER %.0f, COP %.1f" % (AC_MODE["power_consumption_w"], AC_MODE["seer"], AC_MODE["cop"]),
                       "refrigerant: %s" % DIMS["ac_refrigerant"],
                       "activates ONLY above %.0f C outdoor temp" % AC_MODE["activation_temp_c"],
                       "NOT used in cellar mode -- cellar is passive earth-cooled"],
                      7, (1.2, 0.2, -0.8), C_AC_COND))

    # --- SOLAR CHIMNEY ---
    chimney = []
    ch_h = scs(DIMS["chimney_height_m"])
    ch_d = scs(DIMS["chimney_d_m"] / 2)
    # Main chimney shaft
    v, f = _solid_cylinder(ch_d, 0, ch_h, seg=16)
    v = remap_yz(v)
    cm = _static(v, f, C_CHIMNEY, "solar chimney")
    cm.pivot = np.array([hw * 0.6, wh, -hl * 0.3])
    chimney.append(cm)
    # Solar cap (wider top)
    v, f = _solid_cylinder(ch_d * 1.3, ch_h - scs(0.1), ch_h + scs(0.15), seg=14)
    v = remap_yz(v)
    cap = _static(v, f, C_CHIMNEY_TOP, "chimney solar cap")
    cap.pivot = np.array([hw * 0.6, wh, -hl * 0.3])
    chimney.append(cap)
    # Collector fins around cap (4 triangular fins)
    for fi in range(4):
        ang_f = fi * math.pi / 2
        fx = math.cos(ang_f) * ch_d * 1.4
        fz = math.sin(ang_f) * ch_d * 1.4
        fin_v = [(0, ch_h + scs(0.05), 0), (fx, ch_h + scs(0.15), fz),
                 (fx * 0.7, ch_h + scs(0.3), fz * 0.7)]
        fin = _static(fin_v, [(0, 1, 2)], (180, 100, 50), "collector fin %d" % (fi + 1))
        fin.pivot = np.array([hw * 0.6, wh, -hl * 0.3])
        chimney.append(fin)
    # Internal baffle plate
    bv, bf = _solid_cylinder(ch_d * 0.85, ch_h * 0.4, ch_h * 0.45, seg=12)
    bv = remap_yz(bv)
    baffle = _static(bv, bf, (80, 70, 60), "internal baffle")
    baffle.pivot = np.array([hw * 0.6, wh, -hl * 0.3])
    chimney.append(baffle)
    # Base collar where chimney meets roof
    cv, cf = _solid_cylinder(ch_d * 1.15, scs(-0.05), scs(0.08), seg=12)
    cv = remap_yz(cv)
    collar = _static(cv, cf, (100, 90, 80), "chimney base flashing")
    collar.pivot = np.array([hw * 0.6, wh, -hl * 0.3])
    chimney.append(collar)
    parts.append(Part("chimney", "SOLAR CHIMNEY (passive vent assist)", chimney,
                      ["height: %.1f m, diameter: %.0f mm" % (DIMS["chimney_height_m"], DIMS["chimney_d_m"] * 1000),
                       "solar collector: %.1f m2 on cap" % DIMS["chimney_collector_m2"],
                       "passive stack effect draws warm air up and out",
                       "reduces ventilation fan energy on sunny days"],
                      8, (0.5, 1.5, -0.3), C_CHIMNEY))

    # --- CONDENSATE TANK ---
    ct = []
    ct_d = scs(DIMS["condensate_tank_d_m"] / 2)
    ct_h = scs(DIMS["condensate_tank_h_m"])
    # Tank body
    v, f = _solid_cylinder(ct_d, 0, ct_h, seg=20)
    v = remap_yz(v)
    tank = _static(v, f, C_COND_TANK, "condensate tank")
    tank.pivot = np.array([hw + scs(1.5), scs(0.0), -hl + scs(2.0)])
    ct.append(tank)
    # Water level inside tank (semi-transparent blue)
    v, f = _solid_cylinder(ct_d * 0.92, scs(0.05), ct_h * 0.65, seg=18)
    v = remap_yz(v)
    water = _static(v, f, (60, 130, 180), "water level")
    water.pivot = np.array([hw + scs(1.5), scs(0.0), -hl + scs(2.0)])
    ct.append(water)
    # Tank lid
    v, f = _solid_cylinder(ct_d * 1.05, ct_h - scs(0.02), ct_h + scs(0.04), seg=16)
    v = remap_yz(v)
    lid = _static(v, f, (80, 90, 100), "tank lid")
    lid.pivot = np.array([hw + scs(1.5), scs(0.0), -hl + scs(2.0)])
    ct.append(lid)
    # Sight gauge (vertical strip on tank side)
    gv, gf = _box(hw + scs(1.5) + ct_d + scs(0.01), ct_h * 0.4, -hl + scs(2.0),
                  scs(0.02), ct_h * 0.7, scs(0.06))
    ct.append(_static(gv, gf, (100, 180, 220), "sight gauge"))
    # Overflow pipe
    ct.append(_pipe((hw + scs(1.5) + ct_d, ct_h * 0.9, -hl + scs(2.0)),
                    (hw + scs(2.5), scs(0.0), -hl + scs(2.0)),
                    scs(0.02), (100, 110, 120), seg=6))
    # Drain valves at tube low points
    for i in range(min(3, DIMS["condensate_drains"])):
        zc = scs(-5.0) + i * spacing
        ct.append(_pipe((tube_start_x + tube_l / 2, scs(-DIMS["tube_depth_m"]), zc),
                        (hw + scs(1.5), scs(0.0), -hl + scs(2.0)),
                        scs(DIMS["condensate_pipe_d_m"] / 2), C_COND_TANK, seg=6))
    parts.append(Part("condensate", "CONDENSATE MANAGEMENT", ct,
                      ["tank: %.0f L (%.0f mm x %.2f m)" % (DIMS["condensate_tank_l"], DIMS["condensate_tank_d_m"] * 1000, DIMS["condensate_tank_h_m"]),
                       "%d drain points (one per tube)" % DIMS["condensate_drains"],
                       "summer condensate: %.1f L/day per tube, %.0f L/day total" % (
                           EARTH_TUBE["condensate_summer_l_day"], EARTH_TUBE["condensate_summer_l_day"] * DIMS["tube_count"]),
                       "water can be used for garden irrigation"],
                      9, (1.0, -0.3, -0.5), C_COND_TANK))

    return parts


def build_cellar_parts():
    parts = []
    def _cd(m): return m * CELLAR_DISP
    cl = _cd(DIMS["cellar_length_m"] / 2)
    cw = _cd(DIMS["cellar_width_m"] / 2)
    ch = _cd(DIMS["cellar_height_m"])
    for sz in (-1, 1):
        wall_meshes = []
        v, f = _box(0.0, 0.0, sz * cl, cw * 2, ch, _cd(0.2))
        wall_meshes.append(_static(v, f, C_CELLAR, "wall"))
        vi, fi = _box(0.0, 0.0, sz * cl + _cd(0.01), cw * 2, ch, _cd(0.04))
        wall_meshes.append(_static(vi, fi, C_INSUL, "XPS insulation"))
        # Horizontal troweled dirt lines for natural wall texture
        dirt_col = (75, 58, 38)
        for mi in range(4):
            my = (mi - 1.5) * ch / 4
            mv, mf = _box(0.0, my, sz * cl - _cd(0.03), cw * 2, _cd(0.015), _cd(0.01))
            wall_meshes.append(_static(mv, mf, dirt_col, "troweled dirt line"))
        parts.append(Part("wall_%d" % sz, "CELLAR WALL %s" % ("N" if sz > 0 else "S"),
                          wall_meshes,
                          ["reinforced concrete %.0f mm + %.0f mm XPS insulation" % (DIMS["cellar_wall_mm"], DIMS["cellar_insulation_mm"]),
                           "U-value: %.2f W/m2.K" % (1.0 / (DIMS["cellar_wall_mm"] / 1000.0 / 1.7 + DIMS["cellar_insulation_mm"] / 1000.0 / 0.034))],
                          0 if sz > 0 else 1, (0, 0, sz * 0.5), C_CELLAR))
    for sx in (-1, 1):
        wall_meshes = []
        v, f = _box(sx * cw, 0.0, 0.0, _cd(0.2), ch, cl * 2)
        wall_meshes.append(_static(v, f, C_CELLAR, "wall"))
        vi, fi = _box(sx * cw + sx * _cd(0.01), 0.0, 0.0, _cd(0.04), ch, cl * 2)
        wall_meshes.append(_static(vi, fi, C_INSUL, "XPS insulation"))
        # Horizontal troweled dirt lines for natural wall texture
        dirt_col = (75, 58, 38)
        for mi in range(4):
            my = (mi - 1.5) * ch / 4
            mv, mf = _box(sx * cw - sx * _cd(0.03), my, 0.0, _cd(0.01), _cd(0.015), cl * 2)
            wall_meshes.append(_static(mv, mf, dirt_col, "troweled dirt line"))
        parts.append(Part("wall_%d" % sx, "CELLAR WALL %s" % ("E" if sx > 0 else "W"),
                          wall_meshes,
                          ["reinforced concrete %.0f mm + %.0f mm XPS insulation" % (DIMS["cellar_wall_mm"], DIMS["cellar_insulation_mm"])],
                          2 if sx > 0 else 3, (sx * 0.5, 0, 0), C_CELLAR))
    v, f = _box(0.0, -ch / 2, 0.0, cw * 2, _cd(0.15), cl * 2)
    floor_meshes = [_static(v, f, C_CELLAR_INT, "floor")]
    dv, df = _box(0.0, -ch / 2 + _cd(0.01), 0.0, _cd(0.15), _cd(0.02), cl * 2 - _cd(0.2))
    floor_meshes.append(_static(dv, df, C_DRAIN, "drainage channel"))
    for dz in (-0.6, -0.2, 0.2, 0.6):
        dv2, df2 = _box(0.0, -ch / 2 + _cd(0.02), cl * dz, _cd(0.08), _cd(0.01), _cd(0.08))
        floor_meshes.append(_static(dv2, df2, C_DRAIN, "drain inlet"))
    # Floor tile grid lines
    tile_col = (70, 65, 60)
    for ti in range(-3, 4):
        tv, tf = _box(ti * _cd(0.5), -ch / 2 + _cd(0.005), 0.0, _cd(0.01), _cd(0.01), cl * 2)
        floor_meshes.append(_static(tv, tf, tile_col, "floor tile line"))
        tv2, tf2 = _box(0.0, -ch / 2 + _cd(0.005), ti * _cd(0.5), cw * 2, _cd(0.01), _cd(0.01))
        floor_meshes.append(_static(tv2, tf2, tile_col, "floor tile line"))
    parts.append(Part("floor", "CELLAR FLOOR", floor_meshes,
                      ["concrete slab with 1% drainage slope to center channel",
                       "4 drain inlets along channel",
                       "connects to sump pump for condensate removal"],
                      4, (0, -0.5, 0), C_CELLAR_INT))
    v, f = _box(0.0, ch / 2, 0.0, cw * 2, _cd(0.15), cl * 2)
    parts.append(Part("ceiling", "CELLAR CEILING", [_static(v, f, C_CELLAR_INT, "ceiling")],
                      ["insulated ceiling with access hatch",
                       "vapor barrier above prevents moisture migration"],
                      5, (0, 0.5, 0), C_CELLAR_INT))
    # Storage shelves with food items
    food_colors = [C_FOOD_CARROT, C_FOOD_POTATO, C_FOOD_APPLE, C_FOOD_CABBAGE,
                   C_FOOD_GARLIC, C_FOOD_CHEESE]
    food_names = ["carrots", "potatoes", "apples", "cabbage", "garlic", "cheese"]
    for i in range(3):
        xc = (i - 1) * _cd(1.0)
        shelf_meshes = []
        v, f = _box(xc, 0.0, -cl + _cd(0.3), _cd(0.6), ch * 0.8, _cd(0.3))
        shelf_meshes.append(_static(v, f, C_HOUSE_DK, "shelf %d" % (i + 1)))
        # Shelf board dividers at each level
        for j in range(4):
            fy = ch * 0.10 + j * ch * 0.22
            sbv, sbf = _box(xc, fy - _cd(0.02), -cl + _cd(0.3), _cd(0.62), _cd(0.02), _cd(0.32))
            shelf_meshes.append(_static(sbv, sbf, (100, 80, 60), "shelf board %d-%d" % (i + 1, j + 1)))
            # Wood grain line on shelf board
            gv2, gf2 = _box(xc, fy - _cd(0.015), -cl + _cd(0.3), _cd(0.62), _cd(0.005), _cd(0.02))
            shelf_meshes.append(_static(gv2, gf2, (80, 62, 42), "shelf grain %d-%d" % (i + 1, j + 1)))
        for j in range(3):
            fy = ch * 0.15 + j * ch * 0.22
            for k in range(3):
                fz = -cl + _cd(0.4) + k * _cd(0.12)
                fc = food_colors[(i * 3 + j + k) % len(food_colors)]
                fn = food_names[(i * 3 + j + k) % len(food_names)]
                fv, ff = _box(xc + (k - 1) * _cd(0.08), fy, fz, _cd(0.1), _cd(0.08), _cd(0.1))
                shelf_meshes.append(_static(fv, ff, fc, fn))
                # Food bin rim (lighter colored top edge)
                rv2, rf2 = _box(xc + (k - 1) * _cd(0.08), fy + _cd(0.04), fz, _cd(0.11), _cd(0.01), _cd(0.11))
                rim_col = (min(255, fc[0] + 30), min(255, fc[1] + 30), min(255, fc[2] + 30))
                shelf_meshes.append(_static(rv2, rf2, rim_col, "%s rim" % fn))
        parts.append(Part("shelf_%d" % i, "STORAGE SHELF %d (with food)" % (i + 1),
                          shelf_meshes,
                          ["wood slat shelving with metal brackets for root vegetables and preserves",
                           "food items visible: colored bins represent stored produce",
                           "high humidity (%.0f%%) prevents desiccation" % CELLAR["target_humidity_pct"]],
                          6 + i, (0, 0, -0.3), C_HOUSE_DK))
        # Metal L-brackets supporting shelf (2 per shelf)
        for bi2 in range(2):
            bx2 = xc + (bi2 - 0.5) * _cd(0.4)
            # Horizontal part
            bhv, bhf = _box(bx2, ch * 0.08, -cl + _cd(0.15), _cd(0.15), _cd(0.02), _cd(0.02))
            parts[-1].meshes.append(_static(bhv, bhf, C_METAL_DK, "shelf bracket h"))
            # Vertical part
            bvv, bvf = _box(bx2, ch * 0.04, -cl + _cd(0.15), _cd(0.02), _cd(0.08), _cd(0.02))
            parts[-1].meshes.append(_static(bvv, bvf, C_METAL_DK, "shelf bracket v"))
    # Vacuum pump with pipe detail
    pd = _cd(DIMS["vacuum_pump_d_m"] / 2)
    pl = _cd(DIMS["vacuum_pump_l_m"])
    pump_meshes = []
    v, f = _solid_cylinder(pd, -pl / 2, pl / 2, seg=20)
    v = np.asarray(v, float) @ rot_x(math.pi / 2).T
    pump_meshes.append(_static(v.tolist(), f, C_PUMP, "vacuum pump body"))
    v, f = _solid_cylinder(pd * 0.7, pl / 2, pl / 2 + _cd(0.15), seg=16)
    v = np.asarray(v, float) @ rot_x(math.pi / 2).T
    pump_meshes.append(_static(v.tolist(), f, C_PUMP_DK, "pump motor"))
    v, f = _solid_cylinder(pd * 0.3, pl / 2 + _cd(0.15), pl / 2 + _cd(0.25), seg=12)
    v = np.asarray(v, float) @ rot_x(math.pi / 2).T
    pump_meshes.append(_static(v.tolist(), f, C_PUMP_DK, "exhaust port"))
    pump_meshes.append(_pipe((cw - _cd(0.5), ch / 2 - _cd(0.3), cl - _cd(0.3)),
                             (-cw + _cd(0.2), _cd(0.5), cl - _cd(0.3)),
                             _cd(DIMS["vacuum_pipe_d_m"] / 2), C_PIPE_VAC, seg=8))
    pump_pivot = np.array([cw - _cd(0.5), ch / 2 - _cd(0.3), cl - _cd(0.3)])
    for pm in pump_meshes:
        if hasattr(pm, 'pivot'):
            pm.pivot = pump_pivot
    parts.append(Part("vacuum_pump", "VACUUM PUMP",
                      pump_meshes,
                      ["flow: %.0f CFM, power: %.0f W" % (DIMS["vacuum_pump_flow_cfm"], DIMS["vacuum_pump_watts"]),
                       "runs %.0f hrs every %.0f days" % (DIMS["vacuum_cycle_hours"], DIMS["vacuum_cycle_days"]),
                       "replaces %.0f%% of cellar air with tube air" % (CELLAR["vacuum_replacement_frac"] * 100),
                       "vacuum pipe connects to earth-tube manifold"],
                      9, (0.5, 0.3, 0.5), C_PUMP))
    # Tube air inlet
    v, f = _solid_cylinder(_cd(DIMS["tube_d_m"] / 2), 0, _cd(0.5), seg=12)
    v = np.asarray(v, float) @ rot_x(math.pi / 2).T
    inlet = _static(v.tolist(), f, C_TUBE, "tube air inlet")
    inlet.pivot = np.array([-cw + _cd(0.2), _cd(0.5), cl - _cd(0.3)])
    parts.append(Part("tube_inlet", "EARTH-TUBE AIR INLET", [inlet],
                      ["cool air from earth tubes enters cellar here",
                       "%.0f mm diameter, filtered" % (DIMS["tube_d_m"] * 1000),
                       "air temp: %.1f C (summer), %.1f C (winter)" % (
                           earth_tube_outlet_temp(AMBIENT_SUMMER_C, SOIL_TEMP_SUMMER_C, EARTH_TUBE["effectiveness_summer"]),
                           earth_tube_outlet_temp(AMBIENT_WINTER_C, SOIL_TEMP_WINTER_C, EARTH_TUBE["effectiveness_winter"]))],
                      10, (-0.5, 0.2, 0.5), C_TUBE))
    # Access hatch
    v, f = _box(0.0, ch / 2 + _cd(0.1), 0.0, _cd(0.9), _cd(0.1), _cd(0.9))
    parts.append(Part("hatch", "ACCESS HATCH", [_static(v, f, C_HOUSE_DK, "hatch")],
                      ["insulated access hatch from house above",
                       "%.0f m x %.0f m, R-20 insulation" % (DIMS["cellar_door_w_m"], DIMS["cellar_door_h_m"])],
                      11, (0, 0.8, 0), C_HOUSE_DK))
    # Temperature and humidity sensors
    sensor_meshes = []
    sv, sf = _box(-cw + _cd(0.3), ch * 0.3, -cl + _cd(0.15), _cd(0.08), _cd(0.12), _cd(0.04))
    sensor_meshes.append(_static(sv, sf, C_SENSOR, "temp sensor"))
    sv2, sf2 = _box(-cw + _cd(0.3), ch * 0.3 + _cd(0.14), -cl + _cd(0.15), _cd(0.06), _cd(0.04), _cd(0.04))
    sensor_meshes.append(_static(sv2, sf2, C_SENSOR, "humidity sensor"))
    parts.append(Part("sensors", "TEMP / HUMIDITY SENSORS", sensor_meshes,
                      ["monitors cellar temperature and humidity",
                       "triggers vacuum pump when CO2/ethylene exceeds threshold",
                       "data logged for food preservation optimization"],
                      12, (-0.5, 0.3, -0.5), C_SENSOR))
    # LED lighting strip
    led_meshes = []
    for i in range(5):
        lv, lf = _box((i - 2) * _cd(0.4), ch * 0.45, cw - _cd(0.1), _cd(0.03), _cd(0.03), _cd(0.08))
        led_meshes.append(_static(lv, lf, C_LED, "LED %d" % (i + 1)))
    parts.append(Part("led", "LED LIGHTING", led_meshes,
                      ["5W LED strip lighting -- low heat, low energy",
                       "positioned on east wall for even illumination"],
                      13, (0.3, 0.4, 0.5), C_LED))
    # Wall-mounted thermometer
    thermo_meshes = []
    tpv, tpf = _box(cw - _cd(0.05), ch * 0.25, -cl + _cd(0.5), _cd(0.02), _cd(0.15), _cd(0.08))
    thermo_meshes.append(_static(tpv, tpf, (180, 180, 180), "thermometer plate"))
    tgv, tgf = _box(cw - _cd(0.04), ch * 0.22, -cl + _cd(0.5), _cd(0.01), _cd(0.1), _cd(0.02))
    thermo_meshes.append(_static(tgv, tgf, (200, 200, 210), "thermometer tube"))
    mbv, mbf = _solid_cylinder(_cd(0.015), 0, _cd(0.03), seg=8)
    mbv = remap_yz(mbv)
    bulb = _static(mbv, mbf, (220, 60, 60), "thermometer bulb")
    bulb.pivot = np.array([cw - _cd(0.04), ch * 0.17, -cl + _cd(0.5)])
    thermo_meshes.append(bulb)
    mcv, mcf = _box(cw - _cd(0.035), ch * 0.19, -cl + _cd(0.5), _cd(0.005), _cd(0.05), _cd(0.01))
    thermo_meshes.append(_static(mcv, mcf, (220, 60, 60), "mercury column"))
    parts.append(Part("thermometer", "WALL THERMOMETER", thermo_meshes,
                      ["analog thermometer for visual temperature check",
                       "mercury-free spirit thermometer design",
                       "mounted on east wall at eye level"],
                      17, (0.5, 0.2, -0.3), (180, 180, 180)))
    # Moss patches in cellar corners (damp environment)
    moss_meshes = []
    for mx_s, mz_s in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
        mv, mf = _box(mx_s * (cw - _cd(0.1)), -ch / 2 + _cd(0.02), mz_s * (cl - _cd(0.1)),
                      _cd(0.15), _cd(0.03), _cd(0.15))
        moss_meshes.append(_static(mv, mf, C_MOSS, "corner moss"))
        # Moss creeping up wall
        mwv, mwf = _box(mx_s * (cw - _cd(0.02)), _cd(0.1), mz_s * (cl - _cd(0.1)),
                        _cd(0.02), _cd(0.15), _cd(0.12))
        moss_meshes.append(_static(mwv, mwf, C_MOSS_DK, "wall moss"))
    parts.append(Part("moss", "CELLAR MOSS (natural humidity indicator)", moss_meshes,
                      ["moss growth indicates high humidity environment",
                       "natural indicator of cellar moisture levels",
                       "common in traditional root cellars"],
                      14, (-0.5, -0.3, -0.5), C_MOSS))
    # Stone floor accent strips along walls
    stone_meshes = []
    for sz in (-1, 1):
        sv, sf = _box(0.0, -ch / 2 + _cd(0.003), sz * (cl - _cd(0.1)), cw * 2 - _cd(0.2), _cd(0.01), _cd(0.08))
        stone_meshes.append(_static(sv, sf, C_STONE, "stone floor strip"))
    for sx in (-1, 1):
        sv, sf = _box(sx * (cw - _cd(0.1)), -ch / 2 + _cd(0.003), 0.0, _cd(0.08), _cd(0.01), cl * 2 - _cd(0.2))
        stone_meshes.append(_static(sv, sf, C_STONE, "stone floor strip"))
    parts.append(Part("stone_floor", "STONE FLOOR ACCENTS", stone_meshes,
                      ["stone pavers along wall edges for durability",
                       "natural stone complements concrete floor"],
                      15, (0.3, -0.4, 0.3), C_STONE))
    # Hanging herb bundles from ceiling
    herb_meshes = []
    herb_names = ["garlic bundle", "herb bunch", "dried peppers", "herb wreath"]
    for hi in range(4):
        hx = (hi - 1.5) * _cd(0.6)
        hz = cl - _cd(0.5)
        # String from ceiling
        sv, sf = _box(hx, ch * 0.3, hz, _cd(0.005), ch * 0.2, _cd(0.005))
        herb_meshes.append(_static(sv, sf, (100, 80, 60), "herb string %d" % (hi + 1)))
        # Bundle
        bv, bf = _box(hx, ch * 0.15, hz, _cd(0.06), _cd(0.1), _cd(0.06))
        herb_meshes.append(_static(bv, bf, C_HERB if hi % 2 == 0 else C_HERB_DK, herb_names[hi]))
    parts.append(Part("herbs", "HANGING HERB BUNDLES", herb_meshes,
                      ["dried herbs and garlic hung from ceiling for preservation",
                       "traditional root cellar storage method",
                       "air circulation prevents mold growth"],
                      16, (0, 0.3, -0.5), C_HERB))
    return parts


def build_tube_parts():
    parts = []
    def _td(m): return m * TUBE_DISP
    n_tubes = DIMS["tube_count"]
    tube_d = _td(DIMS["tube_d_m"])
    tube_l = _td(DIMS["tube_length_m"])
    spacing = _td(DIMS["tube_spacing_m"])
    v, f = _box(0.0, _td(-0.05), 0.0, _td(35.0), _td(0.1), _td(12.0))
    parts.append(Part("surface", "GROUND SURFACE", [_static(v, f, C_GRASS, "surface")],
                      ["grass surface at grade (Y=0)", "tubes buried at %.1f m" % DIMS["tube_depth_m"]],
                      0, (0, 0.5, 0), C_GRASS))
    # Frost line indicator
    fv, ff = _box(0.0, _td(-DIMS["frost_line_m"]), 0.0, _td(35.0), _td(0.02), _td(12.0))
    parts.append(Part("frost_line", "FROST LINE (%.1f m)" % DIMS["frost_line_m"],
                      [_static(fv, ff, C_FROST_LINE, "frost line")],
                      ["frost line depth: %.1f m -- tubes are BELOW this" % DIMS["frost_line_m"],
                       "soil above frost line freezes in winter",
                       "tubes at %.1f m are in stable thermal zone" % DIMS["tube_depth_m"]],
                      0, (0, 0.3, 0), C_FROST_LINE))
    # Water table indicator
    wv, wf = _box(0.0, _td(-DIMS["water_table_m"]), 0.0, _td(35.0), _td(0.02), _td(12.0))
    parts.append(Part("water_table", "WATER TABLE (%.1f m)" % DIMS["water_table_m"],
                      [_static(wv, wf, C_WATER_TABLE, "water table")],
                      ["water table at %.1f m -- below tube depth" % DIMS["water_table_m"],
                       "ensures no water infiltration into tubes",
                       "drainage slope 0.5% carries condensate to drains"],
                      0, (0, 0.2, 0), C_WATER_TABLE))
    # Soil layers with temperature labels
    soil_depths = [(0.5, C_DIRT, "topsoil"), (1.0, C_DIRT, "clay"), (1.5, C_DIRT_DK, "dense clay"), (2.0, C_DIRT_DK, "bedrock/compact")]
    for i, (depth, col, layer_name) in enumerate(soil_depths):
        v, f = _box(0.0, _td(-depth - 0.25), 0.0, _td(35.0), _td(0.5), _td(12.0))
        soil_meshes = [_static(v, f, col, "soil layer %d" % (i + 1))]
        # Soil texture spots (small darker patches for visual variety)
        spot_col = (max(0, col[0] - 15), max(0, col[1] - 15), max(0, col[2] - 15))
        rng = __import__('random').Random(42 + i)
        for si in range(6):
            sx = (rng.random() - 0.5) * _td(30.0)
            sz = (rng.random() - 0.5) * _td(10.0)
            sv2, sf2 = _box(sx, _td(-depth - 0.25), sz, _td(0.8), _td(0.02), _td(0.6))
            soil_meshes.append(_static(sv2, sf2, spot_col, "soil spot %d-%d" % (i + 1, si + 1)))
        soil_temp_summer = SOIL_TEMP_SUMMER_C - depth * 0.5
        soil_temp_winter = SOIL_TEMP_WINTER_C + (2.0 - depth) * 0.3
        parts.append(Part("soil_%d" % i, "SOIL LAYER %d (%s)" % (i + 1, layer_name),
                          soil_meshes,
                          ["%s at %.1f m, cond: %.1f W/m.K" % (layer_name, depth, DIMS["soil_thermal_cond_w_mk"]),
                           "temp: %.1f C (summer) / %.1f C (winter)" % (soil_temp_summer, soil_temp_winter),
                           "density: %.0f kg/m3" % DIMS["soil_density_kg_m3"]],
                          1 + i, (0, -0.3 - i * 0.1, 0), col))
    # Tubes with inlet screens and condensate drains
    for i in range(n_tubes):
        zc = _td(-4.0) + i * spacing
        tube_meshes = []
        # Main tube
        v, f = _solid_cylinder(tube_d / 2, 0, tube_l, seg=20)
        v = np.asarray(v, float) @ rot_x(math.pi / 2).T
        tm = _static(v.tolist(), f, C_TUBE, "tube %d" % (i + 1))
        tm.pivot = np.array([_td(-12.0) + tube_l / 2, _td(-DIMS["tube_depth_m"]), zc])
        tube_meshes.append(tm)
        # Corrugated ribs along tube for surface texture
        rib_col = (max(0, C_TUBE[0] - 20), max(0, C_TUBE[1] - 20), max(0, C_TUBE[2] - 20))
        for ri in range(5):
            rx = tube_l * (0.15 + ri * 0.15)
            rv, rf = _solid_cylinder(tube_d / 2 * 1.03, rx - _td(0.02), rx + _td(0.02), seg=14)
            rv = np.asarray(rv, float) @ rot_x(math.pi / 2).T
            rib = _static(rv.tolist(), rf, rib_col, "tube rib %d" % (ri + 1))
            rib.pivot = np.array([_td(-12.0) + tube_l / 2, _td(-DIMS["tube_depth_m"]), zc])
            tube_meshes.append(rib)
        # Grass tufts around inlet base
        grass_col = (45, 85, 40)
        for gi in range(3):
            ga = gi * 2 * math.pi / 3
            gx = math.cos(ga) * _td(0.3)
            gz = math.sin(ga) * _td(0.3)
            gv2, gf2 = _box(gx, _td(0.05), zc + gz, _td(0.15), _td(0.12), _td(0.15))
            tube_meshes.append(_static(gv2, gf2, grass_col, "grass tuft %d" % (gi + 1)))
        # Inlet stack
        v2, f2 = _solid_cylinder(tube_d / 2, 0, _td(DIMS["tube_inlet_height_m"] + DIMS["tube_depth_m"]), seg=12)
        v2 = remap_yz(v2)
        inlet = _static(v2, f2, C_TUBE, "inlet %d" % (i + 1))
        inlet.pivot = np.array([_td(-12.0), 0.0, zc])
        tube_meshes.append(inlet)
        # Inlet screen/filter mesh
        sv, sf2 = _solid_cylinder(tube_d / 2 * 1.1, _td(DIMS["tube_inlet_height_m"] - 0.05),
                                  _td(DIMS["tube_inlet_height_m"]), seg=12)
        sv = remap_yz(sv)
        screen = _static(sv, sf2, C_INLET_SCREEN, "inlet screen %d" % (i + 1))
        screen.pivot = np.array([_td(-12.0), 0.0, zc])
        tube_meshes.append(screen)
        # Metal grille slats across inlet screen (horizontal bars)
        for gi2 in range(3):
            gy = _td(DIMS["tube_inlet_height_m"] - 0.03 + gi2 * 0.02)
            gv2, gf2 = _box(_td(-12.0), gy, zc, tube_d * 1.1, _td(0.008), _td(0.01))
            tube_meshes.append(_static(gv2, gf2, C_METAL_DK, "inlet grille slat %d" % (gi2 + 1)))
        # Inlet rain hood
        hv, hf = _solid_cylinder(tube_d / 2 * 1.4, _td(DIMS["tube_inlet_height_m"]),
                                 _td(DIMS["tube_inlet_height_m"] + 0.15), seg=12)
        hv = remap_yz(hv)
        hood = _static(hv, hf, C_HOUSE_DK, "inlet hood %d" % (i + 1))
        hood.pivot = np.array([_td(-12.0), 0.0, zc])
        tube_meshes.append(hood)
        # Moss patch on top of rain hood
        mhv, mhf = _box(_td(-12.0), _td(DIMS["tube_inlet_height_m"] + 0.14), zc,
                        tube_d * 0.5, _td(0.02), tube_d * 0.5)
        tube_meshes.append(_static(mhv, mhf, C_MOSS, "hood moss"))
        # Stone border ring around inlet base
        for sa in range(4):
            sang = sa * math.pi / 2
            sx2 = _td(-12.0) + math.cos(sang) * _td(0.25)
            sz2 = zc + math.sin(sang) * _td(0.25)
            ssv, ssf = _box(sx2, _td(0.03), sz2, _td(0.06), _td(0.05), _td(0.06))
            tube_meshes.append(_static(ssv, ssf, C_STONE_DK, "inlet stone border"))
        # Pebble bed around inlet
        for pi2 in range(3):
            pa = pi2 * 2 * math.pi / 3 + 0.2
            px2 = _td(-12.0) + math.cos(pa) * _td(0.35)
            pz2 = zc + math.sin(pa) * _td(0.35)
            psv, psf = _box(px2, _td(0.02), pz2, _td(0.04), _td(0.03), _td(0.04))
            tube_meshes.append(_static(psv, psf, C_PEBBLE, "inlet pebble"))
        # Outlet riser
        v3, f3 = _solid_cylinder(tube_d / 2, 0, _td(DIMS["tube_outlet_height_m"] + DIMS["tube_depth_m"]), seg=12)
        v3 = remap_yz(v3)
        outlet = _static(v3, f3, C_TUBE, "outlet %d" % (i + 1))
        outlet.pivot = np.array([_td(18.0), 0.0, zc])
        tube_meshes.append(outlet)
        # Grass tufts around outlet base
        for gi in range(3):
            ga = gi * 2 * math.pi / 3 + 0.5
            gx = _td(18.0) + math.cos(ga) * _td(0.3)
            gz = zc + math.sin(ga) * _td(0.3)
            gv3, gf3 = _box(gx, _td(0.05), gz, _td(0.15), _td(0.12), _td(0.15))
            tube_meshes.append(_static(gv3, gf3, grass_col, "outlet grass tuft %d" % (gi + 1)))
        # Stone border ring around outlet base
        for sa in range(4):
            sang = sa * math.pi / 2 + 0.15
            sx2 = _td(18.0) + math.cos(sang) * _td(0.25)
            sz2 = zc + math.sin(sang) * _td(0.25)
            ssv2, ssf2 = _box(sx2, _td(0.03), sz2, _td(0.06), _td(0.05), _td(0.06))
            tube_meshes.append(_static(ssv2, ssf2, C_STONE_DK, "outlet stone border"))
        # Condensate drain at low point
        dv, df = _solid_cylinder(_td(0.04), 0, _td(0.3), seg=8)
        dv = remap_yz(dv)
        drain = _static(dv, df, C_DRAIN, "condensate drain %d" % (i + 1))
        drain.pivot = np.array([_td(-12.0) + tube_l * 0.95, _td(-DIMS["tube_depth_m"]), zc])
        tube_meshes.append(drain)
        # Tube joint rings (darker bands at tube section connections)
        joint_col = (max(0, C_TUBE[0] - 35), max(0, C_TUBE[1] - 35), max(0, C_TUBE[2] - 35))
        for ji in range(3):
            jx = tube_l * (0.25 + ji * 0.25)
            jv, jf = _solid_cylinder(tube_d / 2 * 1.06, jx - _td(0.015), jx + _td(0.015), seg=12)
            jv = np.asarray(jv, float) @ rot_x(math.pi / 2).T
            joint = _static(jv.tolist(), jf, joint_col, "tube joint %d" % (ji + 1))
            joint.pivot = np.array([_td(-12.0) + tube_l / 2, _td(-DIMS["tube_depth_m"]), zc])
            tube_meshes.append(joint)
        parts.append(Part("tube_%d" % i, "EARTH TUBE %d" % (i + 1),
                          tube_meshes,
                          ["%.0f m long, %.0f mm diameter %s" % (DIMS["tube_length_m"], DIMS["tube_d_m"] * 1000, DIMS["tube_material"]),
                           "buried at %.1f m in %s" % (DIMS["tube_depth_m"], DIMS["soil_type"]),
                           "inlet: screened + rain hood at %.1f m above grade" % DIMS["tube_inlet_height_m"],
                           "summer outlet: %.1f C (from %.0f C)" % (
                               earth_tube_outlet_temp(AMBIENT_SUMMER_C, SOIL_TEMP_SUMMER_C, EARTH_TUBE["effectiveness_summer"]),
                               AMBIENT_SUMMER_C),
                           "winter outlet: %.1f C (from %.0f C)" % (
                               earth_tube_outlet_temp(AMBIENT_WINTER_C, SOIL_TEMP_WINTER_C, EARTH_TUBE["effectiveness_winter"]),
                               AMBIENT_WINTER_C),
                           "0.5% slope to condensate drain at outlet end"],
                          5 + i, (-0.5, -0.5, 0.3), C_TUBE))
    # Manifold with branch connections
    manifold_meshes = []
    v, f = _solid_cylinder(_td(0.25), 0, _td(3.0), seg=16)
    v = np.asarray(v, float) @ rot_x(math.pi / 2).T
    manifold = _static(v.tolist(), f, C_PLENUM, "manifold")
    manifold.pivot = np.array([_td(19.5), _td(DIMS["tube_outlet_height_m"]), _td(-4.0) + (n_tubes - 1) * spacing / 2])
    manifold_meshes.append(manifold)
    # Branch connections from each tube to manifold
    for i in range(n_tubes):
        zc = _td(-4.0) + i * spacing
        bv, bf = _solid_cylinder(_td(0.12), 0, _td(0.5), seg=10)
        bv = remap_yz(bv)
        branch = _static(bv, bf, C_PLENUM, "branch %d" % (i + 1))
        branch.pivot = np.array([_td(18.0), _td(DIMS["tube_outlet_height_m"]), zc])
        manifold_meshes.append(branch)
    parts.append(Part("manifold", "OUTLET MANIFOLD", manifold_meshes,
                      ["collects cooled/warmed air from all %d tubes" % n_tubes,
                       "%d branch connections (one per tube)" % n_tubes,
                       "distributes to house plenum and cellar vacuum pump",
                       "internal mixing chamber averages tube outlet temps"],
                      5 + n_tubes, (0.5, 0.3, 0), C_PLENUM))
    return parts


# =============================================================================
# SECTION 5 -- THERMAL PHYSICS
# =============================================================================

def earth_tube_outlet_temp(ambient_c, soil_c, effectiveness):
    return ambient_c + (soil_c - ambient_c) * effectiveness

def cooling_power_kw(ambient_c, soil_c, cfm, effectiveness):
    outlet = earth_tube_outlet_temp(ambient_c, soil_c, effectiveness)
    delta_t = ambient_c - outlet
    flow_m3s = cfm * CFM_TO_M3S
    mass_flow = flow_m3s * AIR_DENSITY
    return mass_flow * AIR_SPECIFIC_HEAT * delta_t / 1000.0

def cellar_temp_update(current_c, tube_air_c, dt_h, vacuum_active=False, soil_c=None):
    _soil = soil_c if soil_c is not None else SOIL_TEMP_ANNUAL_C
    ground_cooling = (_soil - current_c) * 0.05
    air_exchange = (current_c - tube_air_c) * 0.3 if vacuum_active else 0.0
    dT = (ground_cooling + air_exchange) * dt_h / CELLAR["thermal_mass_kj_k"] * 1000.0
    return current_c + dT

def house_temp_update(current_c, tube_air_c, ambient_c, ac_active, dt_h):
    vent_flow = DIMS["vent_fan_flow_cfm"] * CFM_TO_M3S
    mass_flow = vent_flow * AIR_DENSITY
    vent_power = mass_flow * AIR_SPECIFIC_HEAT * (tube_air_c - current_c) / 1000.0
    heat_gain = (ambient_c - current_c) * 0.15
    ac_cooling = AC_MODE["cooling_capacity_w"] / 1000.0 if ac_active else 0.0
    internal_gain = 0.5
    net_kw = vent_power + heat_gain + internal_gain - ac_cooling
    thermal_mass_kwh_k = HOUSE["floor_area_m2"] * 0.015
    dT = net_kw * dt_h / thermal_mass_kwh_k
    return current_c + dT


class SystemSimulation:
    def __init__(self):
        self.season = "summer"
        self.day = 1
        self.hour = 6.0
        self.ambient_c = AMBIENT_SUMMER_C
        self.soil_c = SOIL_TEMP_SUMMER_C
        self.tube_outlet_c = AMBIENT_SUMMER_C
        self.cellar_temp_c = CELLAR["target_temp_c"]
        self.house_temp_c = 24.0
        self.vacuum_active = False
        self.vacuum_timer = 0.0
        self.vacuum_next = DIMS["vacuum_cycle_days"] * 24.0
        self.ac_active = False
        self.vent_fan_on = True
        self.mode = "EARTH-TUBE COOLING"
        self.total_hours = 0.0
        self.vacuum_kwh = 0.0
        self.vent_fan_kwh = 0.0
        self.ac_kwh = 0.0
        self.cooling_kwh_thermal = 0.0
        self.condensate_l = 0.0
        self.air_replacements = 0

    @property
    def ambient(self):
        if self.season == "summer": base, swing = AMBIENT_SUMMER_C, 8.0
        elif self.season == "winter": base, swing = AMBIENT_WINTER_C, 5.0
        else: base, swing = AMBIENT_SPRING_C, 6.0
        diurnal = swing * math.sin((self.hour - 6.0) / 12.0 * math.pi)
        return base + diurnal if 6 <= self.hour <= 18 else base - abs(diurnal) * 0.5

    @property
    def soil(self):
        return {"summer": SOIL_TEMP_SUMMER_C, "winter": SOIL_TEMP_WINTER_C}.get(self.season, SOIL_TEMP_ANNUAL_C)

    @property
    def effectiveness(self):
        return {"summer": EARTH_TUBE["effectiveness_summer"],
                "winter": EARTH_TUBE["effectiveness_winter"]}.get(self.season,
                (EARTH_TUBE["effectiveness_summer"] + EARTH_TUBE["effectiveness_winter"]) / 2)

    def update(self, dt_real, time_warp=60.0):
        dt_h = dt_real * time_warp / 3600.0
        self.total_hours += dt_h
        self.hour += dt_h
        if self.hour >= 24.0:
            self.hour -= 24.0
            self.day += 1
        self.ambient_c = self.ambient
        self.soil_c = self.soil
        eff = self.effectiveness
        self.tube_outlet_c = earth_tube_outlet_temp(self.ambient_c, self.soil_c, eff)
        self.vacuum_next -= dt_h
        if self.vacuum_next <= 0 and not self.vacuum_active:
            self.vacuum_active = True
            self.vacuum_timer = DIMS["vacuum_cycle_hours"]
        if self.vacuum_active:
            self.vacuum_timer -= dt_h
            self.vacuum_kwh += DIMS["vacuum_pump_watts"] * dt_h / 1000.0
            if self.vacuum_timer <= 0:
                self.vacuum_active = False
                self.vacuum_next = DIMS["vacuum_cycle_days"] * 24.0
                self.air_replacements += 1
        self.cellar_temp_c = clamp(cellar_temp_update(self.cellar_temp_c, self.tube_outlet_c, dt_h, self.vacuum_active, self.soil_c), 4.0, 20.0)
        self.ac_active = (self.season == "summer" and self.ambient_c > AC_MODE["activation_temp_c"] and self.house_temp_c > VENT["target_temp_summer_c"])
        if self.ac_active:
            self.ac_kwh += AC_MODE["power_consumption_w"] * dt_h / 1000.0
        self.house_temp_c = house_temp_update(self.house_temp_c, self.tube_outlet_c, self.ambient_c, self.ac_active, dt_h)
        if self.vent_fan_on:
            self.vent_fan_kwh += DIMS["vent_fan_watts"] * dt_h / 1000.0
        cool_kw = cooling_power_kw(self.ambient_c, self.soil_c, DIMS["vent_fan_flow_cfm"], eff)
        if self.season == "summer":
            self.cooling_kwh_thermal += cool_kw * dt_h
        elif self.season == "winter":
            self.cooling_kwh_thermal += abs(cool_kw) * dt_h
        if self.season == "summer":
            self.condensate_l += EARTH_TUBE["condensate_summer_l_day"] * DIMS["tube_count"] * dt_h / 24.0
        if self.vacuum_active:
            self.mode = "VACUUM CYCLE (cellar air replacement)"
        elif self.ac_active:
            self.mode = "EARTH-TUBE + AC MODE (summer)"
        elif self.season == "summer":
            self.mode = "EARTH-TUBE COOLING (passive)"
        elif self.season == "winter":
            self.mode = "EARTH-TUBE HEATING (passive)"
        else:
            self.mode = "EARTH-TUBE VENTILATION (shoulder)"

    def set_season(self, season):
        self.season = season
        self.ambient_c = {"summer": AMBIENT_SUMMER_C, "winter": AMBIENT_WINTER_C}.get(season, AMBIENT_SPRING_C)
        self.soil_c = {"summer": SOIL_TEMP_SUMMER_C, "winter": SOIL_TEMP_WINTER_C}.get(season, SOIL_TEMP_ANNUAL_C)


# =============================================================================
# SECTION 6 -- SAVINGS CALCULATION
# =============================================================================

def calculate_savings():
    vacuum_kwh_year = DIMS["vacuum_pump_watts"] * DIMS["vacuum_cycle_hours"] * 365.0 / DIMS["vacuum_cycle_days"] / 1000.0
    vent_fan_kwh_year = DIMS["vent_fan_watts"] * 24.0 * 365.0 / 1000.0
    ac_kwh_year = AC_MODE["power_consumption_w"] * 4.0 * 60.0 / 1000.0
    system_kwh_year = vacuum_kwh_year + vent_fan_kwh_year + ac_kwh_year
    system_cost_year = system_kwh_year * FINANCE["electricity_price_kwh"]
    system_total_year = system_cost_year + FINANCE["maintenance_per_year"]
    trad_ac_kwh_year = FINANCE["traditional_ac_kwh_year"]
    trad_fridge_kwh_year = FINANCE["traditional_fridge_kwh_year"]
    trad_total_kwh_year = trad_ac_kwh_year + trad_fridge_kwh_year
    trad_cost_year = trad_total_kwh_year * FINANCE["electricity_price_kwh"]
    trad_total_year = trad_cost_year + FINANCE["traditional_maintenance_year"]
    energy_savings_kwh = trad_total_kwh_year - system_kwh_year
    energy_savings_pct = (energy_savings_kwh / trad_total_kwh_year) * 100.0
    # Food waste reduction: cellar preserves food longer than fridge
    food_waste_savings_year = FINANCE["avg_household_food_spent_year"] * (
        FINANCE["food_waste_pct_fridge"] - FINANCE["food_waste_pct_cellar"]) / 100.0
    # Health cost reduction from continuous fresh filtered air
    health_savings_year = HEALTH["health_cost_savings_year"]
    # Water recovery from condensate (summer irrigation)
    water_savings_year = FINANCE["water_recovery_value_year"]
    # Solar chimney passive vent assist reduces fan runtime
    solar_chimney_savings_year = FINANCE["solar_chimney_savings_year"]
    # Total annual savings (energy + food + health + water + solar)
    annual_savings_energy = trad_total_year - system_total_year
    annual_savings_total = (annual_savings_energy + food_waste_savings_year +
                            health_savings_year + water_savings_year +
                            solar_chimney_savings_year)
    # Lifecycle
    system_lifecycle = (FINANCE["earth_tube_system_cost"] + system_total_year * FINANCE["system_lifespan_years"] +
                        800.0 * (FINANCE["system_lifespan_years"] / 15))
    trad_lifecycle = (FINANCE["traditional_ac_cost"] + FINANCE["traditional_fridge_cost"] +
                      trad_total_year * FINANCE["system_lifespan_years"] +
                      FINANCE["traditional_ac_cost"] * (FINANCE["system_lifespan_years"] / FINANCE["ac_lifespan_years"] - 1) +
                      FINANCE["traditional_fridge_cost"] * (FINANCE["system_lifespan_years"] / FINANCE["fridge_lifespan_years"] - 1))
    lifecycle_energy_savings = trad_lifecycle - system_lifecycle
    lifecycle_total_savings = lifecycle_energy_savings + annual_savings_total * FINANCE["system_lifespan_years"]
    co2_savings_year = energy_savings_kwh * 0.42
    # Food waste CO2: wasted food has embedded carbon (~2.5 kg CO2 per kg food wasted)
    # Average household wastes ~120 kg food/year via fridge spoilage; cellar reduces by ~73%
    food_co2_savings_year = 120.0 * (FINANCE["food_waste_pct_fridge"] - FINANCE["food_waste_pct_cellar"]) / 100.0 * 2.5
    co2_savings_total_year = co2_savings_year + food_co2_savings_year
    return {
        "system_kwh_year": system_kwh_year, "system_cost_year": system_cost_year,
        "system_total_year": system_total_year, "vacuum_kwh_year": vacuum_kwh_year,
        "vent_fan_kwh_year": vent_fan_kwh_year, "ac_kwh_year": ac_kwh_year,
        "trad_ac_kwh_year": trad_ac_kwh_year, "trad_fridge_kwh_year": trad_fridge_kwh_year,
        "trad_total_kwh_year": trad_total_kwh_year, "trad_cost_year": trad_cost_year,
        "trad_total_year": trad_total_year,
        "annual_savings_energy": annual_savings_energy,
        "annual_savings_food": food_waste_savings_year,
        "annual_savings_health": health_savings_year,
        "annual_savings_water": water_savings_year,
        "annual_savings_solar": solar_chimney_savings_year,
        "annual_savings": annual_savings_total,
        "energy_savings_kwh": energy_savings_kwh, "energy_savings_pct": energy_savings_pct,
        "system_lifecycle": system_lifecycle, "trad_lifecycle": trad_lifecycle,
        "lifecycle_energy_savings": lifecycle_energy_savings,
        "lifecycle_savings": lifecycle_total_savings,
        "co2_savings_year": co2_savings_year,
        "food_co2_savings_year": food_co2_savings_year,
        "co2_savings_total_year": co2_savings_total_year,
        "food_waste_pct_fridge": FINANCE["food_waste_pct_fridge"],
        "food_waste_pct_cellar": FINANCE["food_waste_pct_cellar"],
    }


# =============================================================================
# SECTION 7 -- HUD / UI HELPERS
# =============================================================================

def vgradient(surf, top, bot):
    h, w = surf.get_height(), surf.get_width()
    for y in range(h):
        t = y / max(1, h)
        col = (int(top[0]+(bot[0]-top[0])*t), int(top[1]+(bot[1]-top[1])*t), int(top[2]+(bot[2]-top[2])*t))
        pygame.draw.line(surf, col, (0, y), (w, y))

def bar(surf, font, x, y, w, h, frac, color, label, valtext, lo=None, hi=None):
    pygame.draw.rect(surf, C_PANEL_HI, (x, y, w, h), border_radius=4)
    frac = clamp(frac)
    fw = int(w * frac)
    if fw > 0:
        pygame.draw.rect(surf, color, (x, y, fw, h), border_radius=4)
        # Inner highlight for 3D effect
        hl_col = (min(255, color[0] + 30), min(255, color[1] + 30), min(255, color[2] + 30))
        pygame.draw.rect(surf, hl_col, (x + 1, y + 1, max(0, fw - 2), 1), border_radius=2)
    surf.blit(font.render(label, True, C_TEXT_DIM), (x, y - 16))
    img = font.render(valtext, True, C_TEXT)
    surf.blit(img, (x + w - img.get_width(), y - 16))

def panel(surf, x, y, w, h, alpha=210):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill((C_PANEL[0], C_PANEL[1], C_PANEL[2], alpha))
    surf.blit(s, (x, y))
    pygame.draw.rect(surf, C_PANEL_HI, (x, y, w, h), 1, border_radius=6)
    hl = pygame.Surface((w - 4, 1), pygame.SRCALPHA)
    hl.fill((C_PANEL_HI[0] + 25, C_PANEL_HI[1] + 25, C_PANEL_HI[2] + 25, 100))
    surf.blit(hl, (x + 2, y + 1))

def wrap_text(font, text, maxpx):
    out, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if font.size(trial)[0] <= maxpx: cur = trial
        else:
            if cur: out.append(cur)
            cur = word
    if cur: out.append(cur)
    return out or [""]

def _label(surf, font, text, pos, accent=False):
    col = (255, 210, 120) if accent else C_TEXT
    dot = (255, 210, 120) if accent else C_ACCENT
    img = font.render(text, True, col)
    x, y = int(pos[0]) + 6, int(pos[1]) - 6
    bw, bh = img.get_width() + 10, img.get_height() + 5
    bg = pygame.Surface((bw, bh), pygame.SRCALPHA)
    bg.fill((10, 14, 20, 200))
    pygame.draw.rect(bg, (60, 80, 100, 180), (0, 0, bw, bh), 1, border_radius=3)
    surf.blit(bg, (x - 5, y - 2))
    pygame.draw.circle(surf, dot, (int(pos[0]), int(pos[1])), 3)
    pygame.draw.circle(surf, (10, 14, 20), (int(pos[0]), int(pos[1])), 3, 1)
    surf.blit(img, (x, y))


# =============================================================================
# SECTION 8 -- 3D RENDERER
# =============================================================================

class SystemRenderer:
    def __init__(self, parts_builder, home_az=0.62, home_el=0.42, home_dist=2.5):
        self.parts_builder = parts_builder
        self.parts = parts_builder()
        self._home = (home_az, home_el, home_dist)
        self.az, self.el, self.dist = home_az, home_el, home_dist
        self.pan = np.array([0.0, 0.0])
        self.light = np.array([0.4, 0.7, 1.0])
        self.light = self.light / np.linalg.norm(self.light)
        self.view = "full"
        self.section = False
        self.explode_amt = 0.0
        self.assembled = len(self.parts)
        self.hovered = None
        self.selected = None
        self.pop = np.zeros(len(self.parts))
        self.hover_spread = 0.0

    def reset_view(self):
        self.az, self.el, self.dist = self._home
        self.pan = np.array([0.0, 0.0])

    def zoom_at(self, factor, mouse_pos=None, rect=None):
        old = self.dist
        self.dist = max(0.35, min(11.0, self.dist * factor))
        if old <= 1e-6 or mouse_pos is None or rect is None: return
        if not rect.collidepoint(mouse_pos): return
        anchor = np.array([mouse_pos[0] - (rect.x + rect.w / 2.0), mouse_pos[1] - (rect.y + rect.h / 2.0)], dtype=float)
        self.pan = anchor - (anchor - self.pan) * (old / self.dist)

    def orbit(self, dx, dy, fine=False):
        sens = 0.004 if fine else 0.009
        self.az += dx * sens; self.el += dy * sens
        self.el = max(-1.55, min(1.55, self.el))

    def pan_by(self, dx, dy, fine=False):
        sens = 0.45 if fine else 1.0
        self.pan += np.array([dx * sens, dy * sens])

    def set_view(self, mode):
        self.view = mode
        if mode == "assembly" and self.assembled >= len(self.parts): self.assembled = 0
        self.selected = None

    def toggle_section(self): self.section = not self.section
    def assembly_next(self): self.assembled = min(len(self.parts), self.assembled + 1)
    def assembly_prev(self): self.assembled = max(0, self.assembled - 1)
    def assembly_all(self): self.assembled = len(self.parts)
    def assembly_clear(self): self.assembled = 0

    def active_part(self):
        i = self.selected if self.selected is not None else self.hovered
        return self.parts[i] if i is not None else None

    def placing_part(self):
        for p in self.parts:
            if p.order == self.assembled: return p
        return None

    def tick(self, dt):
        if self.view != "assembly":
            target = 1.0 if self.view == "exploded" else 0.0
            self.explode_amt += (target - self.explode_amt) * min(1.0, dt * 4)
        hi = self.selected if self.selected is not None else self.hovered
        sp_target = 0.30 if (hi is not None and self.view == "full") else 0.0
        self.hover_spread += (sp_target - self.hover_spread) * min(1.0, dt * 5)
        for i in range(len(self.parts)):
            tp = 1.0 if i == hi else 0.0
            self.pop[i] += (tp - self.pop[i]) * min(1.0, dt * 8)

    def _layout(self, pi, vw, eamt):
        part = self.parts[pi]
        if vw == "assembly":
            if part.order < self.assembled: return part.explode * 0.0, 1.0, "normal"
            if part.order == self.assembled: return part.explode * 0.55, 1.0, "active"
            return part.explode * 1.0, 0.30, "pending"
        return part.explode * eamt, 1.0, "normal"

    def _section_cut(self, wv, face):
        c = wv[list(face)].mean(axis=0)
        return c[0] > 0.004

    def render(self, surf, rect, angles, mouse_pos=None, show_labels=True,
               label_font=None, interactive=False):
        clip = surf.get_clip()
        surf.set_clip(rect)
        cx = rect.x + rect.w / 2.0 + self.pan[0]
        cy = rect.y + rect.h / 2.0 + self.pan[1]
        focal = min(rect.w, rect.h) * 1.12
        Rcam = rot_x(self.el) @ rot_y(self.az)
        default_ang = angles.get("default", 0.0)
        vw = self.view
        eamt = self.explode_amt
        if self.view == "full": eamt += self.hover_spread
        section = self.section and vw in ("full", "exploded")
        hi = self.selected if self.selected is not None else self.hovered
        polys, labels, leaders, screeninfo = [], [], [], []
        shadows = []
        lx, ly, lz = float(self.light[0]), float(self.light[1]), float(self.light[2])
        # Secondary fill light from opposite direction
        lx2, ly2, lz2 = -lx * 0.3, ly * 0.8, -lz * 0.3
        ln2 = (lx2*lx2 + ly2*ly2 + lz2*lz2)**0.5 or 1.0
        lx2, ly2, lz2 = lx2/ln2, ly2/ln2, lz2/ln2
        # Depth fog parameters
        fog_near = self.dist + 1.0
        fog_far = self.dist + 12.0
        fog_col = np.array(BG_TOP, dtype=float)
        for pi, part in enumerate(self.parts):
            base_off, dim, tag = self._layout(pi, vw, eamt)
            pop = self.pop[pi]
            off = base_off + part.popdir * (pop * 0.16)
            highlight = (pi == hi)
            allcam = []
            for m in part.meshes:
                wv = m.world_verts(angles.get(m.group, default_ang)) + off
                cam = wv @ Rcam.T
                cam[:, 2] += self.dist
                allcam.append(cam)
                caml = cam.tolist()
                col = m.color
                if dim < 0.99: col = (int(col[0]*dim), int(col[1]*dim), int(col[2]*dim))
                if highlight: col = _mix(col, (255, 255, 255), 0.28)
                cr, cg, cb = col
                outline, ow = (C_ACCENT, 2) if highlight else ((255, 210, 120), 2) if tag == "active" else (None, 0)
                sxl, syl, dzl = [], [], []
                for vx2, vy2, vz2 in caml:
                    dzl.append(vz2)
                    if vz2 > 0.05:
                        sxl.append(cx + focal * vx2 / vz2)
                        syl.append(cy - focal * vy2 / vz2)
                    else:
                        sxl.append(0.0); syl.append(0.0)
                if show_labels and label_font and m.name and tag != "pending" and (vw != "full" or highlight or pi <= 9):
                    mcen = cam.mean(axis=0)
                    if mcen[2] > 0.05:
                        labels.append((mcen[2], (cx + focal * mcen[0] / mcen[2], cy - focal * mcen[1] / mcen[2]), m.name, "detail"))
                for face in m.faces:
                    if section and self._section_cut(wv, face): continue
                    clipped = False
                    for i in face:
                        if dzl[i] <= 0.05: clipped = True; break
                    if clipped: continue
                    ax, ay, az = caml[face[0]]; bx, by, bz = caml[face[1]]; fx, fy, fz = caml[face[2]]
                    ux, uy, uz = bx-ax, by-ay, bz-az; wx, wy, wz = fx-ax, fy-ay, fz-az
                    nx, ny, nz = uy*wz-uz*wy, uz*wx-ux*wz, ux*wy-uy*wx
                    inv = 1.0 / ((nx*nx+ny*ny+nz*nz)**0.5 or 1.0)
                    nx *= inv; ny *= inv; nz *= inv
                    # Early backface cull: skip faces pointing away from camera
                    # (camera at origin looking +z, so back-facing normals have nz > 0)
                    if nz > 0.02 and not outline: continue
                    # Flip normal to face camera for consistent lighting
                    if nz > 0: nx, ny, nz = -nx, -ny, -nz
                    # Primary diffuse light
                    d = nx*lx + ny*ly + nz*lz
                    diffuse = max(0.0, d)
                    # Secondary fill light
                    d2 = nx*lx2 + ny*ly2 + nz*lz2
                    fill = max(0.0, d2) * 0.25
                    # Rim lighting (back light for edge definition)
                    rim = max(0.0, 1.0 - abs(nz)) * 0.12
                    # Specular highlight (Blinn-Phong half-vector)
                    if diffuse > 0:
                        hx, hy, hz = lx, ly + 1.0, lz
                        hn = (hx*hx + hy*hy + hz*hz)**0.5 or 1.0
                        spec_dot = max(0.0, (nx*hx + ny*hy + nz*hz) / hn)
                        specular = spec_dot ** 16 * 0.20
                    else:
                        specular = 0.0
                    # Ambient
                    ambient = 0.32
                    shade = ambient + 0.50 * diffuse + fill + rim + specular
                    shade = min(1.22, shade)
                    # Depth fog
                    face_depth = sum(dzl[i] for i in face) / len(face)
                    fog_t = max(0.0, min(1.0, (face_depth - fog_near) / max(0.1, fog_far - fog_near)))
                    fog_t *= 0.45
                    fc_r = int(cr * shade * (1 - fog_t) + fog_col[0] * fog_t)
                    fc_g = int(cg * shade * (1 - fog_t) + fog_col[1] * fog_t)
                    fc_b = int(cb * shade * (1 - fog_t) + fog_col[2] * fog_t)
                    fc = (max(0, min(255, fc_r)), max(0, min(255, fc_g)), max(0, min(255, fc_b)))
                    ds = sum(dzl[i] for i in face)
                    pts = [(sxl[i], syl[i]) for i in face]
                    # Skip edge drawing for small/decorative meshes to save time
                    edge_col = None
                    polys.append((ds / len(face), pts, fc, outline, ow, edge_col, len(face)))
            if not allcam: continue
            cam_all = np.vstack(allcam)
            cen = cam_all.mean(axis=0)
            if cen[2] > 0.05:
                safez = np.where(cam_all[:, 2] <= 0.05, 1e9, cam_all[:, 2])
                scx = cx + focal * cam_all[:, 0] / safez
                scy = cy - focal * cam_all[:, 1] / safez
                pcx = cx + focal * cen[0] / cen[2]
                pcy = cy - focal * cen[1] / cen[2]
                rad = float(np.max(np.hypot(scx - pcx, scy - pcy))) * 0.55 + 6
                screeninfo.append((pi, pcx, pcy, rad, cen[2], tag))
                if show_labels and label_font and tag != "pending":
                    labels.append((cen[2], (pcx, pcy), part.name, tag))
                if tag == "active":
                    hc = cen - (off @ Rcam.T)
                    if hc[2] > 0.05:
                        leaders.append(((pcx, pcy), (cx + focal * hc[0] / hc[2], cy - focal * hc[1] / hc[2])))
        # Draw ground contact shadows (fake but effective)
        for pi_s, pcx_s, pcy_s, rad_s, depth_s, tag_s in screeninfo:
            if tag_s == "pending": continue
            if depth_s > 0.5 and rad_s > 5:
                sy_s = pcy_s + rad_s * 0.35
                rx_s = rad_s * 0.75
                ry_s = rad_s * 0.22
                try:
                    ss = pygame.Surface((int(rx_s * 2 + 6), int(ry_s * 2 + 6)), pygame.SRCALPHA)
                    pygame.draw.ellipse(ss, (0, 0, 0, 55), (3, 3, int(rx_s * 2), int(ry_s * 2)))
                    surf.blit(ss, (int(pcx_s - rx_s), int(sy_s - ry_s)))
                except Exception: pass
        polys.sort(key=lambda t: t[0], reverse=True)
        for _, pts, fc, outline, ow, edge_col, npts in polys:
            if len(pts) >= 3:
                try:
                    ipts = [(int(p[0]), int(p[1])) for p in pts]
                    pygame.draw.polygon(surf, fc, ipts)
                    if outline is not None:
                        pygame.draw.polygon(surf, outline, ipts, ow)
                        try: pygame.gfxdraw.aapolygon(surf, ipts, outline)
                        except Exception: pass
                    elif edge_col is not None:
                        try: pygame.gfxdraw.aapolygon(surf, ipts, edge_col)
                        except Exception: pygame.draw.polygon(surf, edge_col, ipts, 1)
                except Exception: pass
        for a, b in leaders:
            pygame.draw.line(surf, (255, 210, 120), a, b, 1)
            pygame.draw.circle(surf, (255, 210, 120), (int(b[0]), int(b[1])), 5, 1)
        if show_labels and label_font:
            labels.sort(key=lambda t: t[0])
            used = []
            for _, (lxx, lyy), text, tag in labels:
                ly2 = lyy
                for uy in used:
                    if abs(ly2 - uy) < 16: ly2 = uy + 16
                used.append(ly2)
                _label(surf, label_font, text, (lxx, ly2), accent=(tag == "active" or tag == "detail"))
        if interactive and mouse_pos is not None:
            mxp, myp = mouse_pos
            best, bestd = None, 1e18
            for pi, pcx, pcy, rad, depth, tag in screeninfo:
                if tag == "pending": continue
                if math.hypot(mxp - pcx, myp - pcy) <= rad and depth < bestd:
                    bestd, best = depth, pi
            self.hovered = best
        surf.set_clip(clip)


# =============================================================================
# SECTION 9 -- INFORMATION SPECIFICATION
# =============================================================================

def build_info_sections():
    sv = calculate_savings()
    return [
        ("THE SYSTEM", [
            "FreeCellarHVAC -- geothermal earth-tube HVAC system",
            "for a house with two distinct thermal zones:",
            "",
            "1. FREE CELLAR: underground cold storage cooled passively",
            "   by earth-tube heat exchangers. Vacuum pump replaces air",
            "   every 4 days using ONLY earth-cooled tube air.",
            "   No compressor needed -- it's passive.",
            "",
            "2. HOUSE VENTILATION: whole-house fresh-air exchange through",
            "   the same earth-tube network. MERV-13 filtration for health.",
            "",
            "3. AC MODE (summer only): small refrigerant loop activates",
            "   ONLY when earth-tube cooling can't keep up.",
        ]),
        ("EARTH-TUBE HEAT EXCHANGERS", [
            "%d parallel HDPE tubes, %.0f m each, buried %.1f m deep." % (DIMS["tube_count"], DIMS["tube_length_m"], DIMS["tube_depth_m"]),
            "Tube: %.0f mm, spacing: %.1f m. Total: %.0f m." % (DIMS["tube_d_m"]*1000, DIMS["tube_spacing_m"], DIMS["tube_count"]*DIMS["tube_length_m"]),
            "",
            "Soil temp at %.1f m:" % DIMS["tube_depth_m"],
            "  Summer: %.0f C -> %.1f C outlet (from %.0f C ambient)" % (SOIL_TEMP_SUMMER_C, earth_tube_outlet_temp(AMBIENT_SUMMER_C, SOIL_TEMP_SUMMER_C, EARTH_TUBE["effectiveness_summer"]), AMBIENT_SUMMER_C),
            "  Winter: %.0f C -> %.1f C outlet (from %.0f C ambient)" % (SOIL_TEMP_WINTER_C, earth_tube_outlet_temp(AMBIENT_WINTER_C, SOIL_TEMP_WINTER_C, EARTH_TUBE["effectiveness_winter"]), AMBIENT_WINTER_C),
            "",
            "Effectiveness: %.0f%% (summer), %.0f%% (winter)." % (EARTH_TUBE["effectiveness_summer"]*100, EARTH_TUBE["effectiveness_winter"]*100),
            "Frost line: %.1f m. Earth is a massive thermal battery." % DIMS["frost_line_m"],
        ]),
        ("FREE CELLAR (passive cold storage)", [
            "%.0f m x %.0f m x %.0f m = %.1f m3, floor %.1f m below grade." % (DIMS["cellar_length_m"], DIMS["cellar_width_m"], DIMS["cellar_height_m"], DIMS["cellar_volume_m3"], DIMS["cellar_depth_m"]),
            "Walls: %.0f mm concrete + %.0f mm XPS." % (DIMS["cellar_wall_mm"], DIMS["cellar_insulation_mm"]),
            "Target: %.0f C, %.0f%% RH." % (CELLAR["target_temp_c"], CELLAR["target_humidity_pct"]),
            "",
            "VACUUM PUMP: %.0f CFM, %.0f W" % (DIMS["vacuum_pump_flow_cfm"], DIMS["vacuum_pump_watts"]),
            "  Runs %.0f hrs every %.0f days, replaces %.0f%% of air." % (DIMS["vacuum_cycle_hours"], DIMS["vacuum_cycle_days"], CELLAR["vacuum_replacement_frac"]*100),
            "  Annual: %.1f kWh ($%.2f). Draws ONLY tube air." % (sv["vacuum_kwh_year"], sv["vacuum_kwh_year"]*FINANCE["electricity_price_kwh"]),
            "",
            "The cellar is NOT a refrigerator. Zero compressor energy.",
        ]),
        ("HOUSE VENTILATION (health + comfort)", [
            "Fresh-air ventilation at %.1f ACH (ASHRAE 62.2)." % HOUSE["air_changes_hr"],
            "Fan: %.0f CFM, %.0f W. Annual: %.1f kWh ($%.2f)." % (DIMS["vent_fan_flow_cfm"], DIMS["vent_fan_watts"], sv["vent_fan_kwh_year"], sv["vent_fan_kwh_year"]*FINANCE["electricity_price_kwh"]),
            "MERV-13 filtration: pollen, dust, bacteria, mold spores.",
            "",
            "HEALTH BENEFITS vs sealed house:",
            "  CO2: -%.0f ppm (cognitive function)" % HEALTH["co2_reduction_ppm"],
            "  Particulates: -%.0f%%" % HEALTH["particulate_reduction_pct"],
            "  VOCs: -%.0f%% (fresh air dilution)" % HEALTH["volatile_organic_reduction_pct"],
            "  Pathogens: -%.0f%%" % HEALTH["pathogen_reduction_pct"],
        ]),
        ("AC MODE (summer supplementary)", [
            "Small refrigerant loop for HOUSE living space ONLY.",
            "Activates above %.0f C outdoor AND house > %.0f C." % (AC_MODE["activation_temp_c"], VENT["target_temp_summer_c"]),
            "Capacity: %.0f W (%.0f BTU/hr). Power: %.0f W. SEER %.0f." % (AC_MODE["cooling_capacity_w"], AC_MODE["cooling_capacity_w"]*3.412, AC_MODE["power_consumption_w"], AC_MODE["seer"]),
            "Annual: %.1f kWh ($%.2f, ~60 summer days)." % (sv["ac_kwh_year"], sv["ac_kwh_year"]*FINANCE["electricity_price_kwh"]),
            "",
            "NOT used in cellar mode. Cellar is always passive.",
        ]),
        ("GLOBAL SAVINGS", [
            "THIS SYSTEM (annual energy):",
            "  Vacuum: %.1f kWh ($%.2f)" % (sv["vacuum_kwh_year"], sv["vacuum_kwh_year"]*FINANCE["electricity_price_kwh"]),
            "  Vent fan: %.1f kWh ($%.2f)" % (sv["vent_fan_kwh_year"], sv["vent_fan_kwh_year"]*FINANCE["electricity_price_kwh"]),
            "  AC: %.1f kWh ($%.2f)" % (sv["ac_kwh_year"], sv["ac_kwh_year"]*FINANCE["electricity_price_kwh"]),
            "  Maintenance: $%.0f" % FINANCE["maintenance_per_year"],
            "  TOTAL: %.1f kWh, $%.2f/year" % (sv["system_kwh_year"], sv["system_total_year"]),
            "",
            "TRADITIONAL (annual energy):",
            "  Central AC: %.0f kWh ($%.2f)" % (sv["trad_ac_kwh_year"], sv["trad_ac_kwh_year"]*FINANCE["electricity_price_kwh"]),
            "  Refrigerator: %.0f kWh ($%.2f)" % (sv["trad_fridge_kwh_year"], sv["trad_fridge_kwh_year"]*FINANCE["electricity_price_kwh"]),
            "  Maintenance: $%.0f/year" % FINANCE["traditional_maintenance_year"],
            "  TOTAL: %.0f kWh, $%.2f/year" % (sv["trad_total_kwh_year"], sv["trad_total_year"]),
            "",
            "ENERGY SAVINGS: %.0f kWh (%.0f%%), $%.0f/year" % (sv["energy_savings_kwh"], sv["energy_savings_pct"], sv["annual_savings_energy"]),
            "",
            "ADDITIONAL SAVINGS:",
            "  Food waste reduction: $%.0f/yr (%.0f%% -> %.0f%% waste)" % (sv["annual_savings_food"], sv["food_waste_pct_fridge"], sv["food_waste_pct_cellar"]),
            "  Health (fresh air): $%.0f/yr (-%.0f sick days)" % (sv["annual_savings_health"], HEALTH["sick_days_reduced_year"]),
            "  Water recovery: $%.0f/yr (condensate irrigation)" % sv["annual_savings_water"],
            "  Solar chimney: $%.0f/yr (passive vent assist)" % sv["annual_savings_solar"],
            "",
            "TOTAL ANNUAL SAVINGS: $%.0f" % sv["annual_savings"],
            "30-YEAR LIFECYCLE SAVINGS: $%.0f" % sv["lifecycle_savings"],
            "",
            "CO2 SAVINGS:",
            "  Energy: %.0f kg/year (%.1f t/year)" % (sv["co2_savings_year"], sv["co2_savings_year"]/1000.0),
            "  Food waste: %.0f kg/year (%.1f t/year)" % (sv["food_co2_savings_year"], sv["food_co2_savings_year"]/1000.0),
            "  TOTAL: %.0f kg/year (%.1f t/year) = %.0f t over 30 years" % (sv["co2_savings_total_year"], sv["co2_savings_total_year"]/1000.0, sv["co2_savings_total_year"]/1000.0*30),
        ]),
        ("CONTROLS", [
            "TAB  cycle SYSTEM / CELLAR / TUBES / SAVINGS / VENT / FOOD modes",
            "mouse drag  orbit    wheel  zoom    right-drag  pan",
            "E  explode    X  cross-section    L  labels    R  reset view",
            "[ ]  step assembly    A  assemble all    C  clear",
            "S  cycle season (summer/winter/spring)",
            "F11  fullscreen    window is resizable",
            "W  toggle air flow arrows    O  how it works",
            "V  verification checklist    I  this info panel",
            "",
            "FOOD MODE:",
            "F  restart optimizer   G  +batch   D  -batch",
            "H  controls    ESC  quit",
        ]),
    ]


# =============================================================================
# SECTION 10 -- FOOD PRESERVATION SIMULATION
# =============================================================================
# Models spoilage kinetics for 12 food types stored in the cellar.
# Uses Arrhenius Q10 kinetics, humidity effects, ethylene accumulation,
# and CO2 buildup between vacuum cycles.
# A Monte Carlo optimizer runs thousands of parameter combinations to
# find the cellar settings that maximize total food-quality-days.

FOOD_TYPES = {
    # name: (ideal_temp_c, ideal_hum_pct, shelf_life_days, ethylene_prod_uL_kg_h,
    #        ethylene_sens, respiration_mg_kg_h, q10, desic_rate, mold_rate)
    # Root vegetables are LIVING dormant organisms — they survive months in
    # cold humid dirt but dry out and die in days in a fridge at 35% RH.
    # desic_rate is HIGH because low humidity is lethal to living roots.
    "carrots":   ( 0.0, 95, 300, 0.10, 0.50, 15, 2.5, 0.15, 0.003),
    "potatoes":  ( 4.0, 90, 365, 0.02, 0.40, 10, 2.2, 0.12, 0.003),
    "onions":    ( 0.0, 70, 240, 0.05, 0.20,  8, 2.3, 0.20, 0.008),
    "apples":    ( 0.0, 90, 300, 100.0, 0.70, 20, 2.1, 0.08, 0.008),
    "cabbage":   ( 0.0, 95, 240, 0.20, 0.60, 18, 2.4, 0.15, 0.003),
    "beets":     ( 0.0, 95, 330, 0.05, 0.50, 12, 2.5, 0.15, 0.003),
    "turnips":   ( 0.0, 95, 270, 0.05, 0.50, 14, 2.5, 0.15, 0.003),
    "pears":     (-1.0, 90, 180, 80.0, 0.70, 22, 2.1, 0.08, 0.008),
    "garlic":    ( 0.0, 65, 365, 0.01, 0.10,  5, 2.2, 0.25, 0.012),
    "cheese":    ( 4.0, 85, 365, 0.00, 0.00,  2, 1.8, 0.06, 0.020),
    "squash":    (12.0, 60, 240, 0.10, 0.30, 12, 2.2, 0.18, 0.015),
    "kimchi":    ( 4.0, 90, 730, 0.00, 0.05,  6, 1.5, 0.02, 0.003),
}

FOOD_NAMES = list(FOOD_TYPES.keys())
FOOD_COLORS = {
    "carrots": (230,140,40), "potatoes": (180,150,100), "onions": (200,180,140),
    "apples": (200,50,50), "cabbage": (100,180,80), "beets": (160,50,80),
    "turnips": (220,210,180), "pears": (180,200,80), "garlic": (220,220,200),
    "cheese": (240,220,100), "squash": (220,160,60), "kimchi": (200,80,80),
}


class FoodItem:
    __slots__ = ("name", "ideal_t", "ideal_h", "shelf", "eth_prod", "eth_sens",
                 "resp", "q10", "desic_r", "mold_r", "quality", "days_stored",
                 "spoiled", "quality_history")

    def __init__(self, name):
        ft = FOOD_TYPES[name]
        self.name = name
        self.ideal_t, self.ideal_h, self.shelf = ft[0], ft[1], ft[2]
        self.eth_prod, self.eth_sens, self.resp = ft[3], ft[4], ft[5]
        self.q10, self.desic_r, self.mold_r = ft[6], ft[7], ft[8]
        self.quality = 1.0
        self.days_stored = 0.0
        self.spoiled = False
        self.quality_history = []

    def update(self, dt_days, cellar_t, cellar_h, ethylene_ppm, co2_ppm):
        if self.spoiled:
            self.quality_history.append(0.0)
            return
        temp_factor = self.q10 ** ((cellar_t - self.ideal_t) / 10.0)
        dh = cellar_h - self.ideal_h
        if dh < 0:
            # Low humidity is LETHAL to living root vegetables — they dry out
            hum_factor = 1.0 + abs(dh) * self.desic_r
        elif dh > 0:
            hum_factor = 1.0 + dh * self.mold_r
        else:
            hum_factor = 0.80
        # Near-ideal humidity: living vegetables barely degrade
        if abs(dh) < 5.0:
            hum_factor *= 0.75
        elif abs(dh) < 10.0:
            hum_factor *= 0.85
        eth_factor = 1.0 + ethylene_ppm * self.eth_sens * 0.0003
        co2_factor = 1.0
        if co2_ppm > 5000:
            co2_factor = 1.0 + (co2_ppm - 5000) * 0.00005
        elif co2_ppm > 2000:
            co2_factor = 0.92
        base_rate = 1.0 / self.shelf
        # Strong lag phase: fresh living produce barely degrades, then accelerates
        lag_factor = 0.25 + 0.75 * (1.0 - self.quality) ** 1.5
        rate = base_rate * temp_factor * hum_factor * eth_factor * co2_factor * lag_factor
        self.quality -= rate * dt_days
        self.days_stored += dt_days
        if self.quality <= 0:
            self.quality = 0.0
            self.spoiled = True
        self.quality_history.append(self.quality)

    @property
    def days_remaining(self):
        if self.spoiled or self.quality <= 0:
            return 0
        q = self.quality
        if q >= 0.99:
            return self.shelf
        # Estimate using current lag factor at this quality level
        lag = 0.25 + 0.75 * (1.0 - q) ** 1.5
        # Assume ideal conditions for the estimate
        daily_rate = (1.0 / self.shelf) * 0.80 * 0.75 * lag  # ideal hum + near-ideal bonus
        est_days = q / max(0.0001, daily_rate)
        return min(est_days, self.shelf)


class FoodPreservationSim:
    def __init__(self, temp_c=6.0, humidity_pct=92.0, vacuum_days=4.0,
                 vacuum_hours=2.0, replacement_frac=0.95, sim_days=365):
        self.temp_c = temp_c
        self.humidity = humidity_pct
        self.vacuum_days = vacuum_days
        self.vacuum_hours = vacuum_hours
        self.replacement_frac = replacement_frac
        self.sim_days = sim_days
        self.foods = [FoodItem(n) for n in FOOD_NAMES]
        self.ethylene = 0.0
        self.co2 = 400.0
        self.total_quality_days = 0.0
        self.daily_qd = []

    def run(self):
        dt = 1.0  # 1 day per step
        vacuum_timer = self.vacuum_days * 24.0
        hours_per_day = 24.0
        for day in range(int(self.sim_days)):
            for hour in range(24):
                vacuum_timer -= 1.0
                vacuum_on = vacuum_timer <= 0 and vacuum_timer > -self.vacuum_hours
                if vacuum_timer <= -self.vacuum_hours:
                    vacuum_timer = self.vacuum_days * 24.0
                eth_produced = sum(
                    f.eth_prod * (2.0 ** ((self.temp_c - 4.0) / 10.0))
                    for f in self.foods if not f.spoiled
                ) * 0.02  # uL/kg/h -> ppm/h scaled (cellar volume dilutes)
                self.ethylene += eth_produced
                co2_produced = sum(
                    f.resp * (2.0 ** ((self.temp_c - 4.0) / 10.0))
                    for f in self.foods if not f.spoiled
                ) * 0.03
                self.co2 += co2_produced
                if vacuum_on:
                    self.ethylene *= (1.0 - self.replacement_frac)
                    self.co2 = 400.0 + (self.co2 - 400.0) * (1.0 - self.replacement_frac)
                self.ethylene = max(0.0, min(self.ethylene, 2000.0))
                self.co2 = max(400.0, min(self.co2, 50000.0))
            for f in self.foods:
                f.update(dt, self.temp_c, self.humidity, self.ethylene, self.co2)
            qd = sum(f.quality for f in self.foods)
            self.total_quality_days += qd
            self.daily_qd.append(qd)
        return self.total_quality_days

    def results(self):
        return {
            "total_qd": self.total_quality_days,
            "foods": [(f.name, f.quality, f.days_stored, f.spoiled, f.days_remaining) for f in self.foods],
            "ethylene_peak": self.ethylene,
            "co2_peak": self.co2,
        }


class CellarOptimizer:
    PARAM_RANGES = {
        "temp_c": (4.0, 14.0),
        "humidity_pct": (65.0, 95.0),
        "vacuum_days": (1.0, 10.0),
        "vacuum_hours": (1.0, 4.0),
        "replacement_frac": (0.80, 0.99),
    }
    FRIDGE_PARAMS = {"temp_c": 4.0, "humidity_pct": 35.0, "vacuum_days": 99, "vacuum_hours": 0, "replacement_frac": 0.0}
    ROOM_PARAMS = {"temp_c": 22.0, "humidity_pct": 50.0, "vacuum_days": 99, "vacuum_hours": 0, "replacement_frac": 0.0}
    DEFAULT_PARAMS = {"temp_c": 6.0, "humidity_pct": 92.0, "vacuum_days": 4.0, "vacuum_hours": 2.0, "replacement_frac": 0.95}

    def __init__(self):
        self.iterations = 0
        self.best_score = 0.0
        self.best_params = dict(self.DEFAULT_PARAMS)
        self.history = []
        self.best_sim = None
        self.current_params = None
        self.current_score = 0.0
        self.fridge_score = 0.0
        self.room_score = 0.0
        self.default_score = 0.0
        self.fridge_sim = None
        self.default_sim = None
        self.best_food_results = None
        self.fridge_food_results = None
        self.default_food_results = None
        self._run_baselines()

    def _run_baselines(self):
        s = FoodPreservationSim(**self.FRIDGE_PARAMS)
        self.fridge_score = s.run()
        self.fridge_sim = s
        self.fridge_food_results = s.results()
        s = FoodPreservationSim(**self.DEFAULT_PARAMS)
        self.default_score = s.run()
        self.default_sim = s
        self.default_food_results = s.results()
        s = FoodPreservationSim(**self.ROOM_PARAMS)
        self.room_score = s.run()
        self.best_score = self.default_score
        self.best_sim = self.default_sim
        self.best_food_results = self.default_food_results

    def _random_params(self):
        p = {}
        for key, (lo, hi) in self.PARAM_RANGES.items():
            p[key] = lo + (hi - lo) * np.random.random()
        p["vacuum_days"] = round(p["vacuum_days"], 1)
        p["vacuum_hours"] = round(p["vacuum_hours"], 1)
        p["replacement_frac"] = round(p["replacement_frac"], 3)
        p["temp_c"] = round(p["temp_c"], 1)
        p["humidity_pct"] = round(p["humidity_pct"], 1)
        return p

    def _perturb(self, params, scale=0.15):
        p = dict(params)
        for key, (lo, hi) in self.PARAM_RANGES.items():
            if np.random.random() < 0.5:
                delta = (hi - lo) * scale * (np.random.random() * 2 - 1)
                p[key] = max(lo, min(hi, p[key] + delta))
        p["vacuum_days"] = round(p["vacuum_days"], 1)
        p["vacuum_hours"] = round(p["vacuum_hours"], 1)
        p["replacement_frac"] = round(p["replacement_frac"], 3)
        p["temp_c"] = round(p["temp_c"], 1)
        p["humidity_pct"] = round(p["humidity_pct"], 1)
        return p

    def step(self, batch_size=20):
        for _ in range(batch_size):
            self.iterations += 1
            if self.iterations < 500 or np.random.random() < 0.3:
                params = self._random_params()
            else:
                params = self._perturb(self.best_params, scale=0.12)
            self.current_params = params
            sim = FoodPreservationSim(**params)
            score = sim.run()
            self.current_score = score
            if score > self.best_score:
                self.best_score = score
                self.best_params = dict(params)
                self.best_sim = sim
                self.best_food_results = sim.results()
            self.history.append(self.best_score)
            if len(self.history) > 2000:
                self.history = self.history[-2000:]

    @property
    def improvement_pct(self):
        if self.default_score <= 0:
            return 0.0
        return (self.best_score / self.default_score - 1.0) * 100.0

    @property
    def vs_fridge_pct(self):
        if self.fridge_score <= 0:
            return 0.0
        return (self.best_score / self.fridge_score - 1.0) * 100.0


# =============================================================================
# SECTION 11 -- APPLICATION
# =============================================================================

VIEW_ROT_SCALE = 0.020

class App:
    MODES = ["system", "cellar", "tubes", "savings", "vent", "food"]
    MODE_NAME = {
        "system":  "SYSTEM  (whole site)",
        "cellar":  "CELLAR  (underground detail)",
        "tubes":   "TUBES  (earth-tube network)",
        "savings": "SAVINGS  (energy & cost)",
        "vent":    "VENT  (health & airflow)",
        "food":    "FOOD  (preservation optimizer)",
    }
    LEFT_PANEL_W = 220
    RIGHT_PANEL_W = 352
    TOP_BAR_H = 36
    BOTTOM_BAR_H = 86

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("FreeCellarHVAC -- Geothermal Earth-Tube System")
        self.W, self.H = 1480, 900
        self._fullscreen = False
        self._prev_size = (self.W, self.H)
        self.screen = pygame.display.set_mode((self.W, self.H), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas,menlo,dejavusansmono,monospace", 14)
        self.fs = pygame.font.SysFont("consolas,menlo,dejavusansmono,monospace", 12)
        self.fb = pygame.font.SysFont("consolas,menlo,dejavusansmono,monospace", 20, bold=True)
        self.fbig = pygame.font.SysFont("consolas,menlo,dejavusansmono,monospace", 30, bold=True)
        self.fmicro = pygame.font.SysFont("consolas,menlo,dejavusansmono,monospace", 11)
        self.sys_rend = SystemRenderer(build_system_parts, home_az=0.62, home_el=0.42, home_dist=3.0)
        self.cellar_rend = SystemRenderer(build_cellar_parts, home_az=0.62, home_el=0.42, home_dist=2.0)
        self.tube_rend = SystemRenderer(build_tube_parts, home_az=0.55, home_el=0.35, home_dist=2.5)
        self.sim = SystemSimulation()
        self.savings = calculate_savings()
        self.mode = "system"
        self.ang = {}
        self.show_labels = True
        self.show_help = False
        self.show_info = False
        self.show_checklist = False
        self.show_flow = True
        self.show_howitworks = False
        self.info_scroll = 0
        self.info_sections = build_info_sections()
        self.optimizer = None
        self.opt_batch_size = 15
        self.dragging = False
        self.panning = False
        self.running = True
        self.bg = None
        self._preview_hitboxes = {}
        self._mode_hitboxes = {}
        self._part_list_hitboxes = {}
        self._rebuild_bg()

    def _resize(self, w, h):
        w = max(800, w)
        h = max(500, h)
        self.W, self.H = w, h
        self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        self._rebuild_bg()

    def _toggle_fullscreen(self):
        self._fullscreen = not self._fullscreen
        if self._fullscreen:
            self._prev_size = (self.W, self.H)
            screen = pygame.display.Info()
            self.W, self.H = screen.current_w, screen.current_h
            self.screen = pygame.display.set_mode((self.W, self.H), pygame.FULLSCREEN)
        else:
            self.W, self.H = self._prev_size
            self.screen = pygame.display.set_mode((self.W, self.H), pygame.RESIZABLE)
        self._rebuild_bg()

    def _rebuild_bg(self):
        self.bg = pygame.Surface((self.W, self.H))
        vgradient(self.bg, BG_TOP, BG_BOT)

    def rend(self):
        return {"system": self.sys_rend, "cellar": self.cellar_rend, "tubes": self.tube_rend}.get(self.mode, self.sys_rend)

    def view_rect(self):
        if self.mode in ("savings", "food", "vent"):
            return pygame.Rect(0, self.TOP_BAR_H, self.W, self.H - self.TOP_BAR_H)
        return pygame.Rect(self.LEFT_PANEL_W + 4, self.TOP_BAR_H + 4,
                           self.W - self.LEFT_PANEL_W - self.RIGHT_PANEL_W - 8,
                           self.H - self.TOP_BAR_H - self.BOTTOM_BAR_H - 8)

    def handle_events(self, dt):
        r = self.rend()
        for e in pygame.event.get():
            if e.type == pygame.QUIT: self.running = False
            elif e.type == pygame.VIDEORESIZE: self._resize(e.w, e.h)
            elif e.type == pygame.KEYDOWN: self._key(e)
            elif e.type == pygame.MOUSEBUTTONDOWN:
                if self.show_info and e.button in (4, 5):
                    self.info_scroll = max(0, self.info_scroll + (-60 if e.button == 4 else 60))
                elif e.button == 1:
                    if self._handle_mode_tab_click(e.pos): continue
                    if self.mode in ("savings", "food", "vent"): continue
                    if self._handle_part_list_click(e.pos): continue
                    if self._handle_preview_click(e.pos): continue
                    self.dragging = True
                    if r.hovered is not None: r.selected = r.hovered
                    else: r.selected = None
                elif e.button == 3: self.panning = True
                elif e.button == 4: r.zoom_at(0.9, pygame.mouse.get_pos(), self.view_rect())
                elif e.button == 5: r.zoom_at(1.1, pygame.mouse.get_pos(), self.view_rect())
            elif e.type == pygame.MOUSEBUTTONUP:
                if e.button == 1: self.dragging = False
                elif e.button == 3: self.panning = False
            elif e.type == pygame.MOUSEMOTION:
                if self.mode not in ("savings", "food", "vent"):
                    if self.dragging: r.orbit(e.rel[0], e.rel[1])
                    elif self.panning: r.pan_by(e.rel[0], e.rel[1])

    def _key(self, e):
        k = e.key; r = self.rend()
        if k in (pygame.K_ESCAPE, pygame.K_q): self.running = False
        elif k == pygame.K_F11: self._toggle_fullscreen()
        elif k == pygame.K_TAB:
            i = self.MODES.index(self.mode)
            self.mode = self.MODES[(i + 1) % len(self.MODES)]
        elif k == pygame.K_h: self.show_help = not self.show_help
        elif k == pygame.K_i: self.show_info = not self.show_info; self.info_scroll = 0
        elif self.show_info and k in (pygame.K_DOWN, pygame.K_j): self.info_scroll += 40
        elif self.show_info and k in (pygame.K_UP, pygame.K_k): self.info_scroll = max(0, self.info_scroll - 40)
        elif self.show_info and k in (pygame.K_PAGEDOWN, pygame.K_SPACE): self.info_scroll += 400
        elif self.show_info and k == pygame.K_PAGEUP: self.info_scroll = max(0, self.info_scroll - 400)
        elif self.show_info and k == pygame.K_HOME: self.info_scroll = 0
        elif self.show_info and k == pygame.K_END: self.info_scroll = 99999
        elif k == pygame.K_l: self.show_labels = not self.show_labels
        elif k == pygame.K_w: self.show_flow = not self.show_flow
        elif k == pygame.K_o: self.show_howitworks = not self.show_howitworks
        elif k == pygame.K_v: self.show_checklist = not self.show_checklist
        elif k == pygame.K_r and self.mode not in ("savings", "food", "vent"): r.reset_view()
        elif k == pygame.K_s:
            seasons = ["summer", "winter", "spring"]
            idx = seasons.index(self.sim.season)
            self.sim.set_season(seasons[(idx + 1) % 3])
        elif k == pygame.K_1 and self.mode not in ("savings", "food", "vent"): r.set_view("full")
        elif k == pygame.K_2 and self.mode not in ("savings", "food", "vent"): r.set_view("exploded")
        elif k == pygame.K_3 and self.mode not in ("savings", "food", "vent"): r.set_view("assembly")
        elif k == pygame.K_4 and self.mode not in ("savings", "food", "vent"): r.toggle_section()
        elif k == pygame.K_e and self.mode not in ("savings", "food", "vent"): r.set_view("exploded" if r.view != "exploded" else "full")
        elif k == pygame.K_x and self.mode not in ("savings", "food", "vent"): r.toggle_section()
        elif k == pygame.K_LEFTBRACKET and self.mode not in ("savings", "food", "vent"): r.set_view("assembly"); r.assembly_prev()
        elif k == pygame.K_RIGHTBRACKET and self.mode not in ("savings", "food", "vent"): r.set_view("assembly"); r.assembly_next()
        elif k == pygame.K_a and self.mode not in ("savings", "food", "vent"): r.set_view("assembly"); r.assembly_all()
        elif k == pygame.K_c and self.mode not in ("savings", "food", "vent"): r.set_view("assembly"); r.assembly_clear()
        elif k == pygame.K_f and self.mode == "food": self.optimizer = None
        elif k == pygame.K_g and self.mode == "food": self.opt_batch_size = min(100, self.opt_batch_size + 5)
        elif k == pygame.K_d and self.mode == "food": self.opt_batch_size = max(1, self.opt_batch_size - 5)

    def _advance_angles(self, dt):
        a = self.ang
        for key in ("default", "acfan"):
            a.setdefault(key, 0.0)
        a["default"] += 0.5 * dt
        a["acfan"] += (3.0 if self.sim.ac_active else 0.5) * dt

    def update(self, dt):
        if self.mode not in ("savings", "food", "vent"):
            self.rend().tick(dt)
        self.sim.update(dt, time_warp=3600.0)
        self._advance_angles(dt)
        if self.mode == "food":
            if self.optimizer is None:
                self.optimizer = CellarOptimizer()
            self.optimizer.step(batch_size=self.opt_batch_size)
            return
        r = self.rend()
        mp = pygame.mouse.get_pos()
        over_view = self.view_rect().collidepoint(mp) and not self._over_panel(mp)
        if self.mode not in ("savings", "food", "vent") and over_view and not (self.dragging or self.panning):
            pass
        else:
            if not self.dragging and hasattr(r, 'hovered'):
                r.hovered = None

    def _over_panel(self, mp):
        if self.show_info or self.show_help or self.show_checklist or self.show_howitworks: return True
        if mp[0] < self.LEFT_PANEL_W + 4 and self.mode not in ("savings", "food", "vent"): return True
        if mp[0] > self.W - self.RIGHT_PANEL_W - 4 and self.mode not in ("savings", "food", "vent"): return True
        if mp[1] > self.H - self.BOTTOM_BAR_H - 4 and self.mode not in ("savings", "food", "vent"): return True
        if mp[1] < self.TOP_BAR_H: return True
        return False

    def _handle_mode_tab_click(self, pos):
        for mode, rect in self._mode_hitboxes.items():
            if rect.collidepoint(pos): self.mode = mode; return True
        return False

    def _handle_part_list_click(self, pos):
        r = self.rend()
        for pi, rect in self._part_list_hitboxes.items():
            if rect.collidepoint(pos): r.selected = pi; return True
        return False

    def _handle_preview_click(self, pos):
        if self.mode in ("savings", "vent"): return False
        if self.show_checklist: self.show_checklist = False; return True
        if self.show_help: self.show_help = False; return True
        if self.show_info: self.show_info = False; return True
        if self.show_howitworks: self.show_howitworks = False; return True
        hit = self._preview_hitboxes
        if hit.get("labels") and hit["labels"].collidepoint(pos): self.show_labels = not self.show_labels; return True
        if hit.get("reset") and hit["reset"].collidepoint(pos): self.rend().reset_view(); return True
        if hit.get("section") and hit["section"].collidepoint(pos): self.rend().toggle_section(); return True
        for mode, rect in hit.get("views", []):
            if rect.collidepoint(pos):
                if mode == "section": self.rend().toggle_section()
                elif mode in ("full", "exploded", "assembly"): self.rend().set_view(mode)
                else:
                    r = self.rend(); r.set_view("assembly")
                    if mode == "prev": r.assembly_prev()
                    elif mode == "next": r.assembly_next()
                    elif mode == "all": r.assembly_all()
                    elif mode == "clear": r.assembly_clear()
                return True
        return False

    def draw(self):
        self.screen.blit(self.bg, (0, 0))
        if self.mode == "savings":
            self.draw_savings()
        elif self.mode == "vent":
            self.draw_vent()
        elif self.mode == "food":
            self.draw_food()
        else:
            self.draw_preview()
        self.draw_topbar()
        if self.show_help: self.draw_help()
        if self.show_info: self.draw_info()
        if self.show_checklist: self.draw_checklist()
        if self.show_howitworks: self.draw_howitworks()
        pygame.display.flip()

    def draw_topbar(self):
        pygame.draw.rect(self.screen, C_PANEL, (0, 0, self.W, self.TOP_BAR_H))
        # Subtle gradient overlay for depth
        grad = pygame.Surface((self.W, self.TOP_BAR_H), pygame.SRCALPHA)
        for y in range(self.TOP_BAR_H):
            t = y / max(1, self.TOP_BAR_H)
            a = int(40 * (1 - t))
            pygame.draw.line(grad, (C_PANEL_HI[0] + 15, C_PANEL_HI[1] + 15, C_PANEL_HI[2] + 15, a), (0, y), (self.W, y))
        self.screen.blit(grad, (0, 0))
        pygame.draw.line(self.screen, C_PANEL_HI, (0, self.TOP_BAR_H), (self.W, self.TOP_BAR_H), 1)
        pygame.draw.line(self.screen, (C_PANEL_HI[0] + 20, C_PANEL_HI[1] + 20, C_PANEL_HI[2] + 20), (0, self.TOP_BAR_H - 1), (self.W, self.TOP_BAR_H - 1), 1)
        self.screen.blit(self.fb.render("FREE CELLAR HVAC", True, C_ACCENT), (12, 6))
        self.screen.blit(self.font.render("Geothermal Earth-Tube  |  " + self.MODE_NAME[self.mode], True, C_TEXT), (220, 10))
        self._mode_hitboxes = {}
        tab_x = self.W - 720; tab_y = 4; tab_h = 28
        for mode in self.MODES:
            label = mode.upper(); active = (self.mode == mode)
            tw = self.fs.size(label)[0] + 24
            rect = pygame.Rect(tab_x, tab_y, tw, tab_h)
            panel(self.screen, rect.x, rect.y, rect.w, rect.h, alpha=240 if active else 170)
            col = C_ACCENT if active else C_TEXT_DIM
            self.screen.blit(self.fs.render(label, True, col), (rect.x + 12, rect.y + 8))
            self._mode_hitboxes[mode] = rect
            tab_x += tw + 6
        hint = "H help  I info  V checklist  S season"
        img = self.fs.render(hint, True, C_TEXT_DIM)
        self.screen.blit(img, (self.W - img.get_width() - 12, self.TOP_BAR_H - 16))

    def draw_preview(self):
        r = self.rend()
        rect = self.view_rect()
        self._preview_hitboxes = {}
        # Draw sky gradient in viewport
        self._draw_viewport_bg(rect)
        mp = pygame.mouse.get_pos()
        interactive = rect.collidepoint(mp) and not self._over_panel(mp)
        r.render(self.screen, rect, self.ang, mouse_pos=mp, show_labels=self.show_labels,
                 label_font=self.fs, interactive=interactive)
        if self.show_flow and self.mode == "system":
            self._draw_flow_arrows(rect)
        self._draw_compass(rect)
        self.draw_view_tabs()
        self.draw_part_list()
        self.draw_spec_card()
        self.draw_system_stats()
        self.draw_preview_footer()

    def _build_viewport_bg(self, w, h):
        surf = pygame.Surface((w, h))
        horizon_y = int(h * 0.55)
        sky_top = (10, 18, 35)
        sky_mid = (30, 45, 70)
        sky_horizon = (50, 65, 90)
        ground_top = (28, 38, 32)
        ground_bot = (10, 16, 13)
        # Multi-stop sky gradient for richer atmosphere
        for y in range(horizon_y):
            t = y / max(1, horizon_y)
            if t < 0.5:
                t2 = t * 2
                col = (int(sky_top[0] + (sky_mid[0] - sky_top[0]) * t2),
                       int(sky_top[1] + (sky_mid[1] - sky_top[1]) * t2),
                       int(sky_top[2] + (sky_mid[2] - sky_top[2]) * t2))
            else:
                t2 = (t - 0.5) * 2
                col = (int(sky_mid[0] + (sky_horizon[0] - sky_mid[0]) * t2),
                       int(sky_mid[1] + (sky_horizon[1] - sky_mid[1]) * t2),
                       int(sky_mid[2] + (sky_horizon[2] - sky_mid[2]) * t2))
            pygame.draw.line(surf, col, (0, y), (w, y))
        # Stars (deterministic via fixed seed)
        rng = np.random.RandomState(42)
        for _ in range(100):
            sx = int(rng.randint(0, w))
            sy = int(rng.randint(0, horizon_y - 30))
            sb = int(rng.randint(80, 220))
            ss = int(rng.choice([1, 1, 1, 1, 2]))
            pygame.draw.circle(surf, (sb, sb, min(255, sb + 20)), (sx, sy), ss)
            if ss == 2:
                pygame.draw.circle(surf, (min(255, sb + 40), min(255, sb + 40), min(255, sb + 60)), (sx, sy), 1)
        # Sun with glow halo
        sun_x = int(w * 0.78)
        sun_y = int(horizon_y * 0.30)
        for r in range(50, 8, -3):
            a = int(70 * (1 - r / 50) ** 1.5)
            if a > 0:
                sg = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
                pygame.draw.circle(sg, (255, 215, 100, a), (r + 1, r + 1), r)
                surf.blit(sg, (sun_x - r - 1, sun_y - r - 1))
        pygame.draw.circle(surf, (255, 230, 160), (sun_x, sun_y), 10)
        pygame.draw.circle(surf, (255, 245, 200), (sun_x, sun_y), 6)
        # Distant mountain range (far, lighter)
        m_far_col = (28, 38, 52)
        pts_far = [(0, horizon_y)]
        for x in range(0, w + 25, 25):
            mh = 35 + 28 * math.sin(x * 0.018) + 12 * math.sin(x * 0.045 + 0.7)
            pts_far.append((x, horizon_y - int(mh)))
        pts_far.append((w, horizon_y))
        pygame.draw.polygon(surf, m_far_col, pts_far)
        # Distant mountain range (near, darker)
        m_near_col = (20, 30, 42)
        pts_near = [(0, horizon_y)]
        for x in range(0, w + 35, 35):
            mh = 22 + 18 * math.sin(x * 0.025 + 1.2) + 10 * math.sin(x * 0.06 + 2.1)
            pts_near.append((x, horizon_y - int(mh)))
        pts_near.append((w, horizon_y))
        pygame.draw.polygon(surf, m_near_col, pts_near)
        # Clouds (semi-transparent wisps)
        for cx_c, cy_c, cw_c, ch_c, ca_c in [
            (w * 0.15, horizon_y * 0.25, 80, 18, 40),
            (w * 0.45, horizon_y * 0.15, 120, 22, 35),
            (w * 0.60, horizon_y * 0.35, 90, 16, 30),
            (w * 0.25, horizon_y * 0.45, 70, 14, 25),
        ]:
            cs = pygame.Surface((int(cw_c + 20), int(ch_c + 20)), pygame.SRCALPHA)
            for ci in range(3):
                cxx = int(10 + ci * cw_c / 3)
                cyy = int(ch_c / 2 + math.sin(ci) * 3)
                pygame.draw.ellipse(cs, (200, 210, 225, ca_c),
                                    (cxx - int(cw_c / 3), cyy - int(ch_c / 2),
                                     int(cw_c / 2), int(ch_c)))
            surf.blit(cs, (int(cx_c), int(cy_c)))
        # Ground gradient
        for y in range(horizon_y, h):
            t = (y - horizon_y) / max(1, h - horizon_y)
            col = (int(ground_top[0] + (ground_bot[0] - ground_top[0]) * t),
                   int(ground_top[1] + (ground_bot[1] - ground_top[1]) * t),
                   int(ground_top[2] + (ground_bot[2] - ground_top[2]) * t))
            pygame.draw.line(surf, col, (0, y), (w, y))
        # Vignette (darker corners for depth)
        vig = pygame.Surface((w, h), pygame.SRCALPHA)
        for r in range(0, 80, 4):
            a = int(50 * (r / 80))
            pygame.draw.rect(vig, (0, 0, 0, a), (r, r, w - r * 2, h - r * 2), 4)
        surf.blit(vig, (0, 0))
        return surf

    def _draw_viewport_bg(self, rect):
        if not hasattr(self, '_vbg_cache') or self._vbg_cache is None or self._vbg_size != (rect.w, rect.h):
            self._vbg_cache = self._build_viewport_bg(rect.w, rect.h)
            self._vbg_size = (rect.w, rect.h)
        self.screen.blit(self._vbg_cache, (rect.x, rect.y))
        # Ground grid lines for spatial reference (dynamic, depends on camera)
        r = self.rend()
        cx = rect.x + rect.w / 2.0 + r.pan[0]
        cy = rect.y + rect.h / 2.0 + r.pan[1]
        focal = min(rect.w, rect.h) * 1.12
        Rcam = rot_x(r.el) @ rot_y(r.az)
        grid_col = (40, 55, 50)
        grid_spacing = 2.0
        grid_range = 20
        for i in range(-grid_range, grid_range + 1):
            # Distance-based fade for grid lines
            dist_factor = max(0.15, 1.0 - abs(i) / grid_range * 0.7)
            # Lines along X axis
            pts = []
            for xv in np.linspace(-grid_range * grid_spacing, grid_range * grid_spacing, 20):
                wv = np.array([xv, 0.0, i * grid_spacing])
                cam = wv @ Rcam.T
                cam[2] += r.dist
                if cam[2] > 0.05:
                    pts.append((int(cx + focal * cam[0] / cam[2]), int(cy - focal * cam[1] / cam[2])))
            if len(pts) >= 2:
                try:
                    if i == 0:
                        col = (50, 65, 60)
                    else:
                        col = (int(grid_col[0] * dist_factor), int(grid_col[1] * dist_factor), int(grid_col[2] * dist_factor))
                    pygame.draw.lines(self.screen, col, False, pts, 1 if i == 0 else 1)
                except Exception:
                    pass
            # Lines along Z axis
            pts = []
            for zv in np.linspace(-grid_range * grid_spacing, grid_range * grid_spacing, 20):
                wv = np.array([i * grid_spacing, 0.0, zv])
                cam = wv @ Rcam.T
                cam[2] += r.dist
                if cam[2] > 0.05:
                    pts.append((int(cx + focal * cam[0] / cam[2]), int(cy - focal * cam[1] / cam[2])))
            if len(pts) >= 2:
                try:
                    if i == 0:
                        col = (50, 65, 60)
                    else:
                        col = (int(grid_col[0] * dist_factor), int(grid_col[1] * dist_factor), int(grid_col[2] * dist_factor))
                    pygame.draw.lines(self.screen, col, False, pts, 1 if i == 0 else 1)
                except Exception:
                    pass

    def _draw_compass(self, rect):
        r = self.rend()
        cx = rect.x + rect.w - 50
        cy = rect.y + rect.h - 50
        radius = 28
        # Background circle with anti-aliased border
        bg = pygame.Surface((radius * 2 + 12, radius * 2 + 12), pygame.SRCALPHA)
        pygame.draw.circle(bg, (10, 14, 20, 190), (radius + 6, radius + 6), radius + 2)
        pygame.gfxdraw.aacircle(bg, radius + 6, radius + 6, radius + 2, (60, 80, 100, 220))
        pygame.gfxdraw.aacircle(bg, radius + 6, radius + 6, radius + 1, (80, 100, 120, 160))
        self.screen.blit(bg, (cx - radius - 6, cy - radius - 6))
        # Tick marks every 30 degrees
        for ti in range(12):
            ta = ti * math.pi / 6 + r.az
            tlen = 5 if ti % 3 == 0 else 3
            tx1 = cx + math.sin(ta) * (radius - 2)
            ty1 = cy - math.cos(ta) * (radius - 2)
            tx2 = cx + math.sin(ta) * (radius - 2 - tlen)
            ty2 = cy - math.cos(ta) * (radius - 2 - tlen)
            tcol = (100, 120, 140) if ti % 3 == 0 else (50, 65, 80)
            pygame.draw.line(self.screen, tcol, (int(tx1), int(ty1)), (int(tx2), int(ty2)), 1)
        # Cardinal directions
        az = r.az
        for label, angle_offset in [("N", 0), ("E", math.pi / 2), ("S", math.pi), ("W", -math.pi / 2)]:
            a = az + angle_offset
            dx = math.sin(a) * (radius - 8)
            dy = -math.cos(a) * (radius - 8)
            lx = cx + dx
            ly = cy + dy
            col = (255, 210, 120) if label == "N" else C_TEXT_DIM
            img = self.fmicro.render(label, True, col)
            self.screen.blit(img, (lx - img.get_width() / 2, ly - img.get_height() / 2))
        # Center dot with ring
        pygame.gfxdraw.filled_circle(self.screen, int(cx), int(cy), 3, C_ACCENT)
        pygame.gfxdraw.aacircle(self.screen, int(cx), int(cy), 3, C_ACCENT)
        # Needle pointing north (with shadow line for depth)
        nx = cx + math.sin(az) * (radius - 14)
        ny = cy - math.cos(az) * (radius - 14)
        pygame.draw.line(self.screen, (40, 30, 10), (int(cx + 1), int(cy + 1)), (int(nx + 1), int(ny + 1)), 2)
        pygame.draw.line(self.screen, (255, 210, 120), (int(cx), int(cy)), (int(nx), int(ny)), 2)
        pygame.gfxdraw.filled_circle(self.screen, int(nx), int(ny), 3, (255, 210, 120))
        pygame.gfxdraw.aacircle(self.screen, int(nx), int(ny), 3, (255, 210, 120))

    def draw_view_tabs(self):
        r = self.rend()
        x, y = self.LEFT_PANEL_W + 8, self.TOP_BAR_H + 6
        items = [("full", "1 FULL"), ("exploded", "2 EXPLODED"), ("assembly", "3 ASSEMBLY"), ("section", "4 SECTION")]
        views = []; cursor = x
        for mode, label in items:
            active = r.section if mode == "section" else (r.view == mode)
            tw = self.fs.size(label)[0] + 18
            rect = pygame.Rect(cursor, y, tw, 24)
            panel(self.screen, rect.x, rect.y, rect.w, rect.h, alpha=235 if active else 175)
            col = C_ACCENT if active else C_TEXT_DIM
            self.screen.blit(self.fs.render(label, True, col), (rect.x + 9, rect.y + 6))
            views.append((mode, rect)); cursor += tw + 8
        for action, label in (("prev", "<"), ("next", ">"), ("all", "ALL"), ("clear", "CLR")):
            tw = self.fs.size(label)[0] + 14
            rect = pygame.Rect(cursor, y, tw, 24)
            panel(self.screen, rect.x, rect.y, rect.w, rect.h, alpha=175)
            self.screen.blit(self.fs.render(label, True, C_TEXT_DIM), (rect.x + 7, rect.y + 6))
            views.append((action, rect)); cursor += tw + 6
        self._preview_hitboxes["views"] = views

    def draw_preview_footer(self):
        r = self.rend()
        w = self.W - self.LEFT_PANEL_W - self.RIGHT_PANEL_W - 16
        h = self.BOTTOM_BAR_H - 8
        x = self.LEFT_PANEL_W + 8; y = self.H - h - 4
        panel(self.screen, x, y, w, h, alpha=220)
        line1 = "drag orbit   right-drag pan   wheel zoom   click pin part   TAB mode   S season"
        line2 = "L labels   W flow   O how it works   R reset   E explode   X section   [ ] build   A all   C clear"
        self.screen.blit(self.fs.render(line1, True, C_TEXT), (x + 12, y + 10))
        self.screen.blit(self.fs.render(line2, True, C_TEXT_DIM), (x + 12, y + 30))
        line3 = "V checklist   I full info   H help   ESC quit"
        self.screen.blit(self.fs.render(line3, True, C_TEXT_DIM), (x + 12, y + 50))
        labels_txt = "LABELS ON" if self.show_labels else "LABELS OFF"
        reset_txt = "RESET VIEW"; section_txt = "CUT ON" if r.section else "CUT OFF"
        rx = x + w - 240; chips = []
        for text, key, active in ((labels_txt, "labels", self.show_labels), (section_txt, "section", r.section), (reset_txt, "reset", False)):
            tw = self.fs.size(text)[0] + 16
            rect = pygame.Rect(rx, y + 18, tw, 24)
            panel(self.screen, rect.x, rect.y, rect.w, rect.h, alpha=235 if active else 180)
            self.screen.blit(self.fs.render(text, True, C_ACCENT if active else C_TEXT), (rect.x + 8, rect.y + 6))
            chips.append((key, rect)); rx += tw + 8
        for key, rect in chips: self._preview_hitboxes[key] = rect

    def draw_spec_card(self):
        r = self.rend()
        part = r.active_part()
        if part is None:
            if r.view == "assembly": part = r.placing_part()
            if part is None: self.draw_inspector_hint(); return
        lines = part.specs
        w = self.LEFT_PANEL_W - 16
        body = []
        for ln in lines: body += wrap_text(self.fs, ln, w - 28)
        h = 72 + len(body) * 16
        x, y = 8, self.H - self.BOTTOM_BAR_H - h - 8
        panel(self.screen, x, y, w, h)
        self.screen.blit(self.fb.render(part.name, True, C_ACCENT), (x + 12, y + 8))
        state = "PINNED / HOVERED PART"
        if r.view == "assembly" and r.selected is None and r.hovered is None: state = "NEXT PART TO PLACE"
        self.screen.blit(self.fs.render(state, True, C_TEXT_DIM), (x + 14, y + 34))
        yy = y + 52
        for ln in body:
            self.screen.blit(self.fs.render("- " + ln, True, C_TEXT), (x + 14, yy)); yy += 16

    def draw_inspector_hint(self):
        w, h = self.LEFT_PANEL_W - 16, 112
        x, y = 8, self.H - self.BOTTOM_BAR_H - h - 8
        panel(self.screen, x, y, w, h)
        self.screen.blit(self.fb.render("INSPECTOR", True, C_ACCENT), (x + 12, y + 8))
        lines = ["Hover a part to read its real dimensions and function.",
                 "Click to pin the current part so it stays readable.",
                 "Use FULL / EXPLODED / ASSEMBLY / SECTION above."]
        yy = y + 38
        for ln in lines:
            self.screen.blit(self.fs.render(ln, True, C_TEXT), (x + 14, yy)); yy += 18

    def draw_part_list(self):
        r = self.rend()
        w = self.LEFT_PANEL_W - 16; x = 8; y = self.TOP_BAR_H + 4
        h = self.H - self.TOP_BAR_H - self.BOTTOM_BAR_H - 220
        if h < 100: h = 100
        panel(self.screen, x, y, w, h)
        self.screen.blit(self.fb.render("PARTS", True, C_ACCENT), (x + 12, y + 8))
        self._part_list_hitboxes = {}
        yy = y + 36; hi = r.selected if r.selected is not None else r.hovered
        for pi, part in enumerate(r.parts):
            active = (pi == hi); row_h = 20
            if yy + row_h > y + h - 4: break
            rect = pygame.Rect(x + 4, yy, w - 8, row_h)
            if active: panel(self.screen, rect.x, rect.y, rect.w, rect.h, alpha=235)
            elif pi % 2 == 0: panel(self.screen, rect.x, rect.y, rect.w, rect.h, alpha=120)
            col = C_ACCENT if active else C_TEXT
            self.screen.blit(self.fmicro.render("%d" % (pi + 1), True, C_TEXT_DIM), (rect.x + 4, rect.y + 4))
            # Color swatch
            swatch_col = part.color
            pygame.draw.rect(self.screen, swatch_col, (rect.x + 18, rect.y + 5, 4, 10), border_radius=1)
            self.screen.blit(self.fs.render(part.name, True, col), (rect.x + 28, rect.y + 3))
            self._part_list_hitboxes[pi] = rect; yy += row_h

    def draw_system_stats(self):
        w, x = self.RIGHT_PANEL_W - 16, self.W - self.RIGHT_PANEL_W + 8
        y = self.TOP_BAR_H + 4; h = self.H - self.TOP_BAR_H - self.BOTTOM_BAR_H - 12
        panel(self.screen, x, y, w, h)
        sim = self.sim
        self.screen.blit(self.fb.render("SYSTEM STATUS", True, C_ACCENT), (x + 12, y + 8))
        mode_col = C_GOOD if "COOLING" in sim.mode else (C_AIR_WARM if "HEATING" in sim.mode else C_VACUUM if "VACUUM" in sim.mode else C_ACCENT)
        self.screen.blit(self.fs.render(sim.mode, True, mode_col), (x + 12, y + 34))
        clock = "Day %d  %02d:%02d  %s" % (sim.day, int(sim.hour), int((sim.hour % 1) * 60), sim.season.upper())
        self.screen.blit(self.fs.render(clock, True, C_TEXT_DIM), (x + 12, y + 52))
        yy = y + 76
        def gbar(lab, frac, color, val):
            nonlocal yy
            bar(self.screen, self.fs, x + 14, yy + 14, w - 30, 12, frac, color, lab, val); yy += 36
        gbar("CELLAR TEMP", clamp((sim.cellar_temp_c - 4) / 16), C_AIR_COOL, "%.1f C" % sim.cellar_temp_c)
        gbar("HOUSE TEMP", clamp((sim.house_temp_c - 10) / 25), C_AIR_WARM, "%.1f C" % sim.house_temp_c)
        gbar("TUBE OUTLET", clamp((sim.tube_outlet_c - 0) / 35), C_AIR_FRESH, "%.1f C" % sim.tube_outlet_c)
        gbar("AMBIENT", clamp((sim.ambient_c + 10) / 50), C_SUN, "%.1f C" % sim.ambient_c)
        gbar("VACUUM CYCLE", 1.0 - clamp(sim.vacuum_next / (DIMS["vacuum_cycle_days"] * 24)), C_VACUUM,
             "%.0f hrs" % max(0, sim.vacuum_next))
        yy += 6
        pygame.draw.line(self.screen, C_PANEL_HI, (x + 8, yy), (x + w - 8, yy), 1); yy += 8
        self.screen.blit(self.fs.render("LIVE ENERGY FLOW", True, C_ACCENT), (x + 12, yy)); yy += 18
        flows = [
            ("Vacuum pump", sim.vacuum_kwh * 1000 / max(1, sim.total_hours), C_VACUUM, sim.vacuum_active),
            ("Vent fan", DIMS["vent_fan_watts"], C_AIR_FRESH, sim.vent_fan_on),
            ("AC (summer)", AC_MODE["power_consumption_w"] if sim.ac_active else 0, C_AIR_WARM, sim.ac_active),
            ("Earth-tube cooling", cooling_power_kw(sim.ambient_c, sim.soil_c, DIMS["vent_fan_flow_cfm"], sim.effectiveness) * 1000, C_AIR_COOL, True),
        ]
        for lab, val, col, active in flows:
            self.screen.blit(self.fs.render(lab, True, C_TEXT_DIM), (x + 14, yy))
            # Active indicator dot
            if active:
                pygame.draw.circle(self.screen, col, (x + w - 16 - 60, yy + 7), 3)
                pygame.draw.circle(self.screen, (min(255, col[0] + 40), min(255, col[1] + 40), min(255, col[2] + 40)), (x + w - 16 - 60, yy + 7), 4, 1)
            s = "%.0f W%s" % (val, " [ON]" if active else "")
            img = self.fs.render(s, True, col if active else C_TEXT_DIM)
            self.screen.blit(img, (x + w - 16 - img.get_width(), yy)); yy += 18
        yy += 6
        pygame.draw.line(self.screen, C_PANEL_HI, (x + 8, yy), (x + w - 8, yy), 1); yy += 8
        stats = [
            ("Sim time", "%.1f days" % (sim.total_hours / 24)),
            ("Air replacements", "%d cycles" % sim.air_replacements),
            ("Vacuum energy", "%.1f kWh" % sim.vacuum_kwh),
            ("Vent fan energy", "%.1f kWh" % sim.vent_fan_kwh),
            ("AC energy", "%.1f kWh" % sim.ac_kwh),
            ("Thermal cooling", "%.1f kWh" % sim.cooling_kwh_thermal),
            ("Condensate", "%.0f L" % sim.condensate_l),
            ("Season", sim.season.upper()),
        ]
        for lab, val in stats:
            self.screen.blit(self.fs.render(lab, True, C_TEXT_DIM), (x + 14, yy))
            img = self.fs.render(val, True, C_TEXT)
            self.screen.blit(img, (x + w - 16 - img.get_width(), yy)); yy += 18

    def _draw_flow_arrows(self, rect):
        r = self.sys_rend
        cx = rect.x + rect.w / 2.0 + r.pan[0]
        cy = rect.y + rect.h / 2.0 + r.pan[1]
        focal = min(rect.w, rect.h) * 1.12
        Rcam = rot_x(r.el) @ rot_y(r.az)
        dist = r.dist
        t = pygame.time.get_ticks() / 1000.0
        def project(p3d):
            cam = np.asarray(p3d, float) @ Rcam.T
            cam[2] += dist
            if cam[2] <= 0.05: return None
            return (cx + focal * cam[0] / cam[2], cy - focal * cam[1] / cam[2])
        def arrow(p1, p2, color, label="", phase=0.0):
            sp = project(p1)
            ep = project(p2)
            if sp is None or ep is None: return
            mx, my = (sp[0] + ep[0]) / 2, (sp[1] + ep[1]) / 2
            dx, dy = ep[0] - sp[0], ep[1] - sp[1]
            dlen = math.hypot(dx, dy)
            if dlen < 2: return
            ux, uy = dx / dlen, dy / dlen
            # Animated dash offset
            dash = (t * 40 + phase) % 20
            # Draw dashed line
            n_dashes = max(2, int(dlen / 10))
            for i in range(n_dashes):
                t0 = (i / n_dashes + dash / 20 / n_dashes) % 1.0
                t1 = min(1.0, t0 + 0.4 / n_dashes)
                x0 = sp[0] + dx * t0; y0 = sp[1] + dy * t0
                x1 = sp[0] + dx * t1; y1 = sp[1] + dy * t1
                pygame.draw.line(self.screen, color, (x0, y0), (x1, y1), 2)
            # Arrowhead
            ah = 8
            px, py = -uy, ux
            head = [(ep[0], ep[1]),
                    (ep[0] - ux * ah + px * ah * 0.5, ep[1] - uy * ah + py * ah * 0.5),
                    (ep[0] - ux * ah - px * ah * 0.5, ep[1] - uy * ah - py * ah * 0.5)]
            pygame.draw.polygon(self.screen, color, head)
            if label:
                img = self.fmicro.render(label, True, color)
                bg = pygame.Surface((img.get_width() + 6, img.get_height() + 2), pygame.SRCALPHA)
                bg.fill((10, 14, 20, 200))
                self.screen.blit(bg, (mx - img.get_width() / 2 - 3, my - img.get_height() / 2 - 1))
                self.screen.blit(img, (mx - img.get_width() / 2, my - img.get_height() / 2))
        # Flow path points (in real meters, will be scaled by scs)
        s = SYS_DISP
        tube_inlet_x = -12.0
        tube_outlet_x = 18.0
        tube_z = -5.0 + 2 * DIMS["tube_spacing_m"]  # middle tube
        cellar_x = 3.0
        cellar_y = -DIMS["cellar_depth_m"] - DIMS["cellar_height_m"] / 2
        # 1. Outside air → tube inlets (blue, cool intake)
        arrow((tube_inlet_x, 0.8, tube_z), (tube_inlet_x, -DIMS["tube_depth_m"], tube_z),
              (100, 180, 255), "outside air intake", 0)
        # 2. Through earth tubes (green, earth-cooled)
        arrow((tube_inlet_x, -DIMS["tube_depth_m"], tube_z),
              (tube_outlet_x, -DIMS["tube_depth_m"], tube_z),
              (80, 200, 120), "earth tube cooling (30m)", 5)
        # 3. Tube outlet → manifold → cellar (cyan, cooled air)
        arrow((tube_outlet_x, -DIMS["tube_depth_m"], tube_z),
              (tube_outlet_x + 1.5, DIMS["tube_outlet_height_m"], tube_z),
              (100, 220, 200), "outlet riser", 10)
        arrow((tube_outlet_x + 1.5, DIMS["tube_outlet_height_m"], tube_z),
              (cellar_x, cellar_y, 0),
              (100, 220, 200), "to cellar (vacuum pump)", 15)
        # 4. Cellar → plenum → house (orange, tempered air to house)
        arrow((cellar_x, cellar_y + 1, 0), (0, HOUSE["wall_height_m"] + 0.2, 0),
              (255, 180, 80), "conditioned air to house", 20)
        # 5. House → solar chimney exhaust (red, stale air out)
        arrow((0, HOUSE["wall_height_m"] + 1, -HOUSE["length_m"] / 2 * 0.3),
              (-HOUSE["width_m"] / 2 * 0.3, HOUSE["wall_height_m"] + DIMS["chimney_height_m"], HOUSE["length_m"] / 2 * 0.2),
              (255, 100, 80), "solar chimney exhaust", 25)
        # Legend
        lx = rect.x + 12; ly = rect.y + rect.h - 90
        legend = [
            ((100, 180, 255), "Outside air intake"),
            ((80, 200, 120), "Earth-tube heat exchange"),
            ((100, 220, 200), "Cooled air to cellar"),
            ((255, 180, 80), "Conditioned air to house"),
            ((255, 100, 80), "Exhaust via solar chimney"),
        ]
        panel(self.screen, lx, ly, 210, len(legend) * 16 + 24, alpha=220)
        self.screen.blit(self.fs.render("AIR FLOW (W toggle)", True, C_ACCENT), (lx + 8, ly + 6))
        for i, (col, txt) in enumerate(legend):
            pygame.draw.line(self.screen, col, (lx + 10, ly + 24 + i * 16 + 6), (lx + 30, ly + 24 + i * 16 + 6), 2)
            pygame.draw.polygon(self.screen, col, [(lx + 30, ly + 24 + i * 16 + 6), (lx + 26, ly + 24 + i * 16 + 3), (lx + 26, ly + 24 + i * 16 + 9)])
            self.screen.blit(self.fmicro.render(txt, True, C_TEXT), (lx + 36, ly + 24 + i * 16))
        # Dimension annotations
        dims = [
            ((-HOUSE["width_m"] / 2, 0, -HOUSE["length_m"] / 2),
             (HOUSE["width_m"] / 2, 0, -HOUSE["length_m"] / 2),
             "%.0f m" % HOUSE["width_m"]),
            ((HOUSE["width_m"] / 2, 0, -HOUSE["length_m"] / 2),
             (HOUSE["width_m"] / 2, 0, HOUSE["length_m"] / 2),
             "%.0f m" % HOUSE["length_m"]),
            ((tube_inlet_x, 0, tube_z), (tube_outlet_x, 0, tube_z),
             "%.0f m tubes" % DIMS["tube_length_m"]),
            ((cellar_x, 0, 0), (cellar_x, -DIMS["cellar_depth_m"] - DIMS["cellar_height_m"], 0),
             "%.1f m deep" % (DIMS["cellar_depth_m"] + DIMS["cellar_height_m"])),
        ]
        for p1, p2, txt in dims:
            sp = project(p1)
            ep = project(p2)
            if sp is None or ep is None: continue
            pygame.draw.line(self.screen, (180, 180, 200), sp, ep, 1)
            mx, my = (sp[0] + ep[0]) / 2, (sp[1] + ep[1]) / 2
            img = self.fmicro.render(txt, True, (200, 200, 220))
            bg = pygame.Surface((img.get_width() + 4, img.get_height() + 2), pygame.SRCALPHA)
            bg.fill((10, 14, 20, 180))
            self.screen.blit(bg, (mx - img.get_width() / 2 - 2, my - img.get_height() / 2 - 1))
            self.screen.blit(img, (mx - img.get_width() / 2, my - img.get_height() / 2))

    def draw_howitworks(self):
        w, h = 620, 560
        x = (self.W - w) // 2; y = (self.H - h) // 2
        panel(self.screen, x, y, w, h, alpha=245)
        pygame.draw.rect(self.screen, C_ACCENT, (x, y, w, h), 2, border_radius=6)
        self.screen.blit(self.fbig.render("HOW IT WORKS", True, C_ACCENT), (x + 20, y + 12))
        self.screen.blit(self.fs.render("Press O to close", True, C_TEXT_DIM), (x + w - 110, y + 22))
        steps = [
            ("1. OUTSIDE AIR INTAKE",
             "6 screened inlets with rain hoods at 0.8m above grade.",
             "Fresh outside air enters the earth-tube network.",
             (100, 180, 255)),
            ("2. EARTH-TUBE HEAT EXCHANGE",
             "6 x 30m HDPE tubes buried at 2.0m depth, 1.5m spacing.",
             "Air travels through 180m of buried tubes. Soil at 2m depth",
             "stays 8-14C year-round. Tubes cool air by 85% effectiveness.",
             (80, 200, 120)),
            ("3. VACUUM PUMP (cellar air replacement)",
             "120W pump runs 2 hours every 4 days, 95% air replacement.",
             "Draws earth-cooled tube air into the cellar, displacing",
             "stale air. Cellar stays at 4-10C with 92% RH passively.",
             (100, 220, 200)),
            ("4. FREE CELLAR (passive cold storage)",
             "4m x 3m x 2.4m = 28.8 m3, 2.0m below grade.",
             "No compressor. Troweled dirt walls on concrete + XPS.",
             "Runs at 4-10C depending on season, 92% RH passively.",
             "Stores 12 food types for 6-24 months at ideal conditions.",
             (180, 160, 100)),
            ("5. VENTILATION PLENUM (house fresh air)",
             "80W fan, 150 CFM, MERV-13 filtration, 0.5 ACH.",
             "Earth-cooled tube air is filtered and supplied to rooms",
             "via 4 supply ducts. 2 return ducts collect stale air.",
             (255, 180, 80)),
            ("6. SOLAR CHIMNEY (passive exhaust assist)",
             "4.0m height, 2.0m2 collector, buoyancy-driven updraft.",
             "Sun heats chimney top, creating negative pressure that",
             "passively exhausts stale air. Reduces fan energy use.",
             (255, 100, 80)),
            ("7. AC MODE (summer supplementary)",
             "800W, SEER 16, activates only above 27C ambient.",
             "Used only when earth-tube cooling is insufficient.",
             "Typically runs < 60 days/year in most climates.",
             (255, 200, 120)),
        ]
        yy = y + 56
        for title, spec, *desc_lines in steps:
            col = desc_lines[-1] if len(desc_lines) == 1 else (100, 180, 255)
            # Find color (last element if it's a tuple)
            color = (100, 180, 255)
            desc = []
            for d in desc_lines:
                if isinstance(d, tuple):
                    color = d
                else:
                    desc.append(d)
            pygame.draw.circle(self.screen, color, (x + 24, yy + 8), 5)
            pygame.draw.circle(self.screen, (10, 14, 20), (x + 24, yy + 8), 5, 1)
            self.screen.blit(self.fb.render(title, True, color), (x + 36, yy))
            yy += 24
            self.screen.blit(self.fmicro.render(spec, True, C_TEXT_DIM), (x + 36, yy))
            yy += 14
            for d in desc:
                self.screen.blit(self.fmicro.render(d, True, C_TEXT), (x + 36, yy))
                yy += 14
            yy += 8

    def draw_savings(self):
        sv = self.savings
        rect = self.view_rect()
        panel(self.screen, rect.x + 8, rect.y + 8, rect.w - 16, rect.h - 16, alpha=230)
        self.screen.blit(self.fbig.render("GLOBAL SAVINGS ANALYSIS", True, C_ACCENT), (rect.x + 24, rect.y + 20))
        yy = rect.y + 70
        # Big numbers -- total annual + total lifecycle + total CO2
        # Background cards for big numbers
        for bx, bw in [(rect.x + 16, 280), (rect.x + 312, 280), (rect.x + 608, 280), (rect.x + 904, 280)]:
            card = pygame.Surface((bw, 60), pygame.SRCALPHA)
            card.fill((20, 30, 45, 180))
            pygame.draw.rect(card, (50, 70, 95, 200), (0, 0, bw, 60), 1, border_radius=4)
            self.screen.blit(card, (bx, yy))
        self.screen.blit(self.fbig.render("$%.0f" % sv["annual_savings"], True, C_SAVINGS), (rect.x + 24, yy))
        self.screen.blit(self.font.render("TOTAL ANNUAL SAVINGS", True, C_TEXT_DIM), (rect.x + 24, yy + 38))
        self.screen.blit(self.fbig.render("$%.0f" % sv["lifecycle_savings"], True, C_SAVINGS), (rect.x + 320, yy))
        self.screen.blit(self.font.render("30-YEAR LIFECYCLE SAVINGS", True, C_TEXT_DIM), (rect.x + 320, yy + 38))
        self.screen.blit(self.fbig.render("%.1f t" % (sv["co2_savings_total_year"] / 1000), True, C_HEALTH), (rect.x + 616, yy))
        self.screen.blit(self.font.render("CO2 SAVED PER YEAR (energy + food)", True, C_TEXT_DIM), (rect.x + 616, yy + 38))
        self.screen.blit(self.fbig.render("%.0f%%" % sv["energy_savings_pct"], True, C_SAVINGS), (rect.x + 912, yy))
        self.screen.blit(self.font.render("ENERGY REDUCTION", True, C_TEXT_DIM), (rect.x + 912, yy + 38))
        yy += 80
        pygame.draw.line(self.screen, C_PANEL_HI, (rect.x + 16, yy), (rect.x + rect.w - 16, yy), 1); yy += 16
        # Savings breakdown by category
        self.screen.blit(self.fb.render("ANNUAL SAVINGS BREAKDOWN", True, C_ACCENT), (rect.x + 24, yy)); yy += 30
        col_x = [rect.x + 24, rect.x + 300, rect.x + 550, rect.x + 800]
        headers = ["Category", "This System", "Traditional", "Annual Savings"]
        for i, h in enumerate(headers):
            self.screen.blit(self.fs.render(h, True, C_TEXT_DIM), (col_x[i], yy))
        yy += 22
        cat_rows = [
            ("Energy (electricity)", "$%.0f" % sv["system_total_year"], "$%.0f" % sv["trad_total_year"], "$%.0f" % sv["annual_savings_energy"]),
            ("Food waste reduction", "$%.0f (%.0f%% waste)" % (FINANCE["avg_household_food_spent_year"] * FINANCE["food_waste_pct_cellar"] / 100, sv["food_waste_pct_cellar"]),
             "$%.0f (%.0f%% waste)" % (FINANCE["avg_household_food_spent_year"] * FINANCE["food_waste_pct_fridge"] / 100, sv["food_waste_pct_fridge"]),
             "$%.0f" % sv["annual_savings_food"]),
            ("Health (fresh air, filtration)", "$0 (included)", "$%.0f est." % sv["annual_savings_health"], "$%.0f" % sv["annual_savings_health"]),
            ("Water recovery (condensate)", "$%.0f" % sv["annual_savings_water"], "$0", "$%.0f" % sv["annual_savings_water"]),
            ("Solar chimney (passive vent)", "$%.0f" % sv["annual_savings_solar"], "$0", "$%.0f" % sv["annual_savings_solar"]),
            ("TOTAL", "$%.0f" % (sv["system_total_year"] + sv["annual_savings_water"] + sv["annual_savings_solar"]),
             "$%.0f" % (sv["trad_total_year"] + sv["annual_savings_food"] + sv["annual_savings_health"]),
             "$%.0f" % sv["annual_savings"]),
        ]
        cat_colors = [C_AIR_COOL, C_FOOD_CABBAGE, C_HEALTH, C_COND_TANK, C_SUN]
        cat_vals = [sv["annual_savings_energy"], sv["annual_savings_food"], sv["annual_savings_health"],
                    sv["annual_savings_water"], sv["annual_savings_solar"]]
        max_val = max(cat_vals) if cat_vals else 1
        for ri, row in enumerate(cat_rows):
            is_total = row[0] == "TOTAL"
            for i, val in enumerate(row):
                col = C_ACCENT if is_total else (C_SAVINGS if i == 3 else C_TEXT)
                self.screen.blit(self.fs.render(val, True, col), (col_x[i], yy))
            # Visual proportion bar for non-total rows
            if not is_total and ri < len(cat_vals):
                bar_x = col_x[3] + 180
                bar_w = 80
                frac = cat_vals[ri] / max_val if max_val > 0 else 0
                pygame.draw.rect(self.screen, C_PANEL_HI, (bar_x, yy + 4, bar_w, 8), border_radius=2)
                pygame.draw.rect(self.screen, cat_colors[ri], (bar_x, yy + 4, int(bar_w * frac), 8), border_radius=2)
            yy += 22
            if is_total:
                pygame.draw.line(self.screen, C_PANEL_HI, (rect.x + 16, yy), (rect.x + rect.w - 16, yy), 1)
            yy += 4
        yy += 12
        # Energy comparison table
        self.screen.blit(self.fb.render("ENERGY COMPARISON (kWh/year)", True, C_ACCENT), (rect.x + 24, yy)); yy += 30
        en_rows = [
            ("Vacuum pump vs refrigerator", "%.1f kWh ($%.0f)" % (sv["vacuum_kwh_year"], sv["vacuum_kwh_year"] * FINANCE["electricity_price_kwh"]),
             "%.0f kWh ($%.0f)" % (sv["trad_fridge_kwh_year"], sv["trad_fridge_kwh_year"] * FINANCE["electricity_price_kwh"]),
             "%.1f kWh ($%.0f)" % (sv["trad_fridge_kwh_year"] - sv["vacuum_kwh_year"], (sv["trad_fridge_kwh_year"] - sv["vacuum_kwh_year"]) * FINANCE["electricity_price_kwh"])),
            ("Vent fan vs AC circulation", "%.1f kWh ($%.0f)" % (sv["vent_fan_kwh_year"], sv["vent_fan_kwh_year"] * FINANCE["electricity_price_kwh"]),
             "(in AC total)", "-"),
            ("AC (summer) vs central AC", "%.1f kWh ($%.0f)" % (sv["ac_kwh_year"], sv["ac_kwh_year"] * FINANCE["electricity_price_kwh"]),
             "%.0f kWh ($%.0f)" % (sv["trad_ac_kwh_year"], sv["trad_ac_kwh_year"] * FINANCE["electricity_price_kwh"]),
             "%.1f kWh ($%.0f)" % (sv["trad_ac_kwh_year"] - sv["ac_kwh_year"], (sv["trad_ac_kwh_year"] - sv["ac_kwh_year"]) * FINANCE["electricity_price_kwh"])),
            ("TOTAL", "%.1f kWh ($%.0f)" % (sv["system_kwh_year"], sv["system_total_year"]),
             "%.0f kWh ($%.0f)" % (sv["trad_total_kwh_year"], sv["trad_total_year"]),
             "%.0f kWh ($%.0f, %.0f%%)" % (sv["energy_savings_kwh"], sv["annual_savings_energy"], sv["energy_savings_pct"])),
        ]
        for row in en_rows:
            is_total = row[0] == "TOTAL"
            for i, val in enumerate(row):
                col = C_ACCENT if is_total else (C_SAVINGS if i == 3 else C_TEXT)
                self.screen.blit(self.fs.render(val, True, col), (col_x[i], yy))
            yy += 22
            if is_total:
                pygame.draw.line(self.screen, C_PANEL_HI, (rect.x + 16, yy), (rect.x + rect.w - 16, yy), 1)
            yy += 4
        yy += 12
        # Health benefits
        self.screen.blit(self.fb.render("HEALTH BENEFITS", True, C_HEALTH), (rect.x + 24, yy)); yy += 30
        health_items = [
            ("Fresh air exchange", "%.1f ACH (ASHRAE 62.2 standard)" % HEALTH["fresh_air_ach"]),
            ("CO2 reduction", "-%.0f ppm vs sealed house (better cognition)" % HEALTH["co2_reduction_ppm"]),
            ("Particulate removal", "-%.0f%% (MERV-13 filtration)" % HEALTH["particulate_reduction_pct"]),
            ("VOC reduction", "-%.0f%% (fresh air dilution)" % HEALTH["volatile_organic_reduction_pct"]),
            ("Pathogen reduction", "-%.0f%% (lower airborne concentration)" % HEALTH["pathogen_reduction_pct"]),
            ("Humidity stability", "+%.0f%% improvement" % HEALTH["humidity_stability_pct"]),
            ("Sick days reduced", "-%.0f days/year (est. $%.0f saved)" % (HEALTH["sick_days_reduced_year"], sv["annual_savings_health"])),
            ("Sleep quality", "+%.0f%% (stable temp + fresh air)" % HEALTH["sleep_quality_improvement_pct"]),
        ]
        for lab, val in health_items:
            pygame.draw.circle(self.screen, C_HEALTH, (rect.x + 20, yy + 8), 4)
            pygame.draw.circle(self.screen, (10, 14, 20), (rect.x + 20, yy + 8), 4, 1)
            self.screen.blit(self.fs.render(lab, True, C_TEXT_DIM), (rect.x + 32, yy))
            self.screen.blit(self.fs.render(val, True, C_HEALTH), (rect.x + 300, yy)); yy += 22
        yy += 12
        # CO2 breakdown
        self.screen.blit(self.fb.render("CO2 EMISSIONS REDUCTION", True, C_HEALTH), (rect.x + 24, yy)); yy += 30
        co2_items = [
            ("Energy CO2 savings", "%.0f kg/year (%.1f t/year)" % (sv["co2_savings_year"], sv["co2_savings_year"] / 1000)),
            ("Food waste CO2 savings", "%.0f kg/year (%.1f t/year)" % (sv["food_co2_savings_year"], sv["food_co2_savings_year"] / 1000)),
            ("TOTAL CO2 SAVINGS", "%.0f kg/year (%.1f t/year) = %.0f t over 30 years" % (sv["co2_savings_total_year"], sv["co2_savings_total_year"] / 1000, sv["co2_savings_total_year"] / 1000 * 30)),
        ]
        for lab, val in co2_items:
            col = C_HEALTH if "TOTAL" in lab else C_TEXT
            self.screen.blit(self.fs.render(lab, True, C_TEXT_DIM), (rect.x + 24, yy))
            self.screen.blit(self.fs.render(val, True, col), (rect.x + 300, yy)); yy += 22
        yy += 12
        # Lifecycle
        self.screen.blit(self.fb.render("30-YEAR LIFECYCLE COST", True, C_ACCENT), (rect.x + 24, yy)); yy += 30
        lc_rows = [
            ("This system", "$%.0f install + $%.0f/yr x 30 = $%.0f" % (FINANCE["earth_tube_system_cost"], sv["system_total_year"], sv["system_lifecycle"])),
            ("Traditional", "$%.0f + $%.0f install + $%.0f/yr x 30 + replacements = $%.0f" % (FINANCE["traditional_ac_cost"], FINANCE["traditional_fridge_cost"], sv["trad_total_year"], sv["trad_lifecycle"])),
            ("Energy lifecycle savings", "$%.0f over 30 years" % sv["lifecycle_energy_savings"]),
            ("Total lifecycle savings (energy + food + health + water)", "$%.0f over 30 years" % sv["lifecycle_savings"]),
        ]
        for lab, val in lc_rows:
            col = C_SAVINGS if "savings" in lab.lower() else C_TEXT
            self.screen.blit(self.fs.render(lab, True, C_TEXT_DIM), (rect.x + 24, yy))
            self.screen.blit(self.fs.render(val, True, col), (rect.x + 500, yy)); yy += 22

    def draw_vent(self):
        sv = self.savings
        sim = self.sim
        rect = self.view_rect()
        panel(self.screen, rect.x + 8, rect.y + 8, rect.w - 16, rect.h - 16, alpha=230)
        self.screen.blit(self.fbig.render("VENTILATION BENEFITS", True, C_AIR_FRESH), (rect.x + 24, rect.y + 20))
        self.screen.blit(self.fs.render("Continuous fresh-air exchange through earth-tube network with MERV-13 filtration", True, C_TEXT_DIM), (rect.x + 24, rect.y + 56))
        yy = rect.y + 90
        # Big number cards
        for bx, bw in [(rect.x + 16, 220), (rect.x + 252, 220), (rect.x + 488, 220), (rect.x + 724, 220), (rect.x + 960, 220)]:
            card = pygame.Surface((bw, 60), pygame.SRCALPHA)
            card.fill((20, 30, 45, 180))
            pygame.draw.rect(card, (50, 70, 95, 200), (0, 0, bw, 60), 1, border_radius=4)
            self.screen.blit(card, (bx, yy))
        self.screen.blit(self.fbig.render("%.1f" % HEALTH["fresh_air_ach"], True, C_AIR_FRESH), (rect.x + 24, yy))
        self.screen.blit(self.font.render("AIR CHANGES / HOUR", True, C_TEXT_DIM), (rect.x + 24, yy + 38))
        self.screen.blit(self.fbig.render("%.0f%%" % HEALTH["particulate_reduction_pct"], True, C_HEALTH), (rect.x + 260, yy))
        self.screen.blit(self.font.render("PARTICULATE REMOVAL", True, C_TEXT_DIM), (rect.x + 260, yy + 38))
        self.screen.blit(self.fbig.render("%.0f" % HEALTH["co2_reduction_ppm"], True, C_AIR_COOL), (rect.x + 496, yy))
        self.screen.blit(self.font.render("CO2 REDUCTION (ppm)", True, C_TEXT_DIM), (rect.x + 496, yy + 38))
        self.screen.blit(self.fbig.render("%.0f" % DIMS["vent_fan_flow_cfm"], True, C_ACCENT), (rect.x + 732, yy))
        self.screen.blit(self.font.render("FRESH AIR FLOW (CFM)", True, C_TEXT_DIM), (rect.x + 732, yy + 38))
        self.screen.blit(self.fbig.render("MERV-13", True, C_FILTER), (rect.x + 968, yy))
        self.screen.blit(self.font.render("FILTER EFFICIENCY", True, C_TEXT_DIM), (rect.x + 968, yy + 38))
        yy += 80
        pygame.draw.line(self.screen, C_PANEL_HI, (rect.x + 16, yy), (rect.x + rect.w - 16, yy), 1); yy += 16

        col_w = (rect.w - 48) // 3
        c1x = rect.x + 16
        c2x = c1x + col_w + 8
        c3x = c2x + col_w + 8

        # --- Column 1: Airflow path diagram ---
        yy1 = yy
        self.screen.blit(self.fb.render("AIRFLOW PATH", True, C_AIR_FRESH), (c1x, yy1)); yy1 += 30
        airflow_steps = [
            ("OUTSIDE AIR", "%.0fC ambient" % sim.ambient_c, C_AIR_WARM if sim.season == "summer" else C_AIR_COOL),
            ("INLET SCREEN", "rain hood + insect screen", C_INLET_SCREEN),
            ("EARTH TUBES", "30m buried at 2m depth", C_TUBE),
            ("SOIL HEAT EXCH.", "85%% eff -> %.1fC outlet" % sim.tube_outlet_c, C_AIR_COOL),
            ("MERV-13 FILTER", "85%% particle removal", C_FILTER),
            ("PLENUM + DAMPER", "mixing chamber", C_PLENUM),
            ("SUPPLY DUCTS", "4 x 150mm to rooms", C_DUCT),
            ("HOUSE LIVING SPACE", "%.1fC, 0.5 ACH" % sim.house_temp_c, C_AIR_FRESH),
            ("RETURN DUCTS", "2 x 200mm from rooms", C_DUCT_RET),
            ("SOLAR CHIMNEY", "passive exhaust assist", C_CHIMNEY_TOP),
        ]
        for i, (name, detail, col) in enumerate(airflow_steps):
            step_y = yy1 + i * 36
            # Box for each step
            box_h = 30
            pygame.draw.rect(self.screen, (20, 30, 45), (c1x, step_y, col_w - 8, box_h), border_radius=4)
            pygame.draw.rect(self.screen, col, (c1x, step_y, 4, box_h), border_radius=2)
            self.screen.blit(self.fs.render(name, True, col), (c1x + 10, step_y + 4))
            self.screen.blit(self.fmicro.render(detail, True, C_TEXT_DIM), (c1x + 10, step_y + 16))
            # Arrow between steps
            if i < len(airflow_steps) - 1:
                ax = c1x + (col_w - 8) // 2
                pygame.draw.polygon(self.screen, C_AIRFLOW, [(ax - 4, step_y + box_h + 1), (ax + 4, step_y + box_h + 1), (ax, step_y + box_h + 5)])

        # --- Column 2: Health benefits ---
        yy2 = yy
        self.screen.blit(self.fb.render("HEALTH BENEFITS", True, C_HEALTH), (c2x, yy2)); yy2 += 30
        health_items = [
            ("Fresh air exchange", "%.1f ACH (ASHRAE 62.2)" % HEALTH["fresh_air_ach"], C_AIR_FRESH),
            ("CO2 reduction", "-%.0f ppm vs sealed house" % HEALTH["co2_reduction_ppm"], C_AIR_COOL),
            ("Particulate removal", "-%.0f%% (MERV-13)" % HEALTH["particulate_reduction_pct"], C_HEALTH),
            ("VOC reduction", "-%.0f%% (dilution)" % HEALTH["volatile_organic_reduction_pct"], C_HEALTH),
            ("Pathogen reduction", "-%.0f%% (airborne)" % HEALTH["pathogen_reduction_pct"], C_HEALTH),
            ("Humidity stability", "+%.0f%% improvement" % HEALTH["humidity_stability_pct"], C_AIR_COOL),
            ("Sick days reduced", "-%.0f days/yr ($%.0f saved)" % (HEALTH["sick_days_reduced_year"], sv["annual_savings_health"]), C_HEALTH),
            ("Sleep quality", "+%.0f%% (stable temp)" % HEALTH["sleep_quality_improvement_pct"], C_HEALTH),
        ]
        for lab, val, col in health_items:
            pygame.draw.circle(self.screen, col, (c2x + 8, yy2 + 8), 4)
            pygame.draw.circle(self.screen, (10, 14, 20), (c2x + 8, yy2 + 8), 4, 1)
            self.screen.blit(self.fs.render(lab, True, C_TEXT_DIM), (c2x + 20, yy2))
            self.screen.blit(self.fmicro.render(val, True, col), (c2x + 20, yy2 + 14))
            yy2 += 30
        yy2 += 8
        # Health cost savings bar
        self.screen.blit(self.fs.render("HEALTH COST SAVINGS", True, C_TEXT_DIM), (c2x, yy2))
        bar(self.screen, self.fmicro, c2x, yy2 + 16, col_w - 8, 12,
            clamp(sv["annual_savings_health"] / 1000.0),
            C_HEALTH, "Health/yr", "$%.0f/yr" % sv["annual_savings_health"])
        yy2 += 40
        # Filter specs
        self.screen.blit(self.fb.render("FILTER SPECIFICATION", True, C_FILTER), (c2x, yy2)); yy2 += 28
        filter_items = [
            ("MERV rating", "%d (minimum efficiency reporting value)" % DIMS["filter_merv"]),
            ("Filter count", "%d x %.0fmm x %.0fmm x %.0fmm" % (DIMS["filter_count"], DIMS["filter_w_m"]*1000, DIMS["filter_h_m"]*1000, DIMS["filter_d_m"]*1000)),
            ("Particle efficiency", "%.0f%% (0.3-1.0 micron)" % (VENT["filter_efficiency"] * 100)),
            ("Replacement", "Every 3-6 months (check pressure drop)"),
            ("Captures", "Pollen, dust, bacteria, mold spores, pet dander"),
        ]
        for lab, val in filter_items:
            self.screen.blit(self.fmicro.render(lab, True, C_FILTER), (c2x, yy2))
            self.screen.blit(self.fmicro.render(val, True, C_TEXT_DIM), (c2x + 120, yy2))
            yy2 += 18

        # --- Column 3: Seasonal performance + airflow stats ---
        yy3 = yy
        self.screen.blit(self.fb.render("SEASONAL PERFORMANCE", True, C_ACCENT), (c3x, yy3)); yy3 += 30
        seasons_data = [
            ("Summer", AMBIENT_SUMMER_C, SOIL_TEMP_SUMMER_C, EARTH_TUBE["effectiveness_summer"], C_AIR_WARM),
            ("Winter", AMBIENT_WINTER_C, SOIL_TEMP_WINTER_C, EARTH_TUBE["effectiveness_winter"], C_AIR_COOL),
            ("Spring", AMBIENT_SPRING_C, SOIL_TEMP_ANNUAL_C, (EARTH_TUBE["effectiveness_summer"] + EARTH_TUBE["effectiveness_winter"]) / 2, C_AIR_FRESH),
        ]
        for name, amb, soil, eff, col in seasons_data:
            outlet = earth_tube_outlet_temp(amb, soil, eff)
            delta = amb - outlet
            self.screen.blit(self.fs.render(name, True, col), (c3x, yy3))
            self.screen.blit(self.fmicro.render("Ambient: %.0fC -> Outlet: %.1fC (dT=%.1fC)" % (amb, outlet, delta), True, C_TEXT_DIM), (c3x + 70, yy3 + 2))
            yy3 += 20
            # Temperature bar showing cooling
            bar_w = col_w - 80
            frac = clamp(abs(delta) / 25.0)
            bar(self.screen, self.fmicro, c3x + 70, yy3, bar_w, 10, frac, col, "dT", "%.1fC" % delta)
            yy3 += 24
        yy3 += 8

        # Vent fan power
        self.screen.blit(self.fb.render("VENTILATION ENERGY", True, C_ACCENT), (c3x, yy3)); yy3 += 30
        vent_items = [
            ("Vent fan power", "%.0f W continuous" % DIMS["vent_fan_watts"]),
            ("Air flow rate", "%.0f CFM (%.0f m3/h)" % (DIMS["vent_fan_flow_cfm"], DIMS["vent_fan_flow_cfm"] * 1.699)),
            ("Annual energy", "%.1f kWh ($%.0f/yr)" % (sv["vent_fan_kwh_year"], sv["vent_fan_kwh_year"] * FINANCE["electricity_price_kwh"])),
            ("Solar chimney savings", "$%.0f/yr (passive assist)" % sv["annual_savings_solar"]),
            ("Condensate recovered", "%.0f L/day summer (irrigation)" % (EARTH_TUBE["condensate_summer_l_day"] * DIMS["tube_count"])),
        ]
        for lab, val in vent_items:
            self.screen.blit(self.fmicro.render(lab, True, C_TEXT_DIM), (c3x, yy3))
            self.screen.blit(self.fmicro.render(val, True, C_AIR_FRESH), (c3x + 140, yy3))
            yy3 += 18
        yy3 += 10

        # Air quality comparison
        self.screen.blit(self.fb.render("AIR QUALITY vs TYPICAL HOME", True, C_HEALTH), (c3x, yy3)); yy3 += 30
        aq_items = [
            ("CO2 level", "1200 ppm", "850 ppm", C_AIR_COOL),
            ("Particulates (PM2.5)", "12 ug/m3", "2 ug/m3", C_HEALTH),
            ("VOCs", "450 ppb", "270 ppb", C_HEALTH),
            ("Fresh air", "0.1 ACH (leaky)", "0.5 ACH (controlled)", C_AIR_FRESH),
            ("Filter", "None (furnace filter)", "MERV-13 (85%%)", C_FILTER),
        ]
        col_x3 = [c3x, c3x + 120, c3x + 260]
        for i, h in enumerate(["Metric", "Typical Home", "This System"]):
            self.screen.blit(self.fmicro.render(h, True, C_TEXT_DIM), (col_x3[i], yy3))
        yy3 += 18
        for metric, typ, ours, col in aq_items:
            self.screen.blit(self.fmicro.render(metric, True, C_TEXT_DIM), (col_x3[0], yy3))
            self.screen.blit(self.fmicro.render(typ, True, C_BAD), (col_x3[1], yy3))
            self.screen.blit(self.fmicro.render(ours, True, col), (col_x3[2], yy3))
            yy3 += 18

    def draw_food(self):
        opt = self.optimizer
        rect = self.view_rect()
        panel(self.screen, rect.x + 8, rect.y + 8, rect.w - 16, rect.h - 16, alpha=230)
        if opt is None:
            self.screen.blit(self.fbig.render("FOOD PRESERVATION OPTIMIZER", True, C_ACCENT), (rect.x + 24, rect.y + 20))
            self.screen.blit(self.font.render("Initializing... (running baseline simulations)", True, C_TEXT_DIM), (rect.x + 24, rect.y + 70))
            return
        self.screen.blit(self.fbig.render("FOOD PRESERVATION OPTIMIZER", True, C_ACCENT), (rect.x + 24, rect.y + 20))
        self.screen.blit(self.fs.render("12 food types x 365-day simulation x Monte Carlo parameter search", True, C_TEXT_DIM), (rect.x + 24, rect.y + 52))
        col_w = (rect.w - 48) // 3
        c1x = rect.x + 16
        c2x = c1x + col_w + 8
        c3x = c2x + col_w + 8
        # --- Column 1: Food quality bars (optimized vs default vs fridge) ---
        yy = rect.y + 80
        bp = opt.best_params
        self.screen.blit(self.fb.render("OPTIMIZED CELLAR (%.0fC, %.0f%% RH)" % (bp["temp_c"], bp["humidity_pct"]), True, C_GOOD), (c1x, yy)); yy += 24
        if opt.best_food_results:
            for name, quality, days, spoiled, days_rem in opt.best_food_results["foods"]:
                col = FOOD_COLORS.get(name, C_TEXT)
                fill = quality if not spoiled else max(0.02, days / 365.0)
                qcol = C_GOOD if quality > 0.6 else (C_WARN if quality > 0.3 else C_BAD)
                if spoiled:
                    qcol = C_WARN if days > 180 else C_BAD
                self.screen.blit(self.fmicro.render(name, True, C_TEXT), (c1x, yy))
                bar_w = col_w - 110
                bar_label = "%.0f%%" % (quality * 100) if not spoiled else "%dd" % days
                bar(self.screen, self.fmicro, c1x + 70, yy + 2, bar_w, 12, fill, qcol, name, bar_label)
                if spoiled:
                    tag = "spoiled %dd" % days
                elif days_rem >= 60:
                    tag = "%.0fmo left" % (days_rem / 30.0)
                else:
                    tag = "%.0fd left" % days_rem
                self.screen.blit(self.fmicro.render(tag, True, qcol), (c1x + 70 + bar_w + 4, yy))
                yy += 17
        yy += 8
        self.screen.blit(self.fs.render("DEFAULT CELLAR (6C, 92% RH):", True, C_TEXT_DIM), (c1x, yy)); yy += 20
        if opt.default_food_results:
            for name, quality, days, spoiled, days_rem in opt.default_food_results["foods"]:
                col = FOOD_COLORS.get(name, C_TEXT)
                fill = quality if not spoiled else max(0.02, days / 365.0)
                qcol = C_GOOD if quality > 0.6 else (C_WARN if quality > 0.3 else C_BAD)
                if spoiled:
                    qcol = C_WARN if days > 180 else C_BAD
                self.screen.blit(self.fmicro.render(name, True, C_TEXT_DIM), (c1x, yy))
                bar_w = col_w - 110
                bar_label = "%.0f%%" % (quality * 100) if not spoiled else "%dd" % days
                bar(self.screen, self.fmicro, c1x + 70, yy + 2, bar_w, 12, fill, qcol, name, bar_label)
                if spoiled:
                    tag = "spoiled %dd" % days
                elif days_rem >= 60:
                    tag = "%.0fmo" % (days_rem / 30.0)
                else:
                    tag = "%.0fd" % days_rem
                self.screen.blit(self.fmicro.render(tag, True, qcol), (c1x + 70 + bar_w + 4, yy))
                yy += 17
        yy += 8
        self.screen.blit(self.fs.render("REFRIGERATOR (4C, 35% RH):", True, C_TEXT_DIM), (c1x, yy)); yy += 20
        if opt.fridge_food_results:
            for name, quality, days, spoiled, days_rem in opt.fridge_food_results["foods"]:
                col = FOOD_COLORS.get(name, C_TEXT)
                fill = quality if not spoiled else max(0.02, days / 365.0)
                qcol = C_GOOD if quality > 0.6 else (C_WARN if quality > 0.3 else C_BAD)
                if spoiled:
                    qcol = C_WARN if days > 120 else C_BAD
                self.screen.blit(self.fmicro.render(name, True, C_TEXT_DIM), (c1x, yy))
                bar_w = col_w - 110
                bar_label = "%.0f%%" % (quality * 100) if not spoiled else "%dd" % days
                bar(self.screen, self.fmicro, c1x + 70, yy + 2, bar_w, 12, fill, qcol, name, bar_label)
                if spoiled:
                    tag = "spoiled %dd" % days
                elif days_rem >= 60:
                    tag = "%.0fmo" % (days_rem / 30.0)
                else:
                    tag = "%.0fd" % days_rem
                self.screen.blit(self.fmicro.render(tag, True, qcol), (c1x + 70 + bar_w + 4, yy))
                yy += 17
        # --- Column 2: Optimization convergence chart ---
        yy = rect.y + 80
        self.screen.blit(self.fb.render("OPTIMIZATION CONVERGENCE", True, C_ACCENT), (c2x, yy)); yy += 28
        self.screen.blit(self.fs.render("Iterations: %d" % opt.iterations, True, C_TEXT), (c2x, yy)); yy += 22
        self.screen.blit(self.fs.render("Batch size: %d/sim  (G: +5  D: -5)" % self.opt_batch_size, True, C_TEXT_DIM), (c2x, yy)); yy += 22
        self.screen.blit(self.fs.render("F: restart optimizer", True, C_TEXT_DIM), (c2x, yy)); yy += 28
        chart_w = col_w - 16
        chart_h = 180
        chart_x = c2x
        chart_y = yy
        pygame.draw.rect(self.screen, C_PANEL_HI, (chart_x, chart_y, chart_w, chart_h), 1)
        # Grid lines for convergence chart
        for gy in range(1, 4):
            gy_pos = chart_y + chart_h * gy // 4
            pygame.draw.line(self.screen, (30, 40, 55), (chart_x, gy_pos), (chart_x + chart_w, gy_pos), 1)
        if len(opt.history) > 2:
            hist = opt.history
            n = len(hist)
            min_v = opt.default_score * 0.9
            max_v = max(opt.best_score, opt.fridge_score) * 1.05
            rng = max_v - min_v
            if rng < 1: rng = 1
            pts = []
            for i, v in enumerate(hist):
                px = chart_x + int(i / max(1, n - 1) * chart_w)
                py = chart_y + chart_h - int((v - min_v) / rng * chart_h)
                pts.append((px, py))
            if len(pts) > 1:
                pygame.draw.lines(self.screen, C_GOOD, False, pts, 2)
            fridge_y = chart_y + chart_h - int((opt.fridge_score - min_v) / rng * chart_h)
            pygame.draw.line(self.screen, C_WARN, (chart_x, fridge_y), (chart_x + chart_w, fridge_y), 1)
            self.screen.blit(self.fmicro.render("fridge", True, C_WARN), (chart_x + 4, fridge_y - 14))
        yy = chart_y + chart_h + 12
        self.screen.blit(self.fs.render("Best score: %.0f food-quality-days" % opt.best_score, True, C_GOOD), (c2x, yy)); yy += 22
        self.screen.blit(self.fs.render("vs default: +%.1f%%" % opt.improvement_pct, True, C_SAVINGS), (c2x, yy)); yy += 22
        self.screen.blit(self.fs.render("vs fridge: +%.1f%%" % opt.vs_fridge_pct, True, C_SAVINGS), (c2x, yy)); yy += 22
        self.screen.blit(self.fs.render("Room temp score: %.0f (baseline)" % opt.room_score, True, C_TEXT_DIM), (c2x, yy)); yy += 28
        # --- Column 3: Optimal parameters + comparison ---
        yy = rect.y + 80
        self.screen.blit(self.fb.render("OPTIMAL CELLAR PARAMETERS", True, C_ACCENT), (c3x, yy)); yy += 28
        bp = opt.best_params
        param_labels = [
            ("Temperature", "%.1f C" % bp["temp_c"], C_GOOD),
            ("Humidity", "%.1f%% RH" % bp["humidity_pct"], C_GOOD),
            ("Vacuum cycle", "every %.1f days" % bp["vacuum_days"], C_GOOD),
            ("Vacuum duration", "%.1f hours" % bp["vacuum_hours"], C_GOOD),
            ("Air replacement", "%.1f%%" % (bp["replacement_frac"] * 100), C_GOOD),
        ]
        for lab, val, col in param_labels:
            self.screen.blit(self.fs.render(lab, True, C_TEXT_DIM), (c3x, yy))
            self.screen.blit(self.fs.render(val, True, col), (c3x + 160, yy)); yy += 22
        yy += 12
        self.screen.blit(self.fb.render("COMPARISON (365-day score)", True, C_ACCENT), (c3x, yy)); yy += 28
        comp = [
            ("Optimized cellar", opt.best_score, C_GOOD),
            ("Default cellar", opt.default_score, C_TEXT),
            ("Refrigerator", opt.fridge_score, C_WARN),
            ("Room temp", opt.room_score, C_BAD),
        ]
        for lab, score, col in comp:
            self.screen.blit(self.fs.render(lab, True, C_TEXT_DIM), (c3x, yy))
            bar_w = col_w - 200
            frac = score / max(1, opt.best_score)
            bar(self.screen, self.fs, c3x + 140, yy + 2, bar_w, 14, frac, col, lab, "%.0f" % score)
            self.screen.blit(self.fmicro.render("%.0f" % score, True, col), (c3x + 140 + bar_w + 4, yy))
            yy += 22
        yy += 12
        if opt.best_food_results and opt.fridge_food_results:
            self.screen.blit(self.fb.render("FOOD LONGEVITY (cellar vs fridge)", True, C_GOOD), (c3x, yy)); yy += 24
            self.screen.blit(self.fmicro.render("Food", True, C_TEXT_DIM), (c3x, yy))
            self.screen.blit(self.fmicro.render("Max", True, C_TEXT_DIM), (c3x + 70, yy))
            self.screen.blit(self.fmicro.render("Cellar", True, C_GOOD), (c3x + 120, yy))
            self.screen.blit(self.fmicro.render("Fridge", True, C_WARN), (c3x + 200, yy))
            yy += 16
            bf = {n: (q, d, s, dr) for n, q, d, s, dr in opt.best_food_results["foods"]}
            ff = {n: (q, d, s, dr) for n, q, d, s, dr in opt.fridge_food_results["foods"]}
            for name in FOOD_NAMES:
                ft = FOOD_TYPES[name]
                max_shelf = ft[2]
                col = FOOD_COLORS.get(name, C_TEXT)
                self.screen.blit(self.fmicro.render(name, True, col), (c3x, yy))
                self.screen.blit(self.fmicro.render("%.0fmo" % (max_shelf / 30.0), True, C_TEXT_DIM), (c3x + 70, yy))
                # Cellar result
                if name in bf:
                    q, d, s, dr = bf[name]
                    if s:
                        tag = "%dd" % d
                        tcol = C_WARN if d > 180 else C_BAD
                    elif dr >= 60:
                        tag = "%.0fmo" % (dr / 30.0)
                        tcol = C_GOOD
                    else:
                        tag = "%.0fd" % dr
                        tcol = C_WARN
                    self.screen.blit(self.fmicro.render(tag, True, tcol), (c3x + 120, yy))
                # Fridge result
                if name in ff:
                    q, d, s, dr = ff[name]
                    if s:
                        tag = "%dd" % d
                        tcol = C_BAD
                    elif dr >= 60:
                        tag = "%.0fmo" % (dr / 30.0)
                        tcol = C_GOOD
                    else:
                        tag = "%.0fd" % dr
                        tcol = C_WARN
                    self.screen.blit(self.fmicro.render(tag, True, tcol), (c3x + 200, yy))
                yy += 15
        yy += 8
        if opt.best_food_results:
            self.screen.blit(self.fb.render("ETHYLENE / CO2", True, C_ACCENT), (c3x, yy)); yy += 28
            self.screen.blit(self.fs.render("Peak ethylene: %.0f ppm" % opt.best_food_results["ethylene_peak"], True, C_TEXT), (c3x, yy)); yy += 22
            self.screen.blit(self.fs.render("Peak CO2: %.0f ppm" % opt.best_food_results["co2_peak"], True, C_TEXT), (c3x, yy)); yy += 22
        # --- Bottom: food quality over time chart ---
        chart_y2 = rect.y + rect.h - 200
        chart_w2 = rect.w - 48
        chart_h2 = 160
        self.screen.blit(self.fb.render("AVG FOOD QUALITY OVER TIME (% of initial)", True, C_ACCENT), (rect.x + 24, chart_y2 - 24))
        pygame.draw.rect(self.screen, C_PANEL_HI, (rect.x + 16, chart_y2, chart_w2, chart_h2), 1)
        # Grid lines at 25%, 50%, 75%
        for pct in [25, 50, 75]:
            gy_pos = chart_y2 + chart_h2 - int(pct / 100.0 * chart_h2)
            pygame.draw.line(self.screen, (30, 40, 55), (rect.x + 16, gy_pos), (rect.x + 16 + chart_w2, gy_pos), 1)
            self.screen.blit(self.fmicro.render("%d%%" % pct, True, C_TEXT_DIM), (rect.x + 16 + chart_w2 + 2, gy_pos - 6))
        for gx in range(1, 6):
            gx_pos = rect.x + 16 + chart_w2 * gx // 6
            pygame.draw.line(self.screen, (30, 40, 55), (gx_pos, chart_y2), (gx_pos, chart_y2 + chart_h2), 1)
        # X-axis day labels
        for d, label in [(0, "Day 0"), (73, "Day 73"), (146, "Day 146"), (219, "Day 219"), (292, "Day 292"), (365, "Day 365")]:
            lx = rect.x + 16 + int(d / 365 * chart_w2)
            self.screen.blit(self.fmicro.render(label, True, C_TEXT_DIM), (lx - 20, chart_y2 + chart_h2 + 4))
        sims = [("optimized cellar", opt.best_sim, C_GOOD), ("default cellar", opt.default_sim, C_TEXT), ("fridge", opt.fridge_sim, C_WARN)]
        n_foods = len(FOOD_NAMES)
        for label, sim, col in sims:
            if sim is None or not sim.daily_qd:
                continue
            n = len(sim.daily_qd)
            pts = []
            for i, qd in enumerate(sim.daily_qd):
                avg_pct = qd / n_foods  # average quality fraction (0-1)
                px = rect.x + 16 + int(i / max(1, n - 1) * chart_w2)
                py = chart_y2 + chart_h2 - int(avg_pct * chart_h2)
                pts.append((px, py))
            if len(pts) > 1:
                pygame.draw.lines(self.screen, col, False, pts, 2)
        self.screen.blit(self.fmicro.render("optimized cellar", True, C_GOOD), (rect.x + 24, chart_y2 + 4))
        self.screen.blit(self.fmicro.render("default cellar", True, C_TEXT), (rect.x + 150, chart_y2 + 4))
        self.screen.blit(self.fmicro.render("fridge (4C, 35% RH)", True, C_WARN), (rect.x + 270, chart_y2 + 4))

    def draw_checklist(self):
        w, h = 560, 640
        x = (self.W - w) // 2; y = (self.H - h) // 2
        panel(self.screen, x, y, w, h, alpha=245)
        pygame.draw.rect(self.screen, C_ACCENT, (x, y, w, h), 2, border_radius=6)
        self.screen.blit(self.fbig.render("VERIFICATION CHECKLIST", True, C_ACCENT), (x + 20, y + 12))
        self.screen.blit(self.fs.render("V or click outside to close", True, C_TEXT_DIM), (x + 20, y + 48))
        items = [
            ("Earth-tube heat exchanger network", "%d tubes, %.0f m each, buried %.1f m" % (DIMS["tube_count"], DIMS["tube_length_m"], DIMS["tube_depth_m"])),
            ("Free cellar (passive cold storage)", "%.0f m3, target %.0f C, %.0f%% RH" % (DIMS["cellar_volume_m3"], CELLAR["target_temp_c"], CELLAR["target_humidity_pct"])),
            ("Vacuum pump air replacement", "%.0f CFM, every %.0f days, %.0f%% replacement" % (DIMS["vacuum_pump_flow_cfm"], DIMS["vacuum_cycle_days"], CELLAR["vacuum_replacement_frac"] * 100)),
            ("Whole-house ventilation", "%.0f CFM, %.1f ACH, %.0f W fan" % (DIMS["vent_fan_flow_cfm"], HOUSE["air_changes_hr"], DIMS["vent_fan_watts"])),
            ("MERV-13 air filtration", "%d filters, %.0f%% particle removal" % (DIMS["filter_count"], VENT["filter_efficiency"] * 100)),
            ("AC mode (summer supplementary)", "%.0f W, SEER %.0f, activates > %.0f C" % (AC_MODE["power_consumption_w"], AC_MODE["seer"], AC_MODE["activation_temp_c"])),
            ("Solar chimney (passive assist)", "%.1f m height, %.1f m2 collector" % (DIMS["chimney_height_m"], DIMS["chimney_collector_m2"])),
            ("Condensate management", "%.0f L tank, %.0f L/day summer" % (DIMS["condensate_tank_l"], EARTH_TUBE["condensate_summer_l_day"] * DIMS["tube_count"])),
            ("Energy savings", "%.0f%% reduction, $%.0f/year" % (self.savings["energy_savings_pct"], self.savings["annual_savings_energy"])),
            ("Food waste reduction", "%.0f%% -> %.0f%% spoilage, $%.0f/year saved" % (self.savings["food_waste_pct_fridge"], self.savings["food_waste_pct_cellar"], self.savings["annual_savings_food"])),
            ("Health benefits", "CO2 -%.0f ppm, -%.0f sick days, $%.0f/yr" % (HEALTH["co2_reduction_ppm"], HEALTH["sick_days_reduced_year"], self.savings["annual_savings_health"])),
            ("Water + solar chimney savings", "$%.0f/yr (condensate + passive vent)" % (self.savings["annual_savings_water"] + self.savings["annual_savings_solar"])),
            ("Total annual savings (global)", "$%.0f/year (energy + food + health + water + solar)" % self.savings["annual_savings"]),
            ("CO2 emissions reduction", "%.1f t/year (%.1f energy + %.1f food waste)" % (self.savings["co2_savings_total_year"] / 1000, self.savings["co2_savings_year"] / 1000, self.savings["food_co2_savings_year"] / 1000)),
            ("30-year lifecycle savings", "$%.0f total" % self.savings["lifecycle_savings"]),
            ("To-scale 3D model + inspector", "real SI dimensions, hover/click, 4 views"),
            ("Food preservation simulation", "12 foods, Q10 kinetics, Monte Carlo optimizer"),
        ]
        yy = y + 72
        for name, detail in items:
            pygame.draw.circle(self.screen, C_GOOD, (x + 28, yy + 6), 5)
            self.screen.blit(self.fs.render("[x] " + name, True, C_TEXT), (x + 42, yy))
            self.screen.blit(self.fmicro.render(detail, True, C_TEXT_DIM), (x + 42, yy + 16))
            yy += 30
        self._preview_hitboxes["checklist_close"] = pygame.Rect(0, 0, self.W, self.H)

    def draw_help(self):
        w, h = 560, 520
        x = (self.W - w) // 2; y = (self.H - h) // 2
        panel(self.screen, x, y, w, h, alpha=240)
        self.screen.blit(self.fb.render("CONTROLS", True, C_ACCENT), (x + 20, y + 16))
        lines = [
            "TAB            cycle SYSTEM / CELLAR / TUBES / SAVINGS / VENT / FOOD",
            "mouse drag     orbit the model",
            "right-drag     pan     mouse wheel  zoom (scrolls info panel)",
            "click part     pin it in the inspector (left sidebar)",
            "click outside  close any open overlay",
            "1 2 3 4        full / exploded / assembly / section-cut",
            "E              quick exploded toggle",
            "X              cross-section half-cut toggle",
            "L              toggle part labels",
            "W              toggle air flow arrows",
            "O              how it works (system explanation)",
            "R              reset the camera",
            "[  ]           step the assembly build",
            "A / C          assemble all / clear",
            "S              cycle season (summer/winter/spring)",
            "V              verification checklist overlay",
            "I              full informational specification",
            "  up/dn/wheel  scroll info   pgup/pgdn  page   home/end  top/bottom",
            "F11            toggle fullscreen     window is resizable",
            "H              this help     ESC / Q  quit",
            "",
            "FOOD MODE:",
            "F              restart optimizer from scratch",
            "G / D          increase / decrease batch size per frame",
        ]
        for i, ln in enumerate(lines):
            self.screen.blit(self.font.render(ln, True, C_TEXT), (x + 24, y + 52 + i * 22))

    def draw_info(self):
        w, h = 760, self.H - 90
        x = (self.W - w) // 2; y = 50
        panel(self.screen, x, y, w, h, alpha=244)
        self.screen.blit(self.fb.render("FREE CELLAR HVAC -- FULL SPECIFICATION", True, C_ACCENT), (x + 20, y + 14))
        self.screen.blit(self.fs.render("scroll: wheel / up/down / pgup-pgdn   close: I", True, C_TEXT_DIM), (x + w - 320, y + 20))
        clip = pygame.Rect(x + 16, y + 46, w - 32, h - 60)
        self.screen.set_clip(clip)
        yy = y + 50 - self.info_scroll; maxpx = w - 60; total = 0
        for head, lines in self.info_sections:
            if y + 30 < yy < y + h: self.screen.blit(self.fb.render(head, True, C_H2), (x + 24, yy))
            yy += 26; total += 26
            for ln in lines:
                for wl in wrap_text(self.font, ln, maxpx):
                    if y + 30 < yy < y + h: self.screen.blit(self.font.render(wl, True, C_TEXT), (x + 30, yy))
                    yy += 20; total += 20
            yy += 12; total += 12
        self.screen.set_clip(None)
        self.info_scroll = max(0, min(self.info_scroll, max(0, total - (h - 70))))
        # Scrollbar indicator
        if total > h - 70:
            sb_x = x + w - 12
            sb_h = h - 60
            pygame.draw.rect(self.screen, (40, 50, 65), (sb_x, y + 46, 6, sb_h), 1, border_radius=3)
            thumb_h = max(20, int(sb_h * (h - 70) / total))
            thumb_y = y + 46 + int((sb_h - thumb_h) * self.info_scroll / max(1, total - (h - 70)))
            pygame.draw.rect(self.screen, C_ACCENT, (sb_x, thumb_y, 6, thumb_h), border_radius=3)

    def run(self):
        _print_banner()
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            dt = min(dt, 0.05)
            self.handle_events(dt)
            self.update(dt)
            self.draw()
        pygame.quit()


def _print_banner():
    sv = calculate_savings()
    print("=" * 70)
    print(" FreeCellarHVAC  --  GEOTHERMAL EARTH-TUBE CELLAR + HOUSE VENTILATION")
    print("=" * 70)
    print(" Modes (TAB):  SYSTEM  |  CELLAR  |  TUBES  |  SAVINGS  |  VENT  |  FOOD")
    print(" Earth tubes:  %d x %.0f m buried at %.1f m depth" % (DIMS["tube_count"], DIMS["tube_length_m"], DIMS["tube_depth_m"]))
    print(" Free cellar:  %.1f m3 passive cold storage (no compressor)" % DIMS["cellar_volume_m3"])
    print(" Vacuum pump:  %.0f W, replaces air every %.0f days" % (DIMS["vacuum_pump_watts"], DIMS["vacuum_cycle_days"]))
    print("-" * 70)
    print(" GLOBAL SAVINGS (annual):")
    print("  Energy:      $%.0f/yr  (%.0f kWh, %.0f%% reduction)" % (sv["annual_savings_energy"], sv["energy_savings_kwh"], sv["energy_savings_pct"]))
    print("  Food waste:  $%.0f/yr  (%.0f%% -> %.0f%% spoilage)" % (sv["annual_savings_food"], sv["food_waste_pct_fridge"], sv["food_waste_pct_cellar"]))
    print("  Health:      $%.0f/yr  (-%.0f sick days, fresh air)" % (sv["annual_savings_health"], HEALTH["sick_days_reduced_year"]))
    print("  Water:       $%.0f/yr  (condensate recovery)" % sv["annual_savings_water"])
    print("  Solar:       $%.0f/yr  (passive chimney vent)" % sv["annual_savings_solar"])
    print("  TOTAL:       $%.0f/year" % sv["annual_savings"])
    print(" 30-year lifecycle savings: $%.0f" % sv["lifecycle_savings"])
    print(" CO2 savings: %.1f t/year (%.1f energy + %.1f food waste) = %.0f t over 30yr" % (
        sv["co2_savings_total_year"]/1000, sv["co2_savings_year"]/1000, sv["food_co2_savings_year"]/1000,
        sv["co2_savings_total_year"]/1000*30))
    print(" Controls:  H = help,  I = full spec,  V = checklist,  ESC = quit")
    print("=" * 70)


def main():
    App().run()


if __name__ == "__main__":
    main()
