# Integrated course circuit

Open `course_robot.kicad_pro` in KiCad 10. The editable schematic, local symbol library, PDF, netlist, and ERC report are included. The schematic uses native global labels; there are no local net labels.

This is the course circuit: one TB6612FNG with two motors per channel, one measured encoder per side, a 4S battery, adjustable 5 V and 6 V regulator modules, an ADC divider, and a heartbeat LED. It matches `../firmware/encoder_demo/encoder_demo.ino`; it does not replace the separate four-encoder `tiny_robot` project.

- Use an ESP32-WROOM DevKit V1 with GPIO 16/17 available. Left encoder A/B use 34/35; right A/B use 16/17 so ADC battery sensing does not conflict with interrupts on GPIO 36/39.
- Driver VCC is 3.3 V; VM is 6 V. Connect every duplicated driver power, ground, and output pin shown. A breakout may already include the local decoupling capacitors.
- J2/J3 are **course terminal assignments**, not a verified factory motor-connector order. Their supply is 3.3 V. Confirm that the actual encoder supports this voltage and identify its harness terminals before connecting it. The motor's 6 V / 300 RPM rating does not establish those encoder details.
- R5–R8 are optional 10 kΩ pull-ups marked DNP. Fit them only when required by the encoder output circuit. Check the combined stall current of each motor pair against the driver, regulator, wiring, and fuse ratings.
- U3/U4 represent complete adjustable buck modules, including their switching components. Adjust their outputs before connecting loads. The fuse value is the course's 2 A reference value, not a verified rating for an unidentified motor variant.

Rebuild and check:

```sh
python3 build_schematic.py
kicad-cli sch erc --format json --output erc.json course_robot.kicad_sch
kicad-cli sch export netlist --format kicadxml --output course_robot.xml course_robot.kicad_sch
kicad-cli sch export pdf --output course_robot.pdf course_robot.kicad_sch
python3 render_images.py
```

The checked export has zero ERC violations. All 97 connected component pins in the exported netlist match `expected_connections.json`; power flags are excluded from that component-pin count. This validates the designed connections, not physical hardware or unidentified motor specifications.

Sources: [TB6612FNG manufacturer documentation](https://toshiba.semicon-storage.com/us/semiconductor/product/motor-driver-ics/brushed-dc-motor-driver-ics/detail.TB6612FNG.html), [ESP32 GPIO restrictions](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/gpio.html). The DevKit and driver symbols originated in the repository's existing KiCad project; the local library makes this lesson self-contained.
