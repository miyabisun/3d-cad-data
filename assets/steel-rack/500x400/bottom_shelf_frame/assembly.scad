use <../../../../modules/bottom_shelf_frame.scad>

// 組立表示。印刷しない。最下層コーナー4隅が
// primary、柱下端・30cm材・既存筋交い/辺の支え・M8ゴム足が secondary。
scad_live_material = "all";
echo(scad_live_materials = [ "primary", "secondary" ]);
bottom_shelf_frame_assembly(scad_live_material);
