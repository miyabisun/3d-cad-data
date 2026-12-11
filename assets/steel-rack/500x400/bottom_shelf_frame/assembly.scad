use <../../../../modules/bottom_shelf_frame.scad>

// 組立表示。印刷しない。最下層専用樹脂パーツ12点が
// primary、柱下端・-2mm外出し30cm材・M8ゴム足・ボルト頭が secondary。
scad_live_material = "all";
echo(scad_live_materials = [ "primary", "secondary" ]);
bottom_shelf_frame_assembly(scad_live_material);
