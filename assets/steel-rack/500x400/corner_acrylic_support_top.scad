use <../../../modules/corner_acrylic_support.scad>

// Top-plate corner support: top of 5 mm acrylic aligns with column top; invert
// for installation. Two M6 bolts per face bear against the upper and lower ends
// of the top 7x30 slot.
post_end_to_slot = 8.5;
acrylic_thickness = 5;
slot_length = 30;
m6_diameter = 6;

// Column-top M6 centers 11.5 / 35.5 mm convert to seat-datum Z = 6.5 / 30.5 mm
// (height 41.2 mm).
upper_m6_z = post_end_to_slot + m6_diameter / 2 - acrylic_thickness;
lower_m6_z =
    post_end_to_slot + slot_length - m6_diameter / 2 - acrylic_thickness;
assert(post_end_to_slot >= 0 && slot_length >= 2 * m6_diameter &&
       acrylic_thickness > 0);
corner_acrylic_support(m6_levels = [ upper_m6_z, lower_m6_z ]);
