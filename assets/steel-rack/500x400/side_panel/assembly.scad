use <../../../../modules/side_panel.scad>

// 組立表示。印刷しない。板がprimary、柱・天板・30cm材枠・ボルトの頭がsecondary。
scad_live_material = "all";
echo(scad_live_materials = [ "primary", "secondary" ]);
side_panel_assembly(scad_live_material);
