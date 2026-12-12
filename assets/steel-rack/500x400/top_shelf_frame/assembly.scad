use <../../../../modules/top_shelf_frame.scad>

// Assembly preview (do not print).
// primary = 6 printed parts (4 corners + 2 center beam mounts),
// secondary = columns, 4 outer Gamma 30cm angles, 1 center beam, half acrylic.
scad_live_material = "all";
echo(scad_live_materials = [ "primary", "secondary" ]);
top_shelf_frame_assembly(scad_live_material);
