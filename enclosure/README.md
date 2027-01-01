# USB Power Switch • snap enclosure

Designed for usb_power_switch with SHOU HAN C2765186 at J3. The stepped opening is 13.15 mm wide for the PCB extension and 10.60 mm wide above 2.25 mm for the shell. Case body 49.45 × 44 × 23 mm. USB-C and B project 0.70 mm and A projects up to 1.06 mm beyond the walls in the nominal STEP assembly. Check full seating with your cables, especially large overmolds.

Print one base.stl and one lid.stl as supplied, millimetres, 100%. The lid lettering faces the build plate. Suggested first trial: PETG, 0.4 mm nozzle, 0.16–0.20 mm layers, three perimeters, 20% infill, no supports. Use a smooth plate and tuned first layer for the recessed legends. The side windows bridge 7.9 mm. Clear any stringing between tabs and walls before assembly.

1. With cables disconnected set JP1 first. Check underside leads and solder are below 3 mm projection and clear of the four corner seats.
2. Lower the board component side up onto the seats with the two input ports toward the wider sill cutout pair. Check that it sits flat. Route any header wires through the lid openings before closing. Below 5V, − marks J2 pin 2 (ground) and + marks pin 1. Openings are 7.5 × 4.9 mm for slim leads, not oversized housings.
3. Match lid cutouts to connectors. Press evenly on the long edges until all four hooks seat in the windows. Stop if the board rocks or a connector binds. To open, unplug, depress the hooks through the windows with a plastic pick and lift one side at a time.

Nominal per-side board guide clearance 0.37 mm, end play ±0.42 mm, seat-to-retainer gap 1.95 mm. Snap beam thickness 1.30 mm, wall gap 0.35 mm, engagement 0.55 mm. Test before repeated use. The lid includes a hollow sight tube over D1 (3.8 mm OD, 2.2 mm bore, 12.3 mm projection). Leave it empty and free of supports. It ends 1.05 mm above the nominal LED and is intended for straight-on viewing.

case.step contains both parts assembled. Run case.py in a FreeCAD Python environment from an output directory to regenerate. Set CASE_FONT to an Arial Bold TTF path outside macOS. Optional argument: KiCad board STEP with default origin, mm and Z=0 at board underside. Script checks solid intersections before export. Tested with FreeCAD 26.3 and KiCad 10.0.6. No modelled overlaps with 62 board solids or between halves. PrusaSlicer found one manifold part per STL. No physical test, printed tolerance, snap fatigue, thermal or plug qualification. Preview shows exploded positions.
