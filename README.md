# Procedural Minecraft Village Generator

This project focuses on Procedural Content Generation (PCG) within Minecraft using Python and the GDPC (Generative Design in Minecraft) framework. The script autonomously scouts suitable terrain, calculates collision-free bounding boxes, and generates highly varied, aesthetically cohesive structures.

## Core Features

* **Smart Terrain Adaptation (Believability):** The algorithm scans the 3D heightmap via `MOTION_BLOCKING_NO_LEAVES` to find natural, dry land (avoiding oceans and steep cliffs). It automatically generates cobblestone foundations for floating sections and clears intersecting foliage.
* **Collision Detection:** Implements a bounding-box verification system to ensure new structures never overlap with existing buildings or unnatural blocks.
* **Dynamic Variation (Palettes & Modules):** * Selects from multiple architectural palettes (e.g., Classic Wood, Medieval Stone, Traditional German).
  * Randomizes structure dimensions, roof types, and the presence of chimneys.
* **Modular Interiors & Exteriors:** Sub-divides the generated interior space to place modular functional corners (bedroom, kitchen, storage, crafting) in randomized layouts, alongside procedural garden paths and fences.

## Tech Stack
* **Language:** Python
* **Framework:** GDPC (Generative Design in Minecraft) / GDMC HTTP Interface
* **Libraries:** `numpy`, `random`
