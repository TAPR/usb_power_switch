# USB Power Switch project libraries

Open the project in KiCad 10. The project tables resolve libraries relative to
`${KIPRJMOD}`. Keep both tables, both schematic sheets, the board, the
`symbols`, `footprints` and `3dmodels` directories, and `SHOU_HAN_USB.kicad_sym`
together. Local assets protect against changes in installed libraries. They do
not make a newer KiCad file format readable in earlier releases.

- `USBPS` and `USBPS_jra` contain the KiCad and JRA symbols embedded in the
  two project sheets at 04af8cd. Library identifiers, reference prefixes
  and footprint links were adapted for local use. J3 uses the SHOU HAN C2765186 symbol and the
  EasyEDA model linked to C2765186. Its four shared power and ground lands
  are shortened from 1.15 to 1.05 mm for clearance.
- D2 uses onsemi BAT54XV2T1G (LCSC C81572) with the local `USBPS:D_SOD-523` footprint.
- `USBPS.pretty` and the non-USB STEP files come from the KiCad 10.0.6
  installation. Footprint model links point to local copies. The project
  connector and header footprints retain their original library names.

KiCad library assets are credited to the KiCad library contributors under
[CC BY-SA 4.0 with the KiCad exception](https://www.kicad.org/libraries/license/).
Original model headers and notices are retained. See the
[KiCad library sources](https://gitlab.com/kicad/libraries) for upstream files.
