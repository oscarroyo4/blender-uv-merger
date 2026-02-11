# UV Merger (Blender Add-on)

**UV Merger** is a small Blender add-on that safely merges multiple UV maps into a single UV map.  
It works even with linked or read-only meshes by automatically creating a local copy when needed.

**Author:** Oscar Royo  
**Blender Version:** 4.2+

---

## What It Does

- Merges all UV maps on a mesh into one.
- Includes the active UV map in the merge.
- Chooses the best UV layout per face (based on UV area).
- Optionally removes old UV maps after merging.
- Handles linked/read-only meshes by creating a local baked copy.

---

## Installation

1. Save the script as a `.py` file.
2. Open Blender and go to **Edit → Preferences → Add-ons**.
3. Click **Install...** and select the file.
4. Enable the add-on.

---

## Usage

1. Select one or more mesh objects.
2. Open the **3D Viewport**.
3. Open the Sidebar (`N` key) → **UV Tools** tab.
4. Set:
   - **Merged UV Name** – Name for the final UV map.
   - **Remove Old UV Maps** – Optional cleanup.
5. Click **Merge UVs Safe**.

The operator will report:
- Successfully merged objects
- Any created local copies
- Any failed objects (if any)

---

## Notes

- If the target UV name already exists, it will reuse it.
- If the mesh is linked or read-only, a new local object is created automatically.
- The final merged UV map is renamed to your chosen name.
