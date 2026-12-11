use <../../../../modules/bottom_shelf_frame.scad>
use <../../../../modules/shelf_frame.scad>

// 最下層専用（-2mm全周ツライチ）の筋交い。手前右・奥左用（左用の鏡像、2個）。
shelf_frame_flat_print(mirrored = true) bottom_shelf_frame_brace();
