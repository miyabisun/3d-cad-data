use <../../../../modules/side_panel.scad>

// 組立表示。印刷しない。上の段の板と磁石の足がprimary、柱・ケース棚・アクリル・ボルトの頭がsecondary。
scad_live_material = "all";
echo(scad_live_materials = [ "primary", "secondary" ]);
side_panel_acrylic_assembly(scad_live_material);
