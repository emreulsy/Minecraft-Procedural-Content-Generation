import os
import json
import math
import random
import numpy as np
import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter
from gdpc import Editor, Block

# --- 1. CONNECT TO THE WORLD ---
editor = Editor(buffering=True)
build_area = editor.getBuildArea()
world_slice = editor.loadWorldSlice(build_area.toRect())
heightmap = world_slice.heightmaps["MOTION_BLOCKING_NO_LEAVES"]
width, depth = heightmap.shape

STATE_FILE = "village_state.json"

# --- 2. STATE MANAGEMENT ---
def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return None

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=4)

state = load_state()

if state is not None:
    cx, cz = state["center_x"], state["center_z"]
    if not (build_area.begin.x <= cx <= build_area.end.x and build_area.begin.z <= cz <= build_area.end.z):
        print("-> New terrain detected. Resetting the Tree of Souls seed...")
        state = None

# --- 3. MASSIVE TREE OF SOULS GENERATION ---
if state is None:
    print("1. Analyzing terrain for the Tree of Souls placement...")
    
    # Terrain evaluation using SciPy
    local_mean = uniform_filter(heightmap.astype(float), size=5)
    local_sq_mean = uniform_filter(heightmap.astype(float)**2, size=5)
    local_std = np.sqrt(np.maximum(local_sq_mean - local_mean**2, 0))
    q_flatness = 1.0 - np.clip(local_std / 2.5, 0, 1)

    q_nature = np.ones((width, depth), dtype=float)
    for x in range(width):
        for z in range(depth):
            y = heightmap[x, z] - 1
            b_id = world_slice.getBlockGlobal((build_area.begin.x + x, y, build_area.begin.z + z)).id
            if "water" in b_id or "lava" in b_id: q_nature[x, z] = 0.0
            elif "leaves" in b_id or "log" in b_id: q_nature[x, z] = 0.8
            
    q_total = (q_flatness * 0.6) + (uniform_filter(q_nature, size=35) * 0.4)

    # Generate suitability heatmap
    plt.figure(figsize=(8, 6))
    plt.imshow(np.transpose(q_total), cmap='magma', origin='lower')
    plt.colorbar(label="Total Quality ($Q_{total}$)")
    plt.title("Tree of Souls Suitability Map")
    plt.savefig("terrain_quality_map.png", dpi=300, bbox_inches='tight')
    plt.close()

    margin = 30
    valid_q = q_total[margin:width-margin, margin:depth-margin]
    best_local_x, best_local_z = np.unravel_index(np.argmax(valid_q), valid_q.shape)
    
    center_x = build_area.begin.x + best_local_x + margin
    center_z = build_area.begin.z + best_local_z + margin
    ground_y = int(heightmap[best_local_x + margin, best_local_z + margin])
    
    tree_height = 50 
    trunk_radius = 3
    
    print("2. Planting the massive Tree of Souls (This might take a while)...")
    
    # Main trunk generation
    for y in range(ground_y - 2, ground_y + tree_height):
        current_radius = trunk_radius + int(3 * math.exp(-(y - ground_y)/6)) 
        for dx in range(-current_radius-2, current_radius + 3):
            for dz in range(-current_radius-2, current_radius + 3):
                if dx*dx + dz*dz <= current_radius*current_radius:
                    editor.placeBlock((center_x+dx, y, center_z+dz), Block("stripped_dark_oak_log"))
                
                # Base roots detail
                if y == ground_y and current_radius < math.hypot(dx, dz) < current_radius + 10:
                    if random.random() > 0.85:
                        editor.placeBlock((center_x+dx, y, center_z+dz), Block("shroomlight"))
                        editor.placeBlock((center_x+dx, y+1, center_z+dz), Block("moss_carpet"))

    # Canopy and branches
    canopy_y = ground_y + tree_height - 4
    num_branches = 16
    for b in range(num_branches):
        angle = b * (2 * math.pi / num_branches)
        branch_length = random.randint(18, 28) 
        
        for i in range(branch_length):
            bx = center_x + int(i * math.cos(angle))
            bz = center_z + int(i * math.sin(angle))
            by = canopy_y + int(math.sin(i * 0.25) * 4)
            
            editor.placeBlock((bx, by, bz), Block("stripped_dark_oak_log"))
            
            for lx in range(-2, 3):
                for lz in range(-2, 3):
                    if lx*lx + lz*lz <= 4:
                        if random.random() > 0.2:
                            editor.placeBlock((bx+lx, by+1, bz+lz), Block("magenta_stained_glass"))
                        if random.random() > 0.5: 
                            editor.placeBlock((bx+lx, by, bz+lz), Block("shroomlight"))
                        if random.random() > 0.85: 
                            editor.placeBlock((bx+lx, by-1, bz+lz), Block("spore_blossom"))
            
            # Hanging bioluminescent vines
            if i > 8 and i % 4 == 0:
                drop_length = random.randint(15, 30)
                for d in range(1, drop_length):
                    editor.placeBlock((bx, by-d, bz), Block("weeping_vines", {"age": "25"}))
                    if d == drop_length - 1:
                        editor.placeBlock((bx, by-d-1, bz), Block("end_rod", {"facing": "down"}))

    print("-> Adding the Glowing Crown to the top of the canopy...")
    for dy in range(0, 6):
        crown_r = 4 - int(dy/1.5)
        if crown_r < 1: crown_r = 1
        for dx in range(-crown_r, crown_r+1):
            for dz in range(-crown_r, crown_r+1):
                if dx*dx + dz*dz <= crown_r*crown_r:
                    if random.random() > 0.3:
                        editor.placeBlock((center_x+dx, canopy_y+3+dy, center_z+dz), Block("shroomlight"))
                    else:
                        editor.placeBlock((center_x+dx, canopy_y+3+dy, center_z+dz), Block("magenta_stained_glass"))

    state = {
        "center_x": int(center_x), "center_z": int(center_z), 
        "base_y": int(ground_y), "canopy_y": int(canopy_y),
        "count": 0, "houses": []
    }
else:
    print(f"-> State loaded. The Tree of Souls currently has {state['count']} pods.")

# --- 4. SMART POD PLACEMENT ---
n = state["count"]
if n > 8:
    print("The branches are completely full!")
    exit()

# Guaranteed Shaman pod for the first generation
if n == 0:
    pod_type = "shaman"
else:
    pod_type = random.choice(["dwelling", "hunter", "healer"])

if pod_type == "dwelling": pod_radius = random.randint(4, 5)
elif pod_type == "hunter": pod_radius = random.randint(5, 6) 
elif pod_type == "healer": pod_radius = random.randint(5, 6)
else: pod_radius = random.randint(7, 8) 

attempt = n
while True:
    angle = attempt * 2.8 
    dist_from_center = 12 + pod_radius + (attempt * 2.0) 
    
    pod_x = int(state["center_x"] + dist_from_center * math.cos(angle))
    pod_z = int(state["center_z"] + dist_from_center * math.sin(angle))
    pod_y = int(state["base_y"]) + 10 + (attempt * 3) 
    
    is_safe = True
    # Collision detection with existing pods
    for h in state["houses"]:
        dist_between_pods = math.hypot(h["x"] - pod_x, h["z"] - pod_z)
        if dist_between_pods < (pod_radius + h["radius"] + 3): 
            is_safe = False
            break
            
    if is_safe:
        break
    attempt += 1 

print(f"Hanging pod {n+1}... Role: {pod_type.upper()} | Radius: {pod_radius}")

# --- 5. POD GENERATION ALGORITHM ---
def build_avatar_pod(px, py, pz, radius, ptype):
    cx, cz = state["center_x"], state["center_z"]
    canopy_base_y = state["canopy_y"]
    
    # 5.1. Height adjustments based on role
    if ptype == "dwelling": pod_height = int(radius * 1.5)
    elif ptype == "hunter": pod_height = radius + 1
    elif ptype == "healer": pod_height = int(radius * 1.6)
    else: pod_height = 4 # Shaman altar has no roof
    
    pod_top_y = py + pod_height
    
    # 5.2. Adaptive Branching (Infinite Expansion)
    dist_to_center = math.hypot(px - cx, pz - cz)
    canopy_radius = 28 
    if dist_to_center > canopy_radius - 2:
        angle_to_pod = math.atan2(pz - cz, px - cx)
        for i in range(15, int(dist_to_center) + 2):
            bx = cx + int(i * math.cos(angle_to_pod))
            bz = cz + int(i * math.sin(angle_to_pod))
            by = canopy_base_y + int(math.sin(i * 0.25) * 4)
            editor.placeBlock((bx, by, bz), Block("stripped_dark_oak_log"))
            if i > int(dist_to_center) - 4: 
                editor.placeBlock((bx, by+1, bz), Block("magenta_stained_glass"))
                editor.placeBlock((bx, by, bz), Block("shroomlight"))
                
    # 5.3. Flawless Hanging Physics (Thick Tendril Bundle)
    connection_top = canopy_base_y + int(math.sin(dist_to_center * 0.25) * 4) + 2
    for cy in range(pod_top_y - 3, connection_top + 1):
        for ddx in range(-1, 2):
            for ddz in range(-1, 2):
                if abs(ddx) + abs(ddz) <= 1:
                    if cy % 3 == 0 and ddx == 0 and ddz == 0:
                        editor.placeBlock((px+ddx, cy, pz+ddz), Block("shroomlight"))
                    else:
                        editor.placeBlock((px+ddx, cy, pz+ddz), Block("stripped_jungle_wood"))
        # Bioluminescent details
        if cy % 2 == 0:
            editor.placeBlock((px+2, cy, pz), Block("weeping_vines", {"age": "25"}))
            editor.placeBlock((px-2, cy, pz), Block("weeping_vines", {"age": "25"}))
            editor.placeBlock((px, cy, pz+2), Block("magenta_stained_glass"))
            editor.placeBlock((px, cy, pz-2), Block("magenta_stained_glass"))

    # 5.4. Base Floor Generation
    for dx in range(-radius, radius+1):
        for dz in range(-radius, radius+1):
            if math.hypot(dx, dz) <= radius:
                floor_block = "jungle_planks" if ptype == "hunter" else "moss_block"
                editor.placeBlock((px+dx, py, pz+dz), Block(floor_block))
                
                if math.hypot(dx, dz) > radius - 1.5 and random.random() > 0.7:
                    editor.placeBlock((px+dx, py-1, pz+dz), Block("weeping_vines", {"age": "25"}))
                    editor.placeBlock((px+dx, py-2, pz+dz), Block("weeping_vines", {"age": "25"}))

    # 5.5. Architectural Exterior Generation (4 Unique Silhouettes)
    if ptype == "dwelling" or ptype == "healer": 
        for dy in range(1, pod_height + 3):
            shrink = max(0, (dy - 4) * 0.6) # Roof curve starts late to prevent bed clipping
            eff_r = radius - shrink
            if eff_r < 0.5: continue
            for dx in range(-int(radius)-1, int(radius)+2):
                for dz in range(-int(radius)-1, int(radius)+2):
                    dist = math.hypot(dx, dz)
                    if eff_r - 1.2 < dist <= eff_r:
                        # Entrance & Sand Collapse Protection (Overhang)
                        if dx <= -eff_r + 1.5 and 1 <= dy <= 3:
                            editor.placeBlock((px+dx, py+dy, pz+dz), Block("air"))
                            if dy == 3: 
                                editor.placeBlock((px+dx, py+dy+1, pz+dz), Block("jungle_slab", {"type": "top"}))
                        else:
                            if ptype == "healer":
                                block = "cyan_stained_glass" if dy <= 3 else "jungle_leaves"
                            else:
                                block = "shroomlight" if random.random() > 0.9 else "jungle_leaves"
                            
                            if block == "jungle_leaves": 
                                editor.placeBlock((px+dx, py+dy, pz+dz), Block(block, {"persistent": "true"}))
                            else: 
                                editor.placeBlock((px+dx, py+dy, pz+dz), Block(block))
                    elif dist <= eff_r - 1.2:
                        editor.placeBlock((px+dx, py+dy, pz+dz), Block("air"))
                        
    elif ptype == "hunter": 
        # Circular Watchtower with 360-degree open windows
        for dx in range(-radius, radius+1):
            for dz in range(-radius, radius+1):
                if math.hypot(dx, dz) <= radius:
                    editor.placeBlock((px+dx, py+pod_height, pz+dz), Block("jungle_slab", {"type": "top"}))
        for dy in range(1, pod_height):
            for dx in range(-radius, radius+1):
                for dz in range(-radius, radius+1):
                    dist = math.hypot(dx, dz)
                    if radius - 1.2 < dist <= radius:
                        if dx <= -radius + 1.5 and 1 <= dy <= 2:
                            editor.placeBlock((px+dx, py+dy, pz+dz), Block("air"))
                            if dy == 2: editor.placeBlock((px+dx, py+dy+1, pz+dz), Block("jungle_slab", {"type": "top"}))
                        elif dy == 2: 
                            if (dx+dz) % 2 == 0: editor.placeBlock((px+dx, py+dy, pz+dz), Block("jungle_fence"))
                            else: editor.placeBlock((px+dx, py+dy, pz+dz), Block("air"))
                        else:
                            editor.placeBlock((px+dx, py+dy, pz+dz), Block("stripped_jungle_log"))
                    elif dist <= radius - 1.2:
                        editor.placeBlock((px+dx, py+dy, pz+dz), Block("air"))

    elif ptype == "shaman": 
        # Open-air Sacred Altar
        for dy in range(1, 4):
            eff_r = radius + (dy * 0.3) 
            for dx in range(-int(eff_r)-1, int(eff_r)+2):
                for dz in range(-int(eff_r)-1, int(eff_r)+2):
                    dist = math.hypot(dx, dz)
                    if eff_r - 1.2 < dist <= eff_r:
                        if dx <= -radius + 1.5 and 1 <= dy <= 2: 
                            editor.placeBlock((px+dx, py+dy, pz+dz), Block("air"))
                        else:
                            block = "shroomlight" if random.random() > 0.9 else "magenta_stained_glass"
                            editor.placeBlock((px+dx, py+dy, pz+dz), Block(block))
                    elif dist <= eff_r - 1.2:
                        editor.placeBlock((px+dx, py+dy, pz+dz), Block("air"))

    # 5.6. Waterfall Elevator (Access mechanism)
    editor.placeBlock((px-radius, py, pz), Block("mossy_cobblestone")) 
    editor.placeBlock((px-radius-1, py, pz), Block("water")) 

    # 5.7. Customized Procedural Interior Design
    top_y_indoor = py + pod_height
    if ptype != "shaman": 
        editor.placeBlock((px, top_y_indoor, pz), Block("shroomlight")) 
        editor.placeBlock((px, top_y_indoor-1, pz), Block("spore_blossom")) 
    
    # Coordinate Shuffler to prevent cloning
    available_spots = []
    for dx in range(-radius+2, int(radius/2)): 
        for dz in range(-radius+2, radius-1):
            if dx <= -radius+2 and -1 <= dz <= 1: continue 
            available_spots.append((dx, dz))
    random.shuffle(available_spots)

    # Hammock System (Dwelling & Healer only)
    if ptype == "dwelling" or ptype == "healer":
        bed_color = random.choice(["magenta", "purple", "cyan", "pink"])
        bed_x_offset = radius - 2 
        
        editor.placeBlock((px + bed_x_offset, py+1, pz - 1), Block("jungle_slab", {"type": "top"}))
        editor.placeBlock((px + bed_x_offset + 1, py+1, pz - 1), Block("jungle_slab", {"type": "top"}))
        editor.placeBlock((px + bed_x_offset - 1, py+2, pz - 1), Block("jungle_fence"))
        editor.placeBlock((px + bed_x_offset + 2, py+2, pz - 1), Block("jungle_fence"))
        editor.placeBlock((px + bed_x_offset, py+2, pz - 1), Block(f"{bed_color}_bed", {"facing": "east", "part": "foot"}))
        editor.placeBlock((px + bed_x_offset + 1, py+2, pz - 1), Block(f"{bed_color}_bed", {"facing": "east", "part": "head"}))
        
        storage = random.choice(["chest", "barrel"])
        editor.placeBlock((px + bed_x_offset, py+1, pz + 1), Block(storage, {"facing": "up" if storage=="barrel" else "west"}))

    # Shaman Central Fire
    elif ptype == "shaman":
        editor.placeBlock((px, py+1, pz), Block("campfire"))
        editor.placeBlock((px+1, py+1, pz), Block("jungle_stairs", {"facing": "west"}))
        editor.placeBlock((px-1, py+1, pz), Block("jungle_stairs", {"facing": "east"}))
        
    # Hunter Targets
    elif ptype == "hunter":
        editor.placeBlock((px + radius - 2, py+1, pz), Block("target"))
        editor.placeBlock((px + radius - 2, py+2, pz), Block("target"))

    # Tribal Rugs
    carpet_color = random.choice(["magenta", "purple", "cyan", "pink"])
    for cx in range(-1, 2):
        for cz in range(-1, 2):
            if ptype == "shaman" and abs(cx) <= 1 and abs(cz) <= 1: continue 
            if abs(cx) + abs(cz) <= 1: 
                editor.placeBlock((px+cx, py+1, pz+cz), Block(f"{carpet_color}_carpet"))

    # Role-based remaining random items
    if ptype == "dwelling": item_pool = ["bookshelf", "bookshelf", "loom", "cartography_table", "note_block"]
    elif ptype == "hunter": item_pool = ["fletching_table", "fletching_table", "grindstone", "target"]
    elif ptype == "healer": item_pool = ["cauldron", "cauldron", "brewing_stand", "composter", "note_block"]
    else: item_pool = ["enchanting_table", "brewing_stand", "note_block"]

    num_items = random.randint(3, len(item_pool))
    chosen_items = random.sample(item_pool, num_items)

    for item in chosen_items:
        if not available_spots: break
        dx, dz = available_spots.pop()
        
        if item == "jungle_stairs":
            facing = random.choice(["north", "south", "east", "west"])
            editor.placeBlock((px+dx, py+1, pz+dz), Block(item, {"facing": facing}))
        else:
            editor.placeBlock((px+dx, py+1, pz+dz), Block(item))

build_avatar_pod(pod_x, pod_y, pod_z, pod_radius, pod_type)

# --- 6. STATE UPDATE ---
state["houses"].append({
    "id": int(n), "type": pod_type, "radius": int(pod_radius),
    "x": int(pod_x), "y": int(pod_y), "z": int(pod_z)
})
state["count"] += 1
save_state(state)

print("Flushing buffer...")
editor.flushBuffer()
print("-" * 50)
print(f"DONE! Teleport to the base of the tree: /tp {state['center_x']+8} {state['base_y']} {state['center_z']}")
print("-" * 50)