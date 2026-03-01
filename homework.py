import random
import numpy as np
from gdpc import Editor, Block

editor = Editor(buffering=True)
build_area = editor.getBuildArea()
world_slice = editor.loadWorldSlice(build_area.toRect())
heightmap = world_slice.heightmaps["MOTION_BLOCKING_NO_LEAVES"]

# --- 1. MİMARİ TEMALAR ---
palettes = [
    {"name": "Klasik Ahşap", "wall": "oak_planks", "beam": "oak_log", "roof": "cobblestone_stairs", "floor": "spruce_planks"},
    {"name": "Orta Çağ", "wall": "stone_bricks", "beam": "dark_oak_log", "roof": "deepslate_brick_stairs", "floor": "dark_oak_planks"},
    {"name": "Alman Köyü", "wall": "white_wool", "beam": "spruce_log", "roof": "brick_stairs", "floor": "birch_planks"}
]
theme = random.choice(palettes)

width = random.choice([7, 9, 11])
depth = random.choice([7, 9, 11])
wall_height = random.randint(4, 6)

# --- 2. ÇARPIŞMA ÖNLEYİCİ ARSA BULMA (Bounding Box Check) ---
possible_spots = []
for cx in range(5, build_area.size[0] - width - 5):
    for cz in range(5, build_area.size[2] - depth - 5):
        
        # Evin oturacağı TÜM ALANI kontrol et (Üst üste binmeyi önler)
        is_area_clear = True
        for dx in range(-1, width + 1):
            for dz in range(-1, depth + 1):
                y = heightmap[cx + dx, cz + dz] - 1
                b_id = world_slice.getBlockGlobal((build_area.begin.x + cx + dx, y, build_area.begin.z + cz + dz)).id
                
                # Eğer zemin doğal değilse (eski bir ev, odun, cam vs. varsa) iptal et
                if "grass" not in b_id and "dirt" not in b_id and "stone" not in b_id and "sand" not in b_id:
                    is_area_clear = False
                    break
            if not is_area_clear: break
            
        if is_area_clear:
            possible_spots.append((cx, cz, heightmap[cx, cz]))

if not possible_spots:
    print("HATA: Bu alanda yeni bir ev için yeterince BÜYÜK ve BOŞ bir arsa kalmadı!")
    print("Lütfen oyunda başka bir alana gidip /buildarea komutunu tekrar yaz.")
    exit()

chosen_spot = random.choice(possible_spots)
start_x = build_area.begin.x + chosen_spot[0]
start_z = build_area.begin.z + chosen_spot[1]
floor_y = chosen_spot[2]

print(f"İnşaat Başlıyor: {theme['name']} | Boyut: {width}x{depth}")

# --- 3. TEMEL VE DUVARLAR ---
for dx in range(-1, width + 1):
    for dz in range(-1, depth + 1):
        x, z = start_x + dx, start_z + dz
        terrain_y = heightmap[x - build_area.begin.x, z - build_area.begin.z]
        
        # Temel
        if 0 <= dx < width and 0 <= dz < depth:
            for y in range(terrain_y, floor_y):
                editor.placeBlock((x, y, z), Block("cobblestone"))
        # Temizlik
        for y in range(floor_y, floor_y + wall_height + 5):
            editor.placeBlock((x, y, z), Block("air"))

for dx in range(width):
    for dz in range(depth):
        for dy in range(1, wall_height + 1):
            pos = (start_x + dx, floor_y + dy, start_z + dz)
            if dx == 0 or dx == width-1 or dz == 0 or dz == depth-1:
                if dx % (width-1) == 0 and dz % (depth-1) == 0 or dy == 1 or dy == wall_height:
                    editor.placeBlock(pos, Block(theme["beam"]))
                else:
                    editor.placeBlock(pos, Block(theme["wall"]))
        editor.placeBlock((start_x + dx, floor_y, start_z + dz), Block(theme["floor"]))

# --- 4. ÇATI ---
for i in range(width // 2 + 1):
    roof_y = floor_y + wall_height + 1 + i
    for dz in range(-1, depth + 1):
        editor.placeBlock((start_x + i, roof_y, start_z + dz), Block(theme["roof"], {"facing": "west"}))
        editor.placeBlock((start_x + width - 1 - i, roof_y, start_z + dz), Block(theme["roof"], {"facing": "east"}))
        if dz == 0 or dz == depth - 1:
            for fx in range(i + 1, width - 1 - i):
                editor.placeBlock((start_x + fx, roof_y, start_z + dz), Block(theme["wall"]))

# --- 5. KAPI VE PENCERELER ---
door_x = width // 2
editor.placeBlock((start_x + door_x, floor_y + 1, start_z), Block("air"))
editor.placeBlock((start_x + door_x, floor_y + 2, start_z), Block("air"))

for dz in range(2, depth-2, 2):
    editor.placeBlock((start_x, floor_y + 2, start_z + dz), Block("glass_pane"))
    editor.placeBlock((start_x + width - 1, floor_y + 2, start_z + dz), Block("glass_pane"))

# --- 6. MODÜLER VE RASTGELE İÇ MEKAN (Variation) ---
# Evin 4 kullanılabilir köşesini tanımlıyoruz (Kapı girişi hariç)
corners = [
    (1, depth - 2),          # Arka Sol
    (width - 2, depth - 2),  # Arka Sağ
    (1, 2),                  # Ön Sol
    (width - 2, 2)           # Ön Sağ
]
random.shuffle(corners) # Köşeleri rastgele karıştır! Her evde yerleri değişecek.

# Modül 1: Yatak Odası
c1 = corners[0]
editor.placeBlock((start_x + c1[0], floor_y + 1, start_z + c1[1]), Block("red_bed"))
editor.placeBlock((start_x + c1[0], floor_y + 2, start_z + c1[1]), Block("torch"))

# Modül 2: Mutfak
c2 = corners[1]
editor.placeBlock((start_x + c2[0], floor_y + 1, start_z + c2[1]), Block("furnace"))
editor.placeBlock((start_x + c2[0], floor_y + 2, start_z + c2[1]), Block("lantern"))

# Modül 3: Çalışma Alanı
c3 = corners[2]
editor.placeBlock((start_x + c3[0], floor_y + 1, start_z + c3[1]), Block("crafting_table"))
editor.placeBlock((start_x + c3[0], floor_y + 2, start_z + c3[1]), Block("bookshelf"))

# Modül 4: Depolama
c4 = corners[3]
editor.placeBlock((start_x + c4[0], floor_y + 1, start_z + c4[1]), Block("chest"))

# Rastgele Halılar
carpet_color = random.choice(["cyan_carpet", "magenta_carpet", "yellow_carpet"])
for cx in range(2, width - 2):
    for cz in range(3, depth - 3):
        if random.random() > 0.5: # %50 ihtimalle halı koy
            editor.placeBlock((start_x + cx, floor_y + 1, start_z + cz), Block(carpet_color))

print("Gönderiliyor...")
editor.flushBuffer()
print("-" * 40)
print(f"BİTTİ! Işınlanma Komutu: /tp {start_x} {floor_y} {start_z}")
print("-" * 40)