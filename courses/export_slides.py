"""Teaching decks in lesson order, using the shared DC Lab slide template.

Keep explanations, worked examples, wiring, firmware walkthroughs, bench checks,
and debugging in sequence. Full uploadable firmware remains in the handouts.
Code slides are labelled excerpts; speaker notes retain their source context.
"""

from control_system.source.slides import SPEC as CONTROL_SYSTEM_SPEC
from omni_kinematic.source.slides import SPEC as OMNI_KINEMATIC_SPEC
from teleoperation.source.slides import SPEC as TELEOPERATION_SPEC
from odometry.source.slides import SPEC as ODOMETRY_SPEC

COURSES = {'control_system': CONTROL_SYSTEM_SPEC,
          'odometry': ODOMETRY_SPEC,
          'omni_kinematic': OMNI_KINEMATIC_SPEC,
          'teleoperation': TELEOPERATION_SPEC,
          'microcontrollers-and-pwm': {'title': 'Microcontrollers\nand PWM',
                              'subtitle': 'Generate a signal. Change its duty. Measure the result.',
                              'label': 'MCU + PWM',
                              'focus': 'SIGNAL\nDUTY\nMEASURE',
                              'slides': [{'title': 'Make the LED follow your code',
                                          'bullets': ['One pin. One resistor. One visible result.',
                                                      'Build the GPIO 18 LED circuit, then change its '
                                                      'brightness with PWM.',
                                                      'Use the meter to see whether the voltage follows your '
                                                      'command.'],
                                          'takeaway': '',
                                          'notes': 'Wire an LED to GPIO 18 through a resistor.\n'
                                                   'Use hardware PWM to vary brightness.\n'
                                                   'Check the electrical signal against the program’s '
                                                   'output.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'image': '../figures/microcontroller_v2.webp',
                                          'layout': 'image_band'},
                                         {'title': 'Trace the signal and power paths',
                                          'bullets': [],
                                          'image': '../figures/i_and_v.excalidraw.png',
                                          'full_figure': True,
                                          'takeaway': 'GPIO controls the driver; the power supply provides '
                                                      'the load current.',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'figure'},
                                         {'title': 'A GPIO pin cannot power the motor',
                                          'bullets': ['The GPIO sends the instruction; the driver supplies '
                                                      'the current.',
                                                      'Connect a motor directly and its current demand or '
                                                      'switching spike can damage the ESP32.',
                                                      'Start with an LED and a series resistor to see the '
                                                      'signal safely.'],
                                          'takeaway': '',
                                          'notes': 'GPIO sends control signals; a driver supplies motor '
                                                   'current.\n'
                                                   'Never connect a motor directly to an ESP32 pin.\n'
                                                   'Keep motor current out of breadboard signal wiring.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'story'},
                                         {'title': 'Which rail belongs here?',
                                          'bullets': ['3.3 V is the ESP32 signal domain.',
                                                      '5 V feeds the DevKit input; 6 V feeds the motor '
                                                      'driver’s VM input.',
                                                      'The 4S battery feeds the regulators. It never goes '
                                                      'straight to a GPIO.'],
                                          'takeaway': 'All communicating devices need a common ground.',
                                          'notes': '3.3 V: ESP32 signals. Shift higher-voltage sensor '
                                                   'outputs.\n'
                                                   '5 V: DevKit input and selected sensors; 6 V: motor '
                                                   'rail.\n'
                                                   'The 4S battery feeds buck regulators, not GPIO pins.\n'
                                                   'All communicating devices need a common ground.\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'focus'},
                                         {'title': 'HIGH compared with what?',
                                          'bullets': ['A 3.3 V signal only makes sense relative to ground.',
                                                      'Join logic, sensor, and driver grounds so they share '
                                                      'that reference.',
                                                      'Give motor current a separate heavy return path to '
                                                      'the power terminal.'],
                                          'takeaway': '',
                                          'notes': 'A HIGH or LOW voltage is measured relative to ground.\n'
                                                   'Join the logic, sensor, and driver grounds.\n'
                                                   'Keep high-current motor returns out of signal wiring.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'story'},
                                         {'title': 'Keep switching noise near its source',
                                          'bullets': ['Use short power and return paths.',
                                                      'Place supply capacitors near the devices they '
                                                      'support.',
                                                      'Separate motor-current wiring from breadboard signal '
                                                      'connections.'],
                                          'takeaway': '',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'checklist'},
                                         {'title': 'What is inside the microcontroller?',
                                          'bullets': [],
                                          'image': '../figures/esp_architecture.excalidraw.png',
                                          'full_figure': True,
                                          'takeaway': 'The CPU runs instructions; GPIO, PWM, ADC, and UART '
                                                      'provide hardware interfaces.',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'figure'},
                                         {'title': 'Let the hardware do the repetitive work',
                                          'bullets': ['GPIO reads a state; ADC measures a voltage.',
                                                      'LEDC keeps producing PWM while the CPU runs other '
                                                      'instructions.',
                                                      'UART carries the measurements back to your computer.'],
                                          'takeaway': '',
                                          'notes': 'GPIO reads or writes a digital state.\n'
                                                   'LEDC generates PWM; ADC measures an input voltage.\n'
                                                   'UART sends measurements to the computer.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'image': '../figures/CPU_mpu_mcu.webp',
                                          'layout': 'image_band'},
                                         {'title': 'Read the board pinout before wiring',
                                          'bullets': [],
                                          'image': '../figures/esp32_pinout.webp',
                                          'full_figure': True,
                                          'takeaway': 'Use the pinout for the actual original ESP32 DevKit; '
                                                      'board labels and available pins vary.',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'figure'},
                                         {'title': 'Choose usable GPIO pins',
                                          'bullets': ['Follow the lab pinout for the original ESP32 DevKit.',
                                                      'GPIO 34–39 are input-only and have no internal pull '
                                                      'resistors.',
                                                      'Boot and flash pins have restrictions; check before '
                                                      'rewiring.'],
                                          'takeaway': '',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'checklist'},
                                         {'title': 'Nothing connected. Why does it read HIGH?',
                                          'bullets': ['A floating input has no reliable default voltage.',
                                                      'A pull resistor gives the pin a state when nothing '
                                                      'drives it.',
                                                      'GPIO 34–39 need external pulls when the circuit '
                                                      'requires them.'],
                                          'takeaway': '',
                                          'notes': 'Without a defined input voltage, readings can change '
                                                   'unpredictably.\n'
                                                   'A pull resistor establishes a default state.\n'
                                                   'Input-only GPIO 34–39 require external pulls when '
                                                   'needed.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'image': '../figures/logic-voltage-thresholds.webp',
                                          'layout': 'image'},
                                         {'title': 'Choose the idle state',
                                          'bullets': ['Pull-up: released is HIGH; a switch to ground reads '
                                                      'LOW.',
                                                      'Pull-down: released is LOW; a switch to 3.3 V reads '
                                                      'HIGH.',
                                                      'Use an external resistor where the GPIO has no '
                                                      'internal pull.'],
                                          'takeaway': '',
                                          'notes': 'Pull-up: the default is HIGH; a switch to ground reads '
                                                   'LOW.\n'
                                                   'Pull-down: the default is LOW; a switch to 3.3 V reads '
                                                   'HIGH.\n'
                                                   'Choose a usable GPIO and keep input voltage within its '
                                                   'limits.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'comparison',
                                          'panels': [('PULL-UP',
                                                      'Released: HIGH',
                                                      'Switch closes to GND → LOW.'),
                                                     ('PULL-DOWN',
                                                      'Released: LOW',
                                                      'Switch closes to 3.3 V → HIGH.')]},
                                         {'title': 'PWM: frequency and duty',
                                          'bullets': ['Frequency: cycles per second.',
                                                      'Duty: fraction of each cycle HIGH.',
                                                      'This lab: 20 kHz, 8-bit duty.'],
                                          'takeaway': '50% duty at 3.3 V gives an ideal average of about '
                                                      '1.65 V.',
                                          'image': '../figures/pwm_waveform.png',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'wide_figure'},
                                         {'title': 'Work out one PWM period',
                                          'bullets': ['Frequency $f=20\\,000\\,\\mathrm{Hz}$.',
                                                      'Period $T=\\frac{1}{f}=50\\,\\mu\\mathrm{s}$.',
                                                      'At 25% duty, the output is HIGH for 12.5 µs each '
                                                      'cycle.'],
                                          'takeaway': '',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'calculation',
                                          'formula': '$T=\\frac{1}{f}=\\frac{1}{20\\,000\\,\\mathrm{Hz}}$',
                                          'result': '$50\\,\\mu\\mathrm{s}$',
                                          'result_label': 'ONE PWM CYCLE'},
                                         {'title': 'Predict the average voltage',
                                          'bullets': ['For ideal 0–3.3 V PWM: $V_{\\mathrm{avg}}=D\\times3.3\\,\\mathrm{V}$.',
                                                      '25% → 0.825 V; 50% → 1.65 V; 75% → 2.475 V.',
                                                      'The pin still switches between LOW and HIGH.'],
                                          'takeaway': '',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'calculation',
                                          'formula': '$V_{\\mathrm{avg}}=0.50\\times3.3\\,\\mathrm{V}$',
                                          'result': '$1.65\\,\\mathrm{V}$',
                                          'result_label': 'IDEAL AVERAGE'},
                                         {'title': 'Turn a percentage into a duty count',
                                          'bullets': ['An 8-bit command ranges from 0 to 255.',
                                                      'Using the lab’s scaling, $\\frac{128}{255}$ is about 50%.',
                                                      'A larger count gives more on-time, not a higher HIGH '
                                                      'voltage.'],
                                          'takeaway': '',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'calculation',
                                          'formula': '$D=\\frac{128}{255}\\times100\\%$',
                                          'result': '$\\approx50\\%$',
                                          'result_label': 'DUTY COMMAND'},
                                         {'title': 'The loop can move on; PWM keeps running',
                                          'bullets': ['Configure LEDC once with a pin, frequency, and '
                                                      'resolution.',
                                                      'Write a new duty value whenever brightness should '
                                                      'change.',
                                                      'You do not need to toggle the pin in software for '
                                                      'every pulse.'],
                                          'takeaway': '',
                                          'notes': 'Configure the pin, frequency, and resolution once.\n'
                                                   'Write a duty value from 0 to 255.\n'
                                                   'The PWM hardware runs while the program does other '
                                                   'work.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'image': '../figures/pwm_application.webp',
                                          'layout': 'image_band'},
                                         {'title': '20 kHz is not the ramp speed',
                                          'bullets': ['The PWM carrier completes 20,000 cycles each second.',
                                                      'The sketch changes duty only once every 20 ms: 50 '
                                                      'updates per second.',
                                                      'The pulses stay fast even when the brightness changes '
                                                      'slowly.'],
                                          'takeaway': '',
                                          'notes': 'The hardware generates PWM at 20 kHz.\n'
                                                   'The sketch changes the duty command every 20 ms: 50 Hz.\n'
                                                   'Changing the command rate does not change the PWM '
                                                   'carrier.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'comparison',
                                          'panels': [('PWM CARRIER',
                                                      '20 kHz',
                                                      'Hardware repeats the pulses.'),
                                                     ('DUTY UPDATE',
                                                      '50 Hz',
                                                      'The sketch changes brightness.')]},
                                         {'title': 'Identify the LED leads',
                                          'bullets': [],
                                          'image': '../figures/led_polaroty.webp',
                                          'full_figure': True,
                                          'takeaway': 'Anode goes toward the series resistor; cathode goes '
                                                      'to ground.',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'figure'},
                                         {'title': 'Wire the LED',
                                          'bullets': ['GPIO 18 → 330 Ω → LED anode.',
                                                      'LED cathode → GND.',
                                                      'Check polarity before powering.'],
                                          'takeaway': '',
                                          'image': '../figures/led_circuit.png',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'image'},
                                         {'title': 'Before you plug in USB',
                                          'bullets': ['Disconnect every power source.',
                                                      'Check ground continuity, the LED’s polarity, and its '
                                                      '330 Ω resistor.',
                                                      'Investigate a persistent near-zero resistance between '
                                                      'supply and ground.'],
                                          'takeaway': '',
                                          'notes': 'With power off, check the ground connection.\n'
                                                   'Confirm the series resistor and LED polarity.\n'
                                                   'Investigate a persistent short between supply and '
                                                   'ground.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'lab',
                                          'done': 'Ground checked.\n330 Ω fitted.\nPolarity confirmed.'},
                                         {'title': 'Choose the meter mode before probing',
                                          'bullets': ['Continuity and resistance belong to an unpowered '
                                                      'circuit.',
                                                      'DC voltage measures the powered circuit relative to '
                                                      'ground.',
                                                      'The meter averages PWM; a scope reveals the '
                                                      'individual pulses.'],
                                          'takeaway': '',
                                          'notes': 'Continuity and resistance: disconnect all power first.\n'
                                                   'DC voltage: power the circuit and measure relative to '
                                                   'ground.\n'
                                                   'A meter shows an approximate PWM average, not individual '
                                                   'pulses.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'image': '../figures/debugging.webp',
                                          'layout': 'image_band'},
                                         {'title': 'Configure the PWM peripheral',
                                          'bullets': [],
                                          'code': 'bool initHardwarePWM() {\n'
                                                  '  return ledcAttachChannel(\n'
                                                  '    PWM_OUTPUT_PIN,\n'
                                                  '    PWM_FREQUENCY,\n'
                                                  '    PWM_RESOLUTION,\n'
                                                  '    LEDC_CHANNEL\n'
                                                  '  );\n'
                                                  '}',
                                          'code_size': 17,
                                          'takeaway': 'The pin, frequency, resolution, and channel are '
                                                      'configured once.',
                                          'notes': 'Exact executable excerpt from the full course firmware; '
                                                   'surrounding declarations and setup remain in the '
                                                   'handout.',
                                          'layout': 'code'},
                                         {'title': 'Write a duty command',
                                          'bullets': [],
                                          'code': 'void setHardwarePWM(uint8_t duty_count) {\n'
                                                  '  ledcWrite(PWM_OUTPUT_PIN, duty_count);\n'
                                                  '}',
                                          'code_size': 17,
                                          'takeaway': 'The peripheral continues generating pulses after this '
                                                      'function returns.',
                                          'notes': 'Exact executable excerpt from the full course firmware; '
                                                   'surrounding declarations and setup remain in the '
                                                   'handout.',
                                          'layout': 'code'},
                                         {'title': 'Start with a known output',
                                          'bullets': ['Configure GPIO 18 as an output and start LOW.',
                                                      'Check whether PWM initialization succeeds.',
                                                      'Start at duty zero before running the ramp.'],
                                          'takeaway': '',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'checklist'},
                                         {'title': 'Update only when the ramp is due',
                                          'bullets': [],
                                          'code': 'const uint32_t current_time_ms = millis();\n'
                                                  'if ((uint32_t)(current_time_ms - previous_ramp_time_ms) '
                                                  '>=\n'
                                                  '    RAMP_INTERVAL_MS) {\n'
                                                  '  previous_ramp_time_ms += RAMP_INTERVAL_MS;\n'
                                                  '  setHardwarePWM(current_duty_count);\n'
                                                  '  // Update ramp direction and duty here.\n'
                                                  '}',
                                          'code_size': 17,
                                          'takeaway': 'Timing excerpt; the full loop also updates the ramp '
                                                      'and prints diagnostics.',
                                          'notes': 'Teaching excerpt; use the complete course firmware for '
                                                   'upload.',
                                          'layout': 'code'},
                                         {'title': 'Reverse the ramp at its endpoints',
                                          'bullets': [],
                                          'code': 'if (current_duty_count == 255) {\n'
                                                  '      ramp_direction = -1; // Begin deceleration\n'
                                                  '    } else if (current_duty_count == 0) {\n'
                                                  '      ramp_direction = 1;  // Begin acceleration\n'
                                                  '    }',
                                          'code_size': 17,
                                          'takeaway': 'Change direction before updating the unsigned duty '
                                                      'value.',
                                          'notes': 'Exact executable excerpt from the full course firmware; '
                                                   'surrounding declarations and setup remain in the '
                                                   'handout.',
                                          'layout': 'code'},
                                         {'title': 'Prediction and measurement are different',
                                          'bullets': ['The serial output calculates an average from the duty '
                                                      'command.',
                                                      'The meter measures the physical GPIO voltage.',
                                                      'Compare their trend; allow for meter lag and '
                                                      'measurement error.'],
                                          'takeaway': '',
                                          'notes': 'Duty is the command sent to the PWM peripheral.\n'
                                                   'Theoretical GPIO average is calculated from duty.\n'
                                                   'The multimeter reading is independent evidence from the '
                                                   'circuit.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'story'},
                                         {'title': 'Run the PWM sketch',
                                          'bullets': ['Select ESP32 Dev Module in Arduino IDE and upload.',
                                                      'Open Serial Monitor at 115200 baud.',
                                                      'Watch the LED brighten and dim with the duty ramp.'],
                                          'takeaway': 'The complete sketch is in the accompanying notes PDF.',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'checklist'},
                                         {'title': 'Measure the result',
                                          'bullets': ['Multimeter: DC voltage; black to GND, red to GPIO 18.',
                                                      'The average reading should rise and fall with duty.',
                                                      'Allow for meter lag; it cannot show individual PWM '
                                                      'pulses.'],
                                          'takeaway': '',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'focus'},
                                         {'title': 'Make a three-point bench record',
                                          'bullets': ['Observe the low, middle, and high parts of the '
                                                      'brightness ramp.',
                                                      'Record duty, predicted voltage, meter voltage, and '
                                                      'brightness.',
                                                      'A disagreement is a clue: locate it before changing '
                                                      'the code.'],
                                          'takeaway': '',
                                          'notes': 'Observe the low, middle, and high parts of the ramp.\n'
                                                   'Record duty, predicted average, measured voltage, and '
                                                   'brightness.\n'
                                                   'Allow for meter lag; compare the trend before judging '
                                                   'small errors.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'lab',
                                          'done': 'Three observations you can compare.'},
                                         {'title': 'Double the interval. What changes?',
                                          'bullets': ['Change RAMP_INTERVAL_MS from 20 to 40.',
                                                      'Predict the time needed to brighten and dim before '
                                                      'uploading.',
                                                      'The ramp should slow down while the 20 kHz carrier '
                                                      'stays the same.'],
                                          'takeaway': '',
                                          'notes': 'Change the ramp interval from 20 ms to 40 ms.\n'
                                                   'Predict how long brightening and dimming will take.\n'
                                                   'The PWM carrier should remain at 20 kHz.\n'
                                                   '\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'challenge',
                                          'prompt': 'Will the PWM frequency halve?',
                                          'answer': 'No. Only the brightness ramp slows down.',
                                          'experiment': 'Change RAMP_INTERVAL_MS from 20 ms to 40 ms. Keep '
                                                        'PWM_FREQUENCY at 20000.'},
                                         {'title': 'The voltage changes. The LED stays dark.',
                                          'bullets': ['That result points toward the LED circuit.',
                                                      'Power off, then inspect polarity, resistor, '
                                                      'breadboard rows, and ground.',
                                                      'If GPIO 18 does not change either, inspect the pin '
                                                      'assignment and PWM setup.'],
                                          'takeaway': 'Expected result: a changing duty, changing '
                                                      'brightness, and changing average voltage.',
                                          'notes': 'Disconnect power; check LED polarity, resistor, and '
                                                   'wiring.\n'
                                                   'Measure GPIO 18 after reconnecting power.\n'
                                                   'If serial output is unreadable, check 115200 baud.\n'
                                                   'Expected result: a changing duty, changing brightness, '
                                                   'and changing average voltage.\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'diagnostic',
                                          'rows': [('GPIO changes; LED dark',
                                                    'LED, resistor, breadboard',
                                                    'Repair the output circuit.'),
                                                   ('GPIO does not change',
                                                    'Pin and PWM setup',
                                                    'Check the command path.'),
                                                   ('No readable serial output',
                                                    'Port and 115200 baud',
                                                    'Restore the observation first.')]},
                                         {'title': 'If upload cannot connect',
                                          'bullets': ['Check that the selected port belongs to the ESP32.',
                                                      'During the Connecting stage, hold BOOT until writing '
                                                      'begins.',
                                                      'Release BOOT and reset with EN if needed.'],
                                          'takeaway': '',
                                          'notes': 'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'checklist'},
                                         {'title': 'Show it on the bench',
                                          'bullets': ['Point to the path that carries LED current.',
                                                      'Explain why duty changes brightness without changing '
                                                      'the HIGH voltage.',
                                                      'Choose the instrument that could prove the PWM '
                                                      'frequency.'],
                                          'takeaway': 'Keep the complete sketch and wiring diagram beside '
                                                      'the bench.',
                                          'notes': 'Why does a motor need a driver while this LED uses a '
                                                   'resistor?\n'
                                                   'What differs between PWM frequency and duty?\n'
                                                   'Which measurement would require a scope instead of a '
                                                   'meter?\n'
                                                   'Keep the complete sketch and wiring diagram beside the '
                                                   'bench.\n'
                                                   'Source: course handout. Discuss the observation before '
                                                   'moving to the next step.',
                                          'layout': 'checklist'}],
                              'closing': (None, 'What would you measure next?'),
                              'cover_image': '../figures/microcontroller.webp'},
 'power-architecture-and-adc': {'title': 'Power Architecture\nand ADC',
                                'subtitle': 'Set the rails. Measure the battery. Smooth the reading.',
                                'label': 'POWER + ADC',
                                'focus': 'REGULATE\nMEASURE\nFILTER',
                                'slides': [{'title': 'Follow power from the battery to the loads',
                                            'bullets': [],
                                            'image': '../figures/power_system.excalidraw.png',
                                            'full_figure': True,
                                            'takeaway': 'Trace the positive rails and return paths before '
                                                        'connecting the ESP32 or motors.',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'figure'},
                                           {'title': 'Add a battery reading without stopping PWM',
                                            'bullets': ['The LED ramp and heartbeat keep running.',
                                                        'A divider makes battery voltage small enough for '
                                                        'the ADC.',
                                                        'The slow task reports both the latest reading and '
                                                        'its filtered trend.'],
                                            'takeaway': '',
                                            'notes': 'Keep PWM and heartbeat running.\n'
                                                     'Measure the battery through a resistor divider.\n'
                                                     'Report raw and filtered voltage alongside the existing '
                                                     'telemetry.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'focus'},
                                           {'title': 'Two outputs. One ground reference.',
                                            'bullets': ['Buck 1 supplies 5 V to the DevKit input and 5 V '
                                                        'loads.',
                                                        'Buck 2 supplies 6 V to driver VM.',
                                                        'Their grounds remain connected; these are not '
                                                        'isolated supplies.'],
                                            'takeaway': 'Separate positive rails do not mean electrically '
                                                        'isolated supplies.',
                                            'notes': 'Buck 1: 5 V for the DevKit input and 5 V sensors.\n'
                                                     'Buck 2: 6 V for motor-driver VM.\n'
                                                     'Route motor return current directly to the ground '
                                                     'terminal.\n'
                                                     'Separate positive rails do not mean electrically '
                                                     'isolated supplies.\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'comparison',
                                            'panels': [('LOGIC INPUT',
                                                        '5.0 V',
                                                        'Buck 1 → DevKit input and 5 V loads.'),
                                                       ('MOTOR SUPPLY',
                                                        '6.0 V',
                                                        'Buck 2 → driver VM; common ground.')]},
                                           {'title': 'The motor starts. The ESP32 resets.',
                                            'bullets': ['A motor can demand much more current at startup or '
                                                        'stall.',
                                                        'A supply dip or noisy return path can disturb the '
                                                        'controller.',
                                                        'Separate regulators help; short power paths and '
                                                        'grounding still matter.'],
                                            'takeaway': '',
                                            'notes': 'Starting and stalled motors can demand large current.\n'
                                                     'Supply drops and switching noise can disturb the '
                                                     'ESP32.\n'
                                                     'Separate regulators help, but wiring and grounding '
                                                     'still matter.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'challenge',
                                            'prompt': 'The motor starts. Why did the ESP32 reset?',
                                            'answer': 'Check for a supply dip and a noisy or shared '
                                                      'high-current return path.',
                                            'experiment': 'Measure the logic rail and inspect the return '
                                                          'path before changing the firmware.'},
                                           {'title': 'Check the module at full battery voltage',
                                            'bullets': ['The pack can reach 16.8 V, not just its 14.8 V '
                                                        'nominal rating.',
                                                        'The buck input must accept that voltage and stay '
                                                        'above its output.',
                                                        'Check the output-current rating against the load it '
                                                        'must supply.'],
                                            'takeaway': '',
                                            'notes': 'A buck converter steps a higher input voltage down.\n'
                                                     'Its input rating must accept the fully charged pack.\n'
                                                     'Its output-current rating must suit the connected '
                                                     'load.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'comparison',
                                            'panels': [('PACK AT FULL CHARGE',
                                                        '$16.8\\,\\mathrm{V}$',
                                                        'The input rating must cover the charged pack.'),
                                                       ('REGULATOR OUTPUT',
                                                        '5 V / 6 V',
                                                        'Check headroom and load-current capacity.')]},
                                           {'title': 'Where does motor current return?',
                                            'bullets': ['Follow it from the motor driver back to the main '
                                                        'ground terminal.',
                                                        'It should travel through power wiring, not '
                                                        'breadboard tracks.',
                                                        'Keep the signal reference connected without '
                                                        'carrying that motor current.'],
                                            'takeaway': '',
                                            'notes': 'Battery and regulator returns meet at the main ground '
                                                     'terminal.\n'
                                                     'Motor return current should take the power wiring '
                                                     'path.\n'
                                                     'Signal ground remains connected without carrying motor '
                                                     'current.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'focus'},
                                           {'title': 'Read the 4S pack voltage',
                                            'bullets': ['Four series cells give 14.8 V nominal.',
                                                        'Fully charged pack voltage is 16.8 V.',
                                                        'The lab uses 12 V as a low-voltage threshold.'],
                                            'takeaway': '',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'calculation',
                                            'formula': '$V_{\\mathrm{pack}}=4\\times4.2\\,\\mathrm{V}$',
                                            'result': '$16.8\\,\\mathrm{V}$',
                                            'result_label': 'FULLY CHARGED 4S PACK'},
                                           {'title': 'Inspect before connecting the pack',
                                            'bullets': ['Check cell orientation, wiring, fuse, and battery '
                                                        'condition.',
                                                        'Keep the inline fuse near the battery positive '
                                                        'terminal.',
                                                        'Pack-voltage monitoring does not replace '
                                                        'individual-cell protection.'],
                                            'takeaway': '',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'checklist'},
                                           {'title': 'Set the voltage before attaching the load',
                                            'bullets': ['Leave the ESP32 input and motor VM disconnected.',
                                                        'Adjust the two outputs independently to 5.0 V and '
                                                        '6.0 V.',
                                                        'Power off before attaching loads, then recheck '
                                                        'polarity.'],
                                            'takeaway': '',
                                            'notes': 'Disconnect ESP32 VIN and motor-driver VM.\n'
                                                     'Measure Buck 1 and adjust to 5.0 V.\n'
                                                     'Measure Buck 2 and adjust to 6.0 V.\n'
                                                     'Power off before attaching loads; recheck polarity.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'lab',
                                            'done': 'Both outputs checked before connecting loads.'},
                                           {'title': 'Put 5.0 V on the meter first',
                                            'bullets': ['Measure the unloaded logic buck in DC voltage mode.',
                                                        'Turn the adjustment slowly until the output reaches '
                                                        '5.0 V.',
                                                        'Check which terminal is positive before connecting '
                                                        'the DevKit.'],
                                            'takeaway': '',
                                            'notes': 'Leave the ESP32 input disconnected.\n'
                                                     'Measure Buck 1 output in DC voltage mode.\n'
                                                     'Adjust slowly to 5.0 V and check polarity.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'lab',
                                            'done': '5.0 V and correct polarity.'},
                                           {'title': 'Now set the motor rail to 6.0 V',
                                            'bullets': ['Keep driver VM disconnected during adjustment.',
                                                        'Measure the motor buck directly and turn the '
                                                        'adjustment slowly.',
                                                        'Confirm 6.0 V and polarity before attaching the '
                                                        'driver.'],
                                            'takeaway': '',
                                            'notes': 'Leave the driver VM input disconnected.\n'
                                                     'Measure Buck 2 output in DC voltage mode.\n'
                                                     'Adjust slowly to 6.0 V and check polarity.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'lab',
                                            'done': '6.0 V and correct polarity.'},
                                           {'title': 'Check the rails before attaching loads',
                                            'bullets': ['Disconnect the battery before changing wiring.',
                                                        'Confirm the 5 V and 6 V positive rails are not '
                                                        'directly joined.',
                                                        'Confirm shared ground, then compare the wiring with '
                                                        'the schematic.'],
                                            'takeaway': '',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'checklist'},
                                           {'title': 'Inspect the regulator connections',
                                            'bullets': [],
                                            'image': '../figures/buck.PNG',
                                            'full_figure': True,
                                            'takeaway': 'Identify input, output, and ground terminals before '
                                                        'applying power.',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'figure'},
                                           {'title': 'Inspect the power distribution',
                                            'bullets': [],
                                            'image': '../figures/core.PNG',
                                            'full_figure': True,
                                            'takeaway': 'Trace each rail to its load; verify the actual '
                                                        'terminal labels.',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'figure'},
                                           {'title': 'Scale the battery voltage',
                                            'bullets': ['100 kΩ from battery to ADC node.',
                                                        '22 kΩ from ADC node to GND.',
                                                        'At 16.8 V, expect about 3.03 V.'],
                                            'takeaway': 'Measure the divider output before connecting it to '
                                                        'GPIO 32.',
                                            'image': '../figures/voltage_divider.png',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'image_right'},
                                           {'title': 'Calculate the divider output',
                                            'bullets': ['The bottom resistor receives 22 / (100 + 22) of the '
                                                        'pack voltage.',
                                                        '$16.8\\,\\mathrm{V}\\times\\frac{22}{122}\\approx3.03\\,\\mathrm{V}$ at the ADC node.',
                                                        '$12\\,\\mathrm{V}\\times\\frac{22}{122}\\approx2.16\\,\\mathrm{V}$ at the ADC node.'],
                                            'takeaway': '',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'calculation',
                                            'formula': '$V_{\\mathrm{pin}}=16.8\\,\\mathrm{V}\\times\\frac{22}{100+22}$',
                                            'result': '$3.03\\,\\mathrm{V}$',
                                            'result_label': 'DIVIDER NODE'},
                                           {'title': 'Prove the divider before connecting GPIO 32',
                                            'bullets': ['100 kΩ goes from battery positive to the '
                                                        'measurement node.',
                                                        '22 kΩ goes from that node to ground.',
                                                        'Measure the node with the ESP32 disconnected; check '
                                                        'the result against the ratio.'],
                                            'takeaway': '',
                                            'notes': 'Top resistor: 100 kΩ from battery positive to the '
                                                     'node.\n'
                                                     'Bottom resistor: 22 kΩ from the node to ground.\n'
                                                     'Measure the node with the ESP32 input disconnected.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'lab',
                                            'done': 'Node voltage agrees with the divider ratio.'},
                                           {'title': 'Locate the ADC connection',
                                            'bullets': [],
                                            'image': '../figures/divider.PNG',
                                            'full_figure': True,
                                            'takeaway': 'The measurement node connects to GPIO 32; ground '
                                                        'completes the reference.',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'figure'},
                                           {'title': 'Select an ADC1 pin',
                                            'bullets': ['The course sketch uses GPIO 32.',
                                                        'GPIO 34 is an input-only alternative if code and '
                                                        'wiring both change.',
                                                        'ADC1 avoids the original ESP32’s ADC2 Wi-Fi sharing '
                                                        'restriction.'],
                                            'takeaway': '',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'checklist'},
                                           {'title': '4095 does not mean an exact 3.3 V',
                                            'bullets': ['A raw ADC result is a code between 0 and 4095.',
                                                        'Conversion accuracy depends on the ADC range and '
                                                        'calibration.',
                                                        'This sketch requests calibrated millivolts instead '
                                                        'of assuming a perfect reference.'],
                                            'takeaway': '',
                                            'notes': 'A 12-bit raw reading spans 0–4095 counts.\n'
                                                     'A count is not automatically a fixed fraction of an '
                                                     'exact 3.3 V.\n'
                                                     'This sketch requests calibrated millivolts using '
                                                     'analogReadMilliVolts().\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'comparison',
                                            'panels': [('RAW ADC',
                                                        '0–4095',
                                                        'A conversion code, not a direct voltage.'),
                                                       ('CALIBRATED API',
                                                        'Millivolts',
                                                        'Use the range and calibration data.')]},
                                           {'title': 'One variable is the sample. One is the memory.',
                                            'bullets': ['raw_battery_voltage receives the latest '
                                                        'reconstructed measurement.',
                                                        'filtered_battery_voltage carries the previous '
                                                        'result into the next update.',
                                                        'Without that retained state, there is no moving '
                                                        'average.'],
                                            'takeaway': 'The state variables are retained between calls to '
                                                        'updateBatterySensing().',
                                            'notes': 'raw_battery_voltage holds the latest reconstructed '
                                                     'measurement.\n'
                                                     'filtered_battery_voltage holds the result carried '
                                                     'between updates.\n'
                                                     'A new sample updates the filter rather than replacing '
                                                     'its history.\n'
                                                     'The state variables are retained between calls to '
                                                     'updateBatterySensing().',
                                            'layout': 'comparison',
                                            'panels': [('RAW',
                                                        'The latest sample',
                                                        'Updated with the new measurement.'),
                                                       ('FILTERED',
                                                        'The retained state',
                                                        'Carries information from earlier samples.')]},
                                           {'title': 'Initialize and prime battery sensing',
                                            'bullets': [],
                                            'code': 'void initBatterySensing() {\n'
                                                    '  analogReadResolution(12);\n'
                                                    '  analogSetPinAttenuation(PIN_BATTERY_ADC, ADC_11db);\n'
                                                    '  raw_battery_voltage = readBatteryVoltage();\n'
                                                    '  filtered_battery_voltage = raw_battery_voltage;\n'
                                                    '}',
                                            'code_size': 17,
                                            'takeaway': 'Prime the filter with the first measurement rather '
                                                        'than starting at zero.',
                                            'notes': 'Exact executable excerpt from the full course '
                                                     'firmware; surrounding declarations and setup remain in '
                                                     'the handout.',
                                            'layout': 'code'},
                                           {'title': 'Read the pin and undo the divider',
                                            'bullets': [],
                                            'code': 'float readBatteryVoltage() {\n'
                                                    '  const uint32_t pin_voltage_millivolts =\n'
                                                    '    analogReadMilliVolts(PIN_BATTERY_ADC);\n'
                                                    '  const float pin_voltage =\n'
                                                    '    pin_voltage_millivolts / 1000.0f;\n'
                                                    '  return pin_voltage * DIVIDER_SCALE;\n'
                                                    '}',
                                            'code_size': 17,
                                            'takeaway': 'Millivolts → volts → reconstructed battery voltage.',
                                            'notes': 'Exact executable excerpt from the full course '
                                                     'firmware; surrounding declarations and setup remain in '
                                                     'the handout.',
                                            'layout': 'code'},
                                           {'title': 'Work through a battery-voltage example',
                                            'bullets': ['Measured pin voltage: $2670\\,\\mathrm{mV}=2.670\\,\\mathrm{V}$.',
                                                        'Divider scale: $\\frac{122}{22}\\approx5.545$.',
                                                        'Estimated battery voltage: $2.670\\times5.545\\approx14.81\\,\\mathrm{V}$.'],
                                            'takeaway': '',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'calculation',
                                            'formula': '$V_{\\mathrm{bat}}=2.670\\,\\mathrm{V}\\times\\frac{100+22}{22}$',
                                            'result': '$14.81\\,\\mathrm{V}$',
                                            'result_label': 'RECONSTRUCTED PACK'},
                                           {'title': 'The displayed voltage is wrong. Where?',
                                            'bullets': ['Measure battery voltage first, then the divider '
                                                        'node.',
                                                        'The node should be the battery reading divided by '
                                                        'about 5.545.',
                                                        'If those agree, inspect ADC conversion and software '
                                                        'scaling.'],
                                            'takeaway': '',
                                            'notes': 'Compare the battery voltage with a multimeter.\n'
                                                     'Compare the ADC node with battery voltage divided by '
                                                     '5.545.\n'
                                                     'A mismatch can come from resistors, wiring, ADC '
                                                     'conversion, or scaling.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'checklist'},
                                           {'title': 'A smoother line still needs to tell the truth',
                                            'bullets': ['An EMA blends the newest reading with the previous '
                                                        'result.',
                                                        'With $\\alpha$ = 0.15, the new sample contributes 15%.',
                                                        'Real sustained voltage drops must remain visible.'],
                                            'takeaway': '',
                                            'notes': 'EMA blends the new reading with the previous result.\n$\\alpha$ = 0.15: 15% new reading + 85% previous result.\nLarger $\\alpha$ responds faster; smaller $\\alpha$ smooths more.\n\nSource: course handout. Discuss the observation before moving to the next step.',
                                            'layout': 'story'},
                                           {'title': 'Work through one filter update',
                                            'bullets': ['Previous filtered result: 14.8 V. New reading: 14.0 '
                                                        'V.',
                                                        'With $\\alpha$ = 0.15: $0.15(14.0)+0.85(14.8)$.',
                                                        'The new filtered result is 14.68 V.'],
                                            'takeaway': '',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'calculation',
                                            'formula': '$y[k]=0.15(14.0\\,\\mathrm{V})+0.85(14.8\\,\\mathrm{V})$',
                                            'result': '$14.68\\,\\mathrm{V}$',
                                            'result_label': 'NEXT FILTERED VALUE'},
                                           {'title': 'Blend the new and previous readings',
                                            'bullets': [],
                                            'code': 'filtered_battery_voltage =\n'
                                                    '  (FILTER_ALPHA * raw_battery_voltage) +\n'
                                                    '  ((1.0f - FILTER_ALPHA) * filtered_battery_voltage);',
                                            'code_size': 17,
                                            'takeaway': 'Exact filter expression from updateBatterySensing(); $\\alpha$ is 0.15.',
                                            'notes': 'Teaching excerpt; use the complete course firmware for '
                                                     'upload.',
                                            'layout': 'code'},
                                           {'title': 'Which trace would you trust during a drop?',
                                            'bullets': ['Lower $\\alpha$ makes a smoother trace but reacts more slowly.',
                                                        'Higher $\\alpha$ follows changes faster and shows more noise.',
                                                        'Compare raw and filtered readings before choosing '
                                                        'the trade-off.'],
                                            'takeaway': '',
                                            'notes': 'A lower $\\alpha$ smooths more but reacts more slowly.\nA higher $\\alpha$ follows changes faster but passes more noise.\nCompare raw and filtered traces while changing only $\\alpha$.\n\nSource: course handout. Discuss the observation before moving to the next step.',
                                            'layout': 'comparison',
                                            'panels': [('LOWER $\\alpha$',
                                                        'Smoother',
                                                        'More of the previous result survives.'),
                                                       ('HIGHER $\\alpha$',
                                                        'Faster',
                                                        'More of the newest sample gets through.')]},
                                           {'title': '“50%” is only a voltage-based estimate',
                                            'bullets': ['The sketch maps 12.0–16.8 V onto 0–100%.',
                                                        'Load and battery chemistry affect that voltage.',
                                                        'Bat_Pct is a rough indicator, not a measurement of '
                                                        'remaining charge.'],
                                            'takeaway': '',
                                            'notes': 'The sketch maps 12.0–16.8 V onto 0–100%.\n'
                                                     'Voltage depends on load and battery chemistry.\n'
                                                     'Treat Bat_Pct as a rough voltage indicator, not '
                                                     'measured charge.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'comparison',
                                            'panels': [('DISPLAYED',
                                                        '50%',
                                                        'A linear position between 12.0 and 16.8 V.'),
                                                       ('ACTUAL CHARGE',
                                                        'Not measured',
                                                        'Voltage depends on load and chemistry.')]},
                                           {'title': 'Evaluate the low-battery flag',
                                            'bullets': [],
                                            'code': 'low_battery_flag =\n'
                                                    '  filtered_battery_voltage < V_BAT_EMPTY;',
                                            'code_size': 19,
                                            'takeaway': 'Exact condition from the power sketch; '
                                                        'taskTelemetry() reports the warning.',
                                            'notes': 'The power sketch uses < 12 V; the integrated encoder '
                                                     'sketch stops at <= 12 V.',
                                            'layout': 'code'},
                                           {'title': 'Retain the existing scheduled tasks',
                                            'bullets': ['100 Hz: update the PWM output.',
                                                        '10 Hz: read the battery, filter, and print '
                                                        'telemetry.',
                                                        'Once per second: toggle the heartbeat.'],
                                            'takeaway': '',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'sequence',
                                            'steps': [('100 Hz', 'PWM', 'Update the output.'),
                                                      ('10 Hz',
                                                       'BATTERY + SERIAL',
                                                       'Read, filter, and report.'),
                                                      ('1 Hz', 'HEARTBEAT', 'Keep the status LED moving.')]},
                                           {'title': 'Sample the battery in the slower task',
                                            'bullets': [],
                                            'code': '// At the beginning of taskTelemetry():\n'
                                                    'updateBatterySensing();\n'
                                                    '\n'
                                                    '// The remaining task formats and prints the '
                                                    'measurements.',
                                            'code_size': 19,
                                            'takeaway': 'The 10 Hz task reads, filters, evaluates, and '
                                                        'reports the battery measurement.',
                                            'layout': 'code'},
                                           {'title': 'Printing an alarm does not stop a motor',
                                            'bullets': ['The power lesson reports a low-battery warning.',
                                                        'The warning itself does not disconnect the battery '
                                                        'or disable drive.',
                                                        'The integrated encoder firmware additionally stops '
                                                        'and inhibits the motors.'],
                                            'takeaway': '',
                                            'notes': 'This power lesson reports a low-voltage warning.\n'
                                                     'A warning message alone does not disconnect the '
                                                     'battery.\n'
                                                     'The integrated encoder sketch also stops and inhibits '
                                                     'motor drive.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'comparison',
                                            'panels': [('POWER LESSON', 'Warn', 'Print a low-voltage alarm.'),
                                                       ('INTEGRATED SKETCH',
                                                        'Stop + inhibit',
                                                        'Also prevent motor drive at low voltage.')]},
                                           {'title': 'Wire and upload',
                                            'bullets': ['Follow the power-system diagrams in the notes.',
                                                        'Check both rails, divider output, and common '
                                                        'ground.',
                                                        'Upload the supplied sketch; open serial at 115200 '
                                                        'baud.'],
                                            'takeaway': 'Follow the DevKit power-input requirements when USB '
                                                        'and external power are present.',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'checklist'},
                                           {'title': 'Read the two voltage traces together',
                                            'bullets': ['Raw shows the latest converted sample.',
                                                        'Filtered should follow the same trend with less '
                                                        'rapid variation.',
                                                        'Compare both with the meter instead of judging the '
                                                        'plot by smoothness alone.'],
                                            'takeaway': '',
                                            'notes': 'V_bat_Raw shows the latest measurement.\n'
                                                     'V_bat_Filt should follow the same trend more '
                                                     'smoothly.\n'
                                                     'Compare battery and ADC-pin readings with a '
                                                     'multimeter.\n'
                                                     'Bat_Pct is only a rough voltage-based estimate.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'comparison',
                                            'panels': [('RAW TRACE',
                                                        'Immediate',
                                                        'Latest converted battery sample.'),
                                                       ('FILTERED TRACE',
                                                        'Smoothed',
                                                        'Follows the trend with a slower response.')]},
                                           {'title': 'Debug the measurement',
                                            'bullets': ['Zero or low: inspect the divider, pin, and voltage '
                                                        'scaling.',
                                                        'Noisy: inspect grounding, then adjust FILTER_ALPHA.',
                                                        'Alarm on acceleration: check for a real supply '
                                                        'drop.'],
                                            'takeaway': 'Do not filter away a sustained low-battery '
                                                        'condition.',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'diagnostic',
                                            'rows': [('Zero or low reading',
                                                      'Divider, GND, GPIO 32',
                                                      'Check the voltage before the code.'),
                                                     ('Noise in both traces',
                                                      'Power returns and connections',
                                                      'Fix the source before filtering.'),
                                                     ('Alarm on acceleration',
                                                      'Pack and rail under load',
                                                      'Do not hide a sustained drop.')]},
                                           {'title': 'Does the rail hold up when the load changes?',
                                            'bullets': ['Record battery, regulator-output, and ADC-node '
                                                        'voltages at idle.',
                                                        'Repeat during the test without changing the '
                                                        'measurement points.',
                                                        'Investigate a real supply drop before tuning the '
                                                        'filter.'],
                                            'takeaway': '',
                                            'notes': 'Record battery, regulator-output, and ADC-node '
                                                     'voltages.\n'
                                                     'Compare idle readings with readings during the test.\n'
                                                     'Investigate a real supply drop before changing filter '
                                                     'settings.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'checklist'},
                                           {'title': 'Leave with a usable bench record',
                                            'bullets': ['Write down both buck outputs, battery voltage, and '
                                                        'ADC-node voltage.',
                                                        'Compare the reconstructed battery reading with the '
                                                        'meter.',
                                                        'Investigate persistent error beyond the lab’s 0.10 '
                                                        'V target.'],
                                            'takeaway': '',
                                            'notes': 'Record Buck 1 and Buck 2 output voltages.\n'
                                                     'Record battery meter voltage, ADC-node voltage, and '
                                                     'telemetry.\n'
                                                     'Investigate persistent battery-reading error beyond '
                                                     'the lab’s 0.10 V target.\n'
                                                     '\n'
                                                     'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'lab',
                                            'done': 'Meter and telemetry differences explained.'},
                                           {'title': 'Explain the entire measurement path',
                                            'bullets': ['Why must the battery voltage be divided?',
                                                        'Why multiply the pin reading by 5.545?',
                                                        'Why can a smoother plot still respond too slowly?'],
                                            'takeaway': 'Keep the divider measurement, filter, and '
                                                        'low-battery decision distinct.',
                                            'notes': 'Source: course handout. Discuss the observation before '
                                                     'moving to the next step.',
                                            'layout': 'checklist'}],
                                'closing': (None, 'Bring your rail and battery readings.'),
                                'cover_image': None},
 'dc-motor-drive': {'title': 'DC Motor Drive\nand Open-Loop Control',
                    'subtitle': 'Set direction. Apply PWM. Observe how the motor responds.',
                    'label': 'MOTOR DRIVE',
                    'focus': 'DIRECTION\nDUTY\nMOTION',
                    'slides': [{'title': 'A command becomes wheel motion',
                                'bullets': ['The ESP32 chooses a direction and duty.',
                                            'The H-bridge switches the motor supply.',
                                            'The motors and chassis respond to the resulting drive.'],
                                'takeaway': '',
                                'image': '../figures/control_system_block.excalidraw.png',
                                'notes': 'ESP32 generates the command.\n'
                                         'The driver switches motor power.\n'
                                         'Motors and wheels are the plant.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'wide_figure'},
                               {'title': 'Identify the four roles',
                                'bullets': ['Command: requested direction and drive level.',
                                            'Controller and driver: compute signals and switch motor power.',
                                            'Plant: the motors, wheels, and chassis that move.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'focus'},
                               {'title': 'You command duty, not measured speed',
                                'bullets': ['This program does not read the actual motor speed.',
                                            'It applies direction and PWM, then observes the result.',
                                            'That is open-loop control.'],
                                'takeaway': '',
                                'notes': 'The program sets direction and duty without measuring speed.\n'
                                         'Load and battery voltage can change the resulting speed.\n'
                                         'Encoders add the measurement needed for later feedback control.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'comparison',
                                'panels': [('COMMAND',
                                            'Direction + duty',
                                            'This is what the program requests.'),
                                           ('SPEED',
                                            'Not measured yet',
                                            'The plant responds without speed feedback.')]},
                               {'title': 'Same duty. Different hill. Different speed.',
                                'bullets': ['A heavier load can slow the motor without changing the command.',
                                            'A lower battery voltage can change the available drive.',
                                            'Open-loop code has no speed measurement to correct the '
                                            'difference.'],
                                'takeaway': '',
                                'notes': 'Changing load can slow the motor.\n'
                                         'Changing battery voltage can change the available drive.\n'
                                         'Open-loop firmware does not measure or correct the resulting '
                                         'speed.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'challenge',
                                'prompt': 'Same duty. Will the speed stay the same on a hill?',
                                'answer': 'No guarantee: load and battery voltage can change the motion.',
                                'experiment': 'Discuss the effect of load; the next encoder lesson adds '
                                              'actual speed measurement.'},
                               {'title': 'What would let the robot correct that difference?',
                                'bullets': ['An encoder would report the actual motion.',
                                            'A speed controller could compare that reading with a target.',
                                            'First, make direction and duty control work reliably.'],
                                'takeaway': '',
                                'notes': 'An encoder supplies a measurement of actual motion.\n'
                                         'A controller could compare that measurement with a target.\n'
                                         'This lesson first establishes reliable direction and duty '
                                         'control.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'story'},
                               {'title': 'Separate logic signals from motor power',
                                'bullets': ['The ESP32 sends 3.3 V direction and PWM signals.',
                                            'Driver VM receives the regulated 6 V motor supply.',
                                            'Driver logic supply must match the specific driver’s '
                                            'requirements.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'comparison',
                                'panels': [('ESP32 SIGNALS',
                                            '3.3 V',
                                            'Direction and PWM tell the driver what to do.'),
                                           ('MOTOR POWER',
                                            '6 V',
                                            'VM provides energy to the motor outputs.')]},
                               {'title': 'The channel sees both motors',
                                'bullets': ['Two parallel motors draw current through the same driver '
                                            'output.',
                                            'Add their current demands when checking driver and supply '
                                            'ratings.',
                                            'The important worst case is a stalled pair, not just freely '
                                            'spinning wheels.'],
                                'takeaway': '',
                                'notes': 'Each side’s motors are wired in parallel.\n'
                                         'The driver channel carries the sum of their currents.\n'
                                         'Check the combined stall current against driver and supply '
                                         'ratings.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'story'},
                               {'title': 'Motors need a driver',
                                'bullets': ['Use the 6 V motor rail through the H-bridge.',
                                            'Check combined current when two motors share a channel.',
                                            'Stop the test if wheels cannot turn; a stall draws high '
                                            'current.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'focus'},
                               {'title': 'Read the speed, torque, and current trend',
                                'bullets': [],
                                'image': '../figures/dc_motor_speed_torque_curve.png',
                                'full_figure': True,
                                'takeaway': 'This is a characteristic curve, not a confirmed specification '
                                            'for the user’s motor variant.',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'figure'},
                               {'title': 'The wheel stops. The current may not.',
                                'bullets': ['A stalled motor can draw enough current to overheat.',
                                            'Increasing duty against a blocked wheel can make the problem '
                                            'worse.',
                                            'Stop the test and remove the obstruction before trying again.'],
                                'takeaway': '',
                                'notes': 'A motor that cannot turn can draw high current.\n'
                                         'Current can heat the windings and overload the driver.\n'
                                         'Stop the test rather than increasing duty against a blocked '
                                         'wheel.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'focus'},
                               {'title': 'Where can winding current go after switching?',
                                'bullets': ['The motor winding has stored energy.',
                                            'Interrupting current creates a voltage unless there is a '
                                            'suitable path.',
                                            'Use the driver’s specified recirculation protection and '
                                            'decoupling.'],
                                'takeaway': '',
                                'notes': 'Motor windings store energy while current flows.\n'
                                         'Interrupting that current can create a voltage spike.\n'
                                         'Use the driver’s specified recirculation protection and supply '
                                         'decoupling.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'story'},
                               {'title': 'The H-bridge changes direction',
                                'bullets': ['Reverse the voltage across the motor.',
                                            'GPIO controls the driver inputs.',
                                            'The driver handles power switching.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'focus'},
                               {'title': 'Follow current through the H-bridge',
                                'bullets': ['One diagonal pair applies voltage across the motor.',
                                            'The other diagonal reverses the terminal polarity.',
                                            'The ESP32 controls driver inputs rather than switching motor '
                                            'current directly.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'image': '../figures/h_brdige.webp',
                                'layout': 'image'},
                               {'title': 'Use the sign for direction',
                                'bullets': ['Positive and negative commands choose opposite directions.',
                                            'The magnitude sets PWM duty.',
                                            'A zero command requests the stop mode implemented for this '
                                            'driver.'],
                                'takeaway': '',
                                'notes': 'The sign of a signed command selects direction.\n'
                                         'Its magnitude selects PWM duty.\n'
                                         'Zero requests a stop according to the driver’s input mode.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'comparison',
                                'panels': [('SIGN', 'Direction', '+ and − choose the drive polarity.'),
                                           ('MAGNITUDE', 'Duty', '|command| sets the PWM value.')]},
                               {'title': 'Stopping has more than one meaning',
                                'bullets': ['Drive applies voltage in the chosen direction.',
                                            'Brake connects the motor terminals through the driver.',
                                            'Coast leaves the motor undriven so it slows naturally.'],
                                'takeaway': 'Input combinations depend on the actual driver truth table.',
                                'notes': 'Drive: apply motor power in the chosen direction.\n'
                                         'Brake: connect the motor terminals together through the driver.\n'
                                         'Coast: stop driving and allow the motor to slow naturally.\n'
                                         'Input combinations depend on the actual driver truth table.\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'sequence',
                                'steps': [('DRIVE', 'Apply power', 'Choose forward or reverse.'),
                                          ('BRAKE', 'Link terminals', 'Slow the motor through the driver.'),
                                          ('COAST', 'Remove drive', 'Let the motor slow naturally.')]},
                               {'title': 'Shoot-through is not a motor-current path',
                                'bullets': ['Both switches in one bridge leg must not conduct together.',
                                            'That condition can short the supply through the bridge.',
                                            'Use the integrated driver’s inputs and specified switching '
                                            'behavior.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'focus'},
                               {'title': 'Check the stop mode against the truth table',
                                'bullets': ['Brake connects the motor terminals through the driver.',
                                            'Coast leaves the output undriven.',
                                            'Do not assume every driver treats zero PWM or standby '
                                            'identically.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'checklist'},
                               {'title': 'Inspect the complete motor circuit',
                                'bullets': [],
                                'image': '../figures/schematic.png',
                                'full_figure': True,
                                'takeaway': 'Existing motor-lesson wiring; use the integrated encoder KiCad '
                                            'project when adding encoders.',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'figure'},
                               {'title': 'Connect the motor pairs',
                                'bullets': ['Left pair → Channel A.',
                                            'Right pair → Channel B.',
                                            'Keep encoder signals separate.'],
                                'takeaway': 'Confirm motor and driver ratings before powering the circuit.',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'story'},
                               {'title': 'Map the left motor channel',
                                'bullets': ['PWMA → GPIO 18.',
                                            'AIN1 / AIN2 → GPIO 25 / 27.',
                                            'Channel A output terminals feed the left motor pair.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'sequence',
                                'steps': [('GPIO 18', 'PWMA', 'Left PWM output.'),
                                          ('GPIO 25', 'AIN1', 'First direction input.'),
                                          ('GPIO 27', 'AIN2', 'Second direction input.')]},
                               {'title': 'Map the right motor channel',
                                'bullets': ['PWMB → GPIO 19.',
                                            'BIN1 / BIN2 → GPIO 26 / 33.',
                                            'Channel B output terminals feed the right motor pair.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'sequence',
                                'steps': [('GPIO 19', 'PWMB', 'Right PWM output.'),
                                          ('GPIO 26', 'BIN1', 'First direction input.'),
                                          ('GPIO 33', 'BIN2', 'Second direction input.')]},
                               {'title': 'Keep the supporting functions connected',
                                'bullets': ['STBY → GPIO 5.',
                                            'Battery divider → GPIO 32.',
                                            'Heartbeat LED and series resistor → GPIO 4.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'sequence',
                                'steps': [('GPIO 5', 'STBY', 'Driver enable.'),
                                          ('GPIO 32', 'BATTERY', 'Divider measurement.'),
                                          ('GPIO 4', 'HEARTBEAT', 'Status LED and resistor.')]},
                               {'title': '“Forward” depends on how the motors are mounted',
                                'bullets': ['Left and right motors face opposite ways on the chassis.',
                                            'The same electrical direction may produce different wheel '
                                            'directions.',
                                            'Check with wheels lifted; power off before correcting wiring.'],
                                'takeaway': '',
                                'notes': 'Left and right motors are mounted on opposite sides.\n'
                                         'An electrical direction setting may rotate wheels differently.\n'
                                         'With power off, correct wiring before repeating a lifted-wheel '
                                         'test.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'comparison',
                                'panels': [('ELECTRICAL',
                                            'Terminal polarity',
                                            'The driver determines which terminal is positive.'),
                                           ('MECHANICAL',
                                            'Wheel direction',
                                            'Mounting decides what that does to the chassis.')]},
                               {'title': 'Lift the wheels before the first command',
                                'bullets': ['Verify common ground and inspect for shorts with power off.',
                                            'Confirm the 5 V logic input and 6 V motor rail.',
                                            'Make sure the wheels can turn freely before uploading the '
                                            'demo.'],
                                'takeaway': '',
                                'notes': 'Power off: inspect common ground and check for shorts.\n'
                                         'Confirm Buck 1 = 5 V and Buck 2 = 6 V.\n'
                                         'Lift the wheels clear of the bench.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'lab',
                                'done': 'Wheels lifted. Rails checked. Direction test ready.'},
                               {'title': 'Walk through driver initialization',
                                'bullets': ['Start with STBY LOW and direction outputs LOW.',
                                            'Configure separate hardware PWM channels for left and right.',
                                            'Set both duties to zero before enabling drive.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'checklist'},
                               {'title': 'Represent the chassis command',
                                'bullets': [],
                                'code': 'void driveRobot(int16_t left_duty, int16_t right_duty) {\n'
                                        '  left_command_duty = left_duty;\n'
                                        '  right_command_duty = right_duty;\n'
                                        '  setLeftMotorSpeed(left_command_duty);\n'
                                        '  setRightMotorSpeed(right_command_duty);\n'
                                        '}',
                                'code_size': 17,
                                'takeaway': 'The high-level command delegates to separate left and right '
                                            'channel functions.',
                                'notes': 'Exact executable excerpt from the full course firmware; '
                                         'surrounding declarations and setup remain in the handout.',
                                'layout': 'code'},
                               {'title': 'Apply a positive left command',
                                'bullets': [],
                                'code': 'duty_count = constrain(duty_count, -255, 255);\n'
                                        'if (duty_count > 0) {\n'
                                        '  digitalWrite(PIN_AIN1, HIGH);\n'
                                        '  digitalWrite(PIN_AIN2, LOW);\n'
                                        '  ledcWrite(PIN_PWMA, static_cast<uint8_t>(duty_count));\n'
                                        '}',
                                'code_size': 17,
                                'takeaway': 'Positive-command branch from setLeftMotorSpeed(); the full '
                                            'function also handles reverse and zero.',
                                'notes': 'Teaching excerpt; use the complete course firmware for upload.',
                                'layout': 'code'},
                               {'title': 'Apply a negative left command',
                                'bullets': [],
                                'code': '// Inside the duty_count < 0 branch:\n'
                                        'digitalWrite(PIN_AIN1, LOW);\n'
                                        'digitalWrite(PIN_AIN2, HIGH);\n'
                                        'ledcWrite(PIN_PWMA, static_cast<uint8_t>(-duty_count));',
                                'code_size': 17,
                                'takeaway': 'The sign selects direction; the PWM write receives the positive '
                                            'magnitude.',
                                'notes': 'Teaching excerpt; use the complete course firmware for upload.',
                                'layout': 'code'},
                               {'title': 'Read the open-loop demonstration',
                                'bullets': ['The original lesson cycles forward, reverse, turn, and stop.',
                                            'Each phase lasts two seconds in that demonstration.',
                                            'Inspect direction with the wheels lifted before allowing '
                                            'travel.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'sequence',
                                'steps': [('01', 'FORWARD', 'Both commands positive.'),
                                          ('02', 'REVERSE', 'Both commands negative.'),
                                          ('03', 'TURN / STOP', 'Opposite signs, then zero.')]},
                               {'title': 'Make the two sides disagree on purpose',
                                'bullets': ['Equal forward commands request straight travel.',
                                            'Opposite signs request a turn in place.',
                                            'Watch the actual wheel direction: traction and motor '
                                            'differences still matter.'],
                                'takeaway': '',
                                'notes': 'Equal forward commands request straight motion.\n'
                                         'Opposite signs request a turn in place.\n'
                                         'Real motion still depends on traction, load, and motor '
                                         'differences.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'comparison',
                                'panels': [('STRAIGHT REQUEST',
                                            '+180 / +180',
                                            'Both sides receive forward duty.'),
                                           ('TURN REQUEST',
                                            '−150 / +150',
                                            'The sides receive opposite signs.')]},
                               {'title': 'Retain the full task schedule',
                                'bullets': ['100 Hz: choose and apply the motor command.',
                                            '10 Hz: update battery telemetry and print status.',
                                            'Once per second: toggle the heartbeat.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'sequence',
                                'steps': [('100 Hz', 'MOTION', 'Choose and apply duty.'),
                                          ('10 Hz', 'TELEMETRY', 'Battery reading and status.'),
                                          ('1 Hz', 'HEARTBEAT', 'Toggle the LED.')]},
                               {'title': 'Understand the battery reading in this lesson',
                                'bullets': ['The original motor sketch estimates voltage from raw ADC '
                                            'counts.',
                                            'The power and integrated encoder sketches use calibrated '
                                            'millivolts.',
                                            'Compare with a meter before relying on the displayed voltage.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'comparison',
                                'panels': [('ORIGINAL MOTOR SKETCH',
                                            'Raw ADC estimate',
                                            'Uses counts and an assumed reference.'),
                                           ('INTEGRATED SKETCH',
                                            'Calibrated mV',
                                            'Uses analogReadMilliVolts().')]},
                               {'title': 'Use the integrated sketch for guarded reversals',
                                'bullets': ['The encoder firmware starts stopped and accepts f, r, and s.',
                                            'It requires a stop before a new manual direction command.',
                                            'Its automatic sequence includes a stop interval and low-battery '
                                            'inhibition.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'sequence',
                                'steps': [('s', 'STOP', 'Exit automatic motion if active.'),
                                          ('WAIT', 'LET WHEELS STOP', 'Do not reverse while moving.'),
                                          ('r', 'REVERSE', 'Request the next manual direction.')]},
                               {'title': 'Upload and observe',
                                'bullets': ['Use the complete motor-drive sketch in the notes.',
                                            'Check that direction changes match the commands.',
                                            'Observe how increasing duty changes motion.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'lab',
                                'done': 'Both channels respond to the intended commands.'},
                               {'title': 'Keep the probes still when direction changes',
                                'bullets': ['Put the meter across the two motor output terminals.',
                                            'Reverse the command without swapping the probes.',
                                            'The measured polarity should reverse; average magnitude '
                                            'generally rises with duty.'],
                                'takeaway': '',
                                'notes': 'Keep the probes in the same positions across OUT1 and OUT2.\n'
                                         'Polarity should reverse when direction reverses.\n'
                                         'Average magnitude generally increases with duty.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'checklist'},
                               {'title': 'Record the command and the response',
                                'bullets': ['For each phase, record left and right duty signs.',
                                            'Record motor-terminal voltage polarity without moving the '
                                            'probes.',
                                            'Compare the observed wheel direction with the requested chassis '
                                            'motion.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'lab',
                                'done': 'Command sign, voltage polarity, and wheel direction recorded.'},
                               {'title': 'Only the left side moves. Compare the paths.',
                                'bullets': ['Check the right PWM and direction pins against their '
                                            'assignments.',
                                            'Compare the two channels’ power and enable conditions.',
                                            'Disconnect power before inspecting the right motor pair’s '
                                            'wiring.'],
                                'takeaway': '',
                                'notes': 'Compare each side’s PWM and direction pins.\n'
                                         'Check that both channels have their intended wiring.\n'
                                         'Power off before inspecting the motor-pair connections.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'diagnostic',
                                'rows': [('Left moves; right silent',
                                          'Right PWM and direction pins',
                                          'Compare assignments with the code.'),
                                         ('Inputs look correct',
                                          'Power and enable',
                                          'Compare against the working side.'),
                                         ('Still no motion',
                                          'Right pair’s wiring',
                                          'Power off before inspecting outputs.')]},
                               {'title': 'Equal duty is not proof of straight travel',
                                'bullets': ['Both sides can receive the same command and turn at different '
                                            'speeds.',
                                            'Load, traction, and motor differences remain unmeasured here.',
                                            'Encoders make that difference visible.'],
                                'takeaway': '',
                                'notes': 'Equal duty is equal command, not guaranteed equal wheel speed.\n'
                                         'Do not use duty as a substitute for measured RPM.\n'
                                         'The encoder lesson adds the measurements needed to see the '
                                         'difference.\n'
                                         '\n'
                                         'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'comparison',
                                'panels': [('EQUAL DUTY',
                                            'Same request',
                                            'The program sends matching commands.'),
                                           ('WHEEL SPEED',
                                            'May differ',
                                            'Load, motor variation, and traction still matter.')]},
                               {'title': 'Debug in order',
                                'bullets': ['STBY: confirm the driver is enabled.',
                                            'VM: confirm motor power reaches the driver.',
                                            'Inputs: check direction, PWM, and pin assignments.',
                                            'Power off: inspect motor and output wiring before replacing '
                                            'parts.'],
                                'takeaway': '',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'diagnostic',
                                'rows': [('Neither side moves',
                                          'STBY and VM',
                                          'Enable and motor supply present?'),
                                         ('One side is silent',
                                          'PWM, direction, wiring',
                                          'Compare it with the working side.'),
                                         ('Wrong direction',
                                          'Terminal polarity and mounting',
                                          'Power off before correcting wires.')]},
                               {'title': 'Prove the motor interface works',
                                'bullets': ['Both sides respond to their own commands.',
                                            'Direction changes match terminal-polarity changes.',
                                            'Telemetry and heartbeat continue while motors are commanded.'],
                                'takeaway': 'Keep the full firmware; the next lesson adds motion sensing to '
                                            'this system.',
                                'notes': 'Source: course handout. Discuss the observation before moving to '
                                         'the next step.',
                                'layout': 'checklist'}],
                    'closing': (None, 'What changed between command and motion?'),
                    'cover_image': None},
 'embedded-software': {'title': 'Embedded Software\nand Multitasking',
                       'subtitle': 'Keep tasks short. Schedule by time. Observe the timing.',
                       'label': 'EMBEDDED SOFTWARE',
                       'focus': 'CHECK\nRUN\nRETURN',
                       'slides': [{'title': 'Fade an LED. Print data. Keep the heartbeat.',
                                   'bullets': ['All three jobs share one loop.',
                                               'If one job waits too long, the others wait behind it.',
                                               'Build a schedule that keeps each task short enough to '
                                               'return.'],
                                   'takeaway': '',
                                   'notes': 'Change PWM duty regularly.\n'
                                            'Send measurements without overwhelming the serial link.\n'
                                            'Maintain a visible heartbeat while the other work runs.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'story'},
                                  {'title': 'See where the loop stops progressing',
                                   'bullets': [],
                                   'image': '../figures/monolithic.excalidraw.png',
                                   'full_figure': True,
                                   'takeaway': 'A delay pauses this task’s loop; interrupts and other ESP32 '
                                               'tasks can still run.',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'figure'},
                                  {'title': 'What waits during delay(500)?',
                                   'bullets': ['The task running loop() pauses for half a second.',
                                               'Its later work cannot run until that delay finishes.',
                                               'ESP32 interrupts and other operating-system tasks can still '
                                               'run.'],
                                   'takeaway': '',
                                   'notes': 'delay() pauses the task running loop().\n'
                                            'Other work in that loop must wait.\n'
                                            'ESP32 interrupts and other OS tasks can still run.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'story'},
                                  {'title': 'If it is not time yet, move on',
                                   'bullets': ['Read the timestamp and check elapsed time.',
                                               'Run one short task only when its interval has passed.',
                                               'Otherwise, let the loop check the next job.'],
                                   'takeaway': '',
                                   'notes': 'Read the current timestamp.\n'
                                            'If the interval has not elapsed, continue to another task.\n'
                                            'If it has elapsed, do a short unit of work and return.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'checklist'},
                                  {'title': 'Keep the time units explicit',
                                   'bullets': ['millis() returns elapsed milliseconds.',
                                               'micros() returns elapsed microseconds.',
                                               'A 10 ms period is 10,000 µs; compare timestamps in matching '
                                               'units.'],
                                   'takeaway': '',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'story'},
                                  {'title': 'Check elapsed time',
                                   'bullets': [],
                                   'takeaway': 'Use millis() for milliseconds or micros() for microseconds.',
                                   'code': 'if ((uint32_t)(current_time - previous_time) >= INTERVAL) {\n'
                                           '    previous_time += INTERVAL;\n'
                                           '    execute_task();\n'
                                           '}',
                                   'notes': 'Teaching excerpt; use the complete course firmware for upload.',
                                   'layout': 'code'},
                                  {'title': 'Two timestamp updates, two schedules',
                                   'bullets': ['previous = now schedules from the actual execution time.',
                                               'previous += interval keeps the original timing grid.',
                                               'Neither policy makes a slow task finish sooner.'],
                                   'takeaway': 'Use unsigned timestamps and elapsed-time subtraction across '
                                               'rollover.',
                                   'notes': '+= INTERVAL keeps the original timing grid.\n'
                                            '= current_time schedules from the actual execution time.\n'
                                            'Neither approach can rescue a task that takes too long.\n'
                                            'Use unsigned timestamps and elapsed-time subtraction across '
                                            'rollover.\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'comparison',
                                   'panels': [('RESET TO NOW',
                                               'previous = now',
                                               'Next run follows actual execution.'),
                                              ('KEEP THE GRID',
                                               'previous += interval',
                                               'Next run follows the intended schedule.')]},
                                  {'title': 'The 10 ms task runs at 12 ms. Then what?',
                                   'bullets': ['Reset to the actual time and the next target becomes 22 ms.',
                                               'Advance the original grid and the next target remains 20 ms.',
                                               'Choose the behavior deliberately rather than treating the '
                                               'two forms as identical.'],
                                   'takeaway': '',
                                   'notes': 'A task intended for 10 ms actually runs at 12 ms.\n'
                                            'Resetting its timestamp to 12 ms targets 22 ms next.\n'
                                            'Advancing by 10 ms retains the original 20 ms target.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'comparison',
                                   'panels': [('RESET AT 12 ms', '22 ms', 'Ten milliseconds after this run.'),
                                              ('ADVANCE THE GRID',
                                               '20 ms',
                                               'The original next scheduled slot.')]},
                                  {'title': 'Keeping the grid does not guarantee the deadline',
                                   'bullets': ['If the loop falls behind, due calls can run close together.',
                                               'Repeated catch-up work can consume time intended for other '
                                               'tasks.',
                                               'Keep each job short and inspect the timing after adding '
                                               'work.'],
                                   'takeaway': '',
                                   'notes': 'A long-running task can put the loop behind schedule.\n'
                                            'Repeated catch-up calls may run close together.\n'
                                            'Choose a policy deliberately and keep each task short.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'story'},
                                  {'title': 'The timer wraps. Elapsed time can still work.',
                                   'bullets': ['Store timestamps as unsigned values.',
                                               'Use now − previous instead of comparing against previous + '
                                               'interval.',
                                               'The observations must be less than one full counter cycle '
                                               'apart.'],
                                   'takeaway': '',
                                   'notes': 'Unsigned timestamps wrap back to zero.\n'
                                            'Subtracting now − previous preserves elapsed time across one '
                                            'wrap.\n'
                                            'The two samples must be less than a full counter cycle apart.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'focus'},
                                  {'title': 'Try a small rollover example',
                                   'bullets': [],
                                   'code': 'const uint32_t previous = 0xFFFFFFF0u;\n'
                                           'const uint32_t now = 0x00000020u;\n'
                                           'const uint32_t elapsed = now - previous;\n'
                                           '// elapsed is 48, even though now < previous.',
                                   'code_size': 17,
                                   'takeaway': 'Illustrative arithmetic example; avoid testing now >= '
                                               'previous + interval.',
                                   'notes': 'Teaching excerpt; use the complete course firmware for upload.',
                                   'layout': 'code'},
                                  {'title': 'Cooperative tasks return quickly',
                                   'bullets': ['Check whether a task is due.',
                                               'Do a small amount of work.',
                                               'Return and check the next task.'],
                                   'takeaway': '',
                                   'image': '../figures/non_blocking_loop.excalidraw.png',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'image'},
                                  {'title': 'Give each task its own timestamp',
                                   'bullets': ['A motion timestamp belongs to the motion task.',
                                               'Telemetry and heartbeat keep separate timestamps.',
                                               'One task running does not reset the other tasks’ schedules.'],
                                   'takeaway': '',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'checklist'},
                                  {'title': 'Two jobs can be due on the same loop pass',
                                   'bullets': ['Use independent if checks for motion, telemetry, and '
                                               'heartbeat.',
                                               'An else-if chain would skip later checks once one branch '
                                               'runs.',
                                               'Each task needs a chance to run when it is due.'],
                                   'takeaway': '',
                                   'notes': 'Check motion, telemetry, and heartbeat with separate if '
                                            'statements.\n'
                                            'Two or more tasks may be due on the same pass.\n'
                                            'Using else-if would postpone later due tasks.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'checklist'},
                                  {'title': 'Three rates in one loop',
                                   'bullets': ['100 Hz: update the PWM ramp.',
                                               '10 Hz: report telemetry.',
                                               'Once per second: toggle the heartbeat LED.'],
                                   'takeaway': '',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'sequence',
                                   'steps': [('100 Hz', 'MOTION', 'Update PWM every 10 ms.'),
                                             ('10 Hz', 'TELEMETRY', 'Print every 100 ms.'),
                                             ('1 Hz', 'HEARTBEAT', 'Toggle once per second.')]},
                                  {'title': 'Read the scheduler intervals',
                                   'bullets': [],
                                   'code': 'const uint32_t INTERVAL_CORE_LOOP_US = 10000;\n'
                                           'const uint32_t INTERVAL_TELEMETRY_MS = 100;\n'
                                           'const uint32_t INTERVAL_HEARTBEAT_MS = 1000;',
                                   'code_size': 17,
                                   'takeaway': 'The full firmware uses these intervals for motion, '
                                               'telemetry, and heartbeat.',
                                   'notes': 'Teaching excerpt; use the complete course firmware for upload.',
                                   'layout': 'code'},
                                  {'title': 'Ten milliseconds is the budget, not the work',
                                   'bullets': ['The 100 Hz schedule gives a 10,000 µs period.',
                                               'Execution time is how long one call occupies the processor.',
                                               'Leave room in the period for everything else the loop must '
                                               'do.'],
                                   'takeaway': '',
                                   'notes': 'Period: time between scheduled runs, here 10,000 µs.\n'
                                            'Execution time: time spent inside one task call.\n'
                                            'Short execution leaves room for the other scheduled work.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'comparison',
                                   'panels': [('PERIOD', '10,000 µs', 'The spacing between scheduled slots.'),
                                              ('EXECUTION',
                                               'Measured work',
                                               'The time one task call occupies.')]},
                                  {'title': 'Measure execution time and jitter',
                                   'bullets': ['A 100 Hz task has a 10,000 µs period.',
                                               'Its execution should take much less than that period.',
                                               'Jitter_us reports lateness against the scheduled slot.'],
                                   'takeaway': '',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'checklist'},
                                  {'title': 'Measure the work you actually run',
                                   'bullets': [],
                                   'code': 'const uint32_t execution_start_us = micros();\n'
                                           '// Apply PWM and update the ramp here.\n'
                                           'loop_execution_time_us = micros() - execution_start_us;\n'
                                           'if (loop_execution_time_us > max_execution_time_us) {\n'
                                           '  max_execution_time_us = loop_execution_time_us;\n'
                                           '}',
                                   'code_size': 17,
                                   'takeaway': 'Timing excerpt from task_motion_control(); the comment '
                                               'replaces the PWM work.',
                                   'notes': 'Teaching excerpt; use the complete course firmware for upload.',
                                   'layout': 'code'},
                                  {'title': 'Read timing diagnostics carefully',
                                   'bullets': ['ExecTime_us reports the latest measured motion-task '
                                               'duration.',
                                               'MaxExec_us retains the largest observed duration.',
                                               'The lesson’s Jitter_us measures lateness relative to the '
                                               'scheduled slot.'],
                                   'takeaway': 'Illustrative timer log; compare with the task timing fields '
                                               'from your own sketch.',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'image': '../figures/timer.webp',
                                   'layout': 'wide_figure'},
                                  {'title': 'Count the bits in a UART frame',
                                   'bullets': [],
                                   'image': '../../communication-protocols/figures/uart_8n1.png',
                                   'full_figure': True,
                                   'takeaway': '8-N-1 uses one start bit, eight data bits, and one stop bit '
                                               'per byte.',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'figure'},
                                  {'title': 'The message leaves slower than the code writes it',
                                   'bullets': ['The program formats bytes and adds them to serial output.',
                                               'The interface transmits those bytes at its configured rate.',
                                               'If production outruns transmission, the output buffer '
                                               'fills.'],
                                   'takeaway': 'A filled output buffer can make a write wait and delay the '
                                               'loop.',
                                   'notes': 'The program formats a message and writes it to serial output.\n'
                                            'The interface transmits the buffered bytes at the selected baud '
                                            'rate.\n'
                                            'If messages arrive faster than they leave, the buffer fills.\n'
                                            'A filled output buffer can make a write wait and delay the '
                                            'loop.\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'focus'},
                                  {'title': 'Work through the serial bandwidth budget',
                                   'bullets': ['115200 bits/s divided by 10 bits/byte gives 11520 bytes/s.',
                                               'A 120-byte line at 100 Hz needs 12000 bytes/s.',
                                               'At 10 Hz the same line needs 1200 bytes/s, leaving more '
                                               'capacity.'],
                                   'takeaway': '',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'calculation',
                                   'formula': '$R=\\frac{115\\,200\\,\\mathrm{bit/s}}{10\\,\\mathrm{bit/byte}}$',
                                   'result': '$11\\,520$',
                                   'result_label': 'BYTES PER SECOND'},
                                  {'title': 'A print call can become a wait',
                                   'bullets': ['A finite output buffer cannot absorb unlimited logging.',
                                               'Once full, a write may wait for transmission space.',
                                               'The next cooperative task then starts late.'],
                                   'takeaway': '',
                                   'notes': 'The serial interface has finite transmission capacity.\n'
                                            'Output buffers eventually fill if production exceeds '
                                            'transmission.\n'
                                            'A write can then wait, delaying later cooperative tasks.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'focus'},
                                  {'title': 'Move the conversation out of the fast task',
                                   'bullets': ['Let the fast task update the output and return.',
                                               'Print short measurements at 10 Hz in the slower task.',
                                               'Measure timing again after changing the amount of logging.'],
                                   'takeaway': '',
                                   'notes': 'Print short telemetry lines at 10 Hz.\n'
                                            'Use labels and numbers, with one newline per sample.\n'
                                            'Observe whether added logging affects timing.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'checklist'},
                                  {'title': 'Keep a plotter sample on one line',
                                   'bullets': [],
                                   'code': 'Serial.printf("PWM_Duty:%u,Theoretical_V:%.3f\\n",\n'
                                           '              current_duty_count,\n'
                                           '              (current_duty_count / 255.0f) * 3.3f);',
                                   'code_size': 17,
                                   'takeaway': 'Illustrative short sample; the full sketch also prints '
                                               'timing fields.',
                                   'notes': 'Teaching excerpt; use the complete course firmware for upload.',
                                   'layout': 'code'},
                                  {'title': 'Use formatting that matches the data',
                                   'bullets': ['Label each numeric series.',
                                               'Use Serial.printf() for formatted placeholders.',
                                               'End each sample with a newline so the plotter sees separate '
                                               'records.'],
                                   'takeaway': 'Illustrative timer log; compare with the task timing fields '
                                               'from your own sketch.',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'checklist'},
                                  {'title': 'Wire PWM and heartbeat as separate outputs',
                                   'bullets': [],
                                   'image': '../figures/led.PNG',
                                   'full_figure': True,
                                   'takeaway': 'GPIO 18 drives the PWM LED; GPIO 4 drives the heartbeat LED.',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'figure'},
                                  {'title': 'Initialize before starting the schedule',
                                   'bullets': ['Configure output pins and begin serial communication.',
                                               'Initialize PWM and start at zero duty.',
                                               'Capture initial timestamps after setup work completes.'],
                                   'takeaway': '',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'checklist'},
                                  {'title': 'Toggle the heartbeat once per call',
                                   'bullets': [],
                                   'code': 'void task_heartbeat() {\n'
                                           '  heartbeat_state = !heartbeat_state;\n'
                                           '  digitalWrite(\n'
                                           '    PIN_HEARTBEAT_LED,\n'
                                           '    heartbeat_state ? HIGH : LOW\n'
                                           '  );\n'
                                           '}',
                                   'code_size': 17,
                                   'takeaway': 'A toggle each second produces a two-second complete on/off '
                                               'cycle.',
                                   'notes': 'Exact executable excerpt from the full course firmware; '
                                            'surrounding declarations and setup remain in the handout.',
                                   'layout': 'code'},
                                  {'title': 'Schedule telemetry independently',
                                   'bullets': [],
                                   'code': 'if ((uint32_t)(current_time_ms - last_telemetry_time_ms) >=\n'
                                           '    INTERVAL_TELEMETRY_MS) {\n'
                                           '  last_telemetry_time_ms += INTERVAL_TELEMETRY_MS;\n'
                                           '  task_telemetry();\n'
                                           '}',
                                   'code_size': 17,
                                   'takeaway': 'Exact scheduling logic with comments omitted; the motion and '
                                               'heartbeat checks are separate.',
                                   'notes': 'Teaching excerpt; use the complete course firmware for upload.',
                                   'layout': 'code'},
                                  {'title': 'Check UART wiring when using an external link',
                                   'bullets': ['Power off: verify transmitter-to-receiver wiring and common '
                                               'ground.',
                                               'Use signal levels compatible with the ESP32.',
                                               'At idle, an enabled ESP32 TX output is normally near 3.3 V.'],
                                   'takeaway': '',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'image': '../figures/uart.webp',
                                   'layout': 'wide_figure'},
                                  {'title': 'A meter sees voltage, not the message',
                                   'bullets': ['Use it to check supply voltage and the UART idle level.',
                                               'During traffic it may show a data-dependent average.',
                                               'Use serial decoding or a logic analyzer to inspect the '
                                               'bytes.'],
                                   'takeaway': '',
                                   'notes': 'A meter can check supply and idle signal voltage.\n'
                                            'During traffic, it may show a data-dependent average.\n'
                                            'Use serial decoding or a logic analyzer to inspect the actual '
                                            'data.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'story'},
                                  {'title': 'Wire and run the scheduler',
                                   'bullets': ['GPIO 18: PWM LED; GPIO 4: heartbeat LED.',
                                               'Check resistors, polarity, ground, and shorts before power.',
                                               'Upload the sketch; open Serial Plotter at 115200 baud.'],
                                   'takeaway': '',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'checklist'},
                                  {'title': 'What you should see',
                                   'bullets': ['PWM_Duty and Theoretical_V rise and fall together.',
                                               'ExecTime_us stays well below 10,000 µs.',
                                               'Heartbeat changes state once per second.'],
                                   'takeaway': 'Illustrative timer log; compare with the task timing fields '
                                               'from your own sketch.',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'checklist'},
                                  {'title': 'Measure once before changing anything',
                                   'bullets': ['Record typical and maximum task execution time.',
                                               'Observe the line rate and heartbeat regularity.',
                                               'Those baseline readings let you judge the next experiment.'],
                                   'takeaway': '',
                                   'notes': 'Record typical and maximum task execution time.\n'
                                            'Observe telemetry rate and heartbeat regularity.\n'
                                            'Keep these results to compare with later changes.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'lab',
                                   'done': 'A baseline to compare against the next change.'},
                                  {'title': 'Can logging upset the heartbeat?',
                                   'bullets': ['Increase the logging rate while keeping each message the '
                                               'same size.',
                                               'Watch schedule lateness and the heartbeat as output '
                                               'increases.',
                                               'Return to 10 Hz and check whether the symptoms disappear.'],
                                   'takeaway': '',
                                   'notes': 'Increase logging gradually while keeping messages the same '
                                            'size.\n'
                                            'Observe execution diagnostics, schedule lateness, and '
                                            'heartbeat.\n'
                                            'Restore 10 Hz and check whether timing improves.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'challenge',
                                   'prompt': 'What fails first as logging gets faster?',
                                   'answer': 'Observe the timing and heartbeat; compare with the 10 Hz '
                                             'baseline.',
                                   'experiment': 'Increase logging frequency while keeping the number of '
                                                 'bytes per line the same.'},
                                  {'title': 'Put a delay in a disposable copy',
                                   'bullets': ['Add a short blocking delay to the fast task in a temporary '
                                               'sketch.',
                                               'Predict which other jobs will start late.',
                                               'Remove it and repeat the same measurements.'],
                                   'takeaway': '',
                                   'notes': 'In a temporary copy, add a short blocking delay to the fast '
                                            'task.\n'
                                            'Predict which other jobs will be delayed.\n'
                                            'Remove it and compare the same measurements.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'lab',
                                   'done': 'Prediction checked, delay removed, baseline restored.'},
                                  {'title': 'The heartbeat stutters. Follow the time.',
                                   'bullets': ['Look for blocking delays and long waiting loops.',
                                               'Reduce serial output and compare with the baseline.',
                                               'Move slow work away from the fast task, one change at a '
                                               'time.'],
                                   'takeaway': '',
                                   'notes': 'Look for blocking delays or long waiting loops.\n'
                                            'Reduce serial output and compare timing.\n'
                                            'Move slow work out of the fast task.\n'
                                            '\n'
                                            'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'diagnostic',
                                   'rows': [('Heartbeat becomes irregular',
                                             'Delay or wait inside a task',
                                             'Remove the blocking work.'),
                                            ('Timing worsens with logging',
                                             'Message size and print rate',
                                             'Return to 10 Hz and compare.'),
                                            ('Execution time spikes',
                                             'Work inside the fast task',
                                             'Move slow work, then measure again.')]},
                                  {'title': 'Explain the scheduler from one loop pass',
                                   'bullets': ['Which tasks are due now?',
                                               'How long does each task occupy the loop?',
                                               'What evidence shows that logging is delaying other work?'],
                                   'takeaway': 'Carry the scheduler forward when adding battery sensing, '
                                               'motors, and encoders.',
                                   'notes': 'Source: course handout. Discuss the observation before moving '
                                            'to the next step.',
                                   'layout': 'checklist'}],
                       'closing': (None, 'Which task used the time?'),
                       'cover_image': '../figures/embedded_software.webp'},
 'quadrature_encoders': {'title': 'GA N20 Encoders\nand Speed Measurement',
                         'subtitle': 'Count shaft pulses. Check direction. Calibrate speed.',
                         'label': 'GA N20 / 6 V / 300 RPM',
                         'focus': 'COUNT\nDIRECTION\nSPEED',
                         'slides': [{'title': 'Now ask the wheel what actually happened',
                                     'bullets': ['Motor duty tells you what was requested.',
                                                 'The encoder tells you how much the shaft moved.',
                                                 'Keep motor control, battery sensing, scheduling, and '
                                                 'heartbeat running alongside it.'],
                                     'takeaway': '',
                                     'notes': 'Keep motor control, battery sensing, heartbeat, and '
                                              'scheduling.\n'
                                              'Read one rear-mounted encoder on each side.\n'
                                              'Measure counts first, then calibrate speed.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'story'},
                                    {'title': 'Use the encoder on the motor',
                                     'bullets': ['The rear encoder measures the motor shaft.',
                                                 'The gearbox reduces output speed.',
                                                 'A and B provide the direction signal.'],
                                     'takeaway': '6 V / 300 RPM describes the motor, not the encoder supply '
                                                 'or count.',
                                     'image': '../figures/n20_encoder_layout.png',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'image'},
                                    {'title': '300 RPM does not tell you the count',
                                     'bullets': ['6 V / 300 RPM describes the motor rating.',
                                                 'It does not specify the encoder supply, pulses per turn, '
                                                 'or connector order.',
                                                 'Verify the board and measure counts before reporting '
                                                 'speed.'],
                                     'takeaway': '',
                                     'notes': 'The supplied motors are rated 6 V and 300 RPM.\n'
                                              'Those values do not establish encoder supply voltage or pulse '
                                              'count.\n'
                                              'The connector pin order and actual gear ratio still need '
                                              'verification.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'comparison',
                                     'panels': [('MOTOR RATING',
                                                 '6 V / 300 RPM',
                                                 'Known from the supplied motor rating.'),
                                                ('ENCODER DETAILS',
                                                 'Verify separately',
                                                 'Supply, pulse count, and connector order.')]},
                                    {'title': 'The encoder turns faster than the wheel',
                                     'bullets': ['It measures the motor shaft before the reduction gears.',
                                                 'The gearbox makes several motor turns correspond to one '
                                                 'wheel turn.',
                                                 'Wheel CPR therefore depends on both encoder pulses and the '
                                                 'gear ratio.'],
                                     'takeaway': '',
                                     'notes': 'The encoder sees the motor shaft before the reduction gears.\n'
                                              'The wheel turns more slowly than that shaft.\n'
                                              'Counts per wheel turn include both the encoder count and '
                                              'reduction ratio.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'focus'},
                                    {'title': 'A and B reveal direction',
                                     'bullets': ['Count rising edges on A.',
                                                 'Read B to choose +1 or −1.',
                                                 'Verify forward sign on the robot.'],
                                     'takeaway': '',
                                     'image': '../figures/quadrature_signals.png',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'image'},
                                    {'title': 'Look at B when A rises',
                                     'bullets': ['B LOW: add one count.',
                                                 'B HIGH: subtract one count.',
                                                 'Test the sign against real forward wheel motion before '
                                                 'trusting it.'],
                                     'takeaway': '',
                                     'notes': 'In this sketch, A rising is the event being counted.\n'
                                              'B LOW adds one; B HIGH subtracts one.\n'
                                              'Verify the resulting sign against forward wheel motion.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'comparison',
                                     'panels': [('A RISES, B LOW', '+1', 'Add one to the signed count.'),
                                                ('A RISES, B HIGH',
                                                 '−1',
                                                 'Subtract one from the signed count.')]},
                                    {'title': 'Same encoder. Three different count scales.',
                                     'bullets': ['X1 counts a selected edge of A.',
                                                 'X2 counts both edges of A.',
                                                 'X4 counts edges of A and B; its CPR must match that '
                                                 'decoder.'],
                                     'takeaway': 'The calibration value must match the decoder actually '
                                                 'used.',
                                     'notes': 'X1: count one selected edge of A.\n'
                                              'X2: count both edges of A.\n'
                                              'X4: count edges of both A and B.\n'
                                              'The calibration value must match the decoder actually used.\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'sequence',
                                     'steps': [('X1', 'ONE EDGE', 'Selected edge of A.'),
                                               ('X2', 'TWO EDGES', 'Rising and falling on A.'),
                                               ('X4', 'BOTH CHANNELS', 'Rising and falling on A and B.')]},
                                    {'title': 'Choose the matching count value',
                                     'bullets': ['X1 counts rising edges on A; this sketch uses X1.',
                                                 '$\\mathrm{CPR}_{\\mathrm{wheel}}=\\mathrm{PPR}_{\\mathrm{motor}}\\times G$ for X1.',
                                                 'Do not infer CPR from the 300 RPM label.'],
                                     'takeaway': 'The $7\\times50=350$ example is not a confirmed specification.',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'checklist'},
                                    {'title': 'Is $7\\times50$ the right answer for your motor?',
                                     'bullets': ['Only if 7 pulses per motor turn and a 50:1 ratio are '
                                                 'confirmed.',
                                                 'That example gives 350 counts per wheel turn in X1.',
                                                 'The 300 RPM label alone confirms neither input.'],
                                     'takeaway': '',
                                     'notes': 'Example only: 7 A pulses per motor-shaft turn and a 50:1 ratio.\nX1 wheel count would be $7\\times50=350$.\nDo not enter 350 just because the motor says 300 RPM.\n\nSource: course handout. Discuss the observation before moving to the next step.',
                                     'layout': 'challenge',
                                     'prompt': 'Can you enter 350 CPR from a 300 RPM label?',
                                     'answer': 'No. Verify the pulse count and gear ratio, or measure CPR.',
                                     'experiment': 'Example assumptions only: 7 A pulses per motor turn and '
                                                   'a 50:1 gearbox. Verify or measure them.'},
                                    {'title': 'A pulse can finish before the loop looks',
                                     'bullets': ['Polling sees only the input state at the instant it '
                                                 'checks.',
                                                 'A short edge can pass while the loop does other work.',
                                                 'A GPIO interrupt responds to the selected edge instead.'],
                                     'takeaway': '',
                                     'notes': 'The loop may be busy when an encoder edge arrives.\n'
                                              'An input checked later may already have changed again.\n'
                                              'A GPIO interrupt lets the handler respond to the selected '
                                              'edge.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'focus'},
                                    {'title': 'KiCad: ESP32 and driver connections',
                                     'bullets': [],
                                     'image': '../figures/course_control.png',
                                     'full_figure': True,
                                     'takeaway': 'Trace the global labels between ESP32 pins and the driver; '
                                                 'the complete circuit is in kicad/course_robot.pdf.',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'figure'},
                                    {'title': 'KiCad: power, divider, and heartbeat',
                                     'bullets': [],
                                     'image': '../figures/course_power_sensing.png',
                                     'full_figure': True,
                                     'takeaway': 'Keep the 5 V logic input, 6 V motor rail, 3.3 V encoder '
                                                 'rail, ADC divider, and heartbeat connected.',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'figure'},
                                    {'title': 'KiCad: motor and encoder wiring',
                                     'bullets': ['Motor pairs use Channel A / B.',
                                                 'Read one encoder per side.',
                                                 'Verify the motor harness labels.'],
                                     'takeaway': 'Open kicad/course_robot.pdf for the complete pin-level '
                                                 'circuit.',
                                     'image': '../figures/course_motors.png',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'image'},
                                    {'title': 'Connect the ESP32 inputs',
                                     'bullets': ['Left A/B → GPIO 34/35; right A/B → GPIO 16/17.',
                                                 'Use ESP32-WROOM with 16/17 free; GPIO 34/35 have no '
                                                 'internal pulls.',
                                                 'The circuit supplies encoders at 3.3 V; verify board '
                                                 'compatibility.'],
                                     'takeaway': 'GPIO 16/17 avoid the ADC-related interrupt restriction on '
                                                 'GPIO 36/39.',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'sequence',
                                     'steps': [('34 / 35',
                                                'LEFT A / B',
                                                'Input-only pins; no internal pulls.'),
                                               ('16 / 17',
                                                'RIGHT A / B',
                                                'Use a WROOM board with these pins free.'),
                                               ('GPIO 32',
                                                'BATTERY ADC',
                                                'Encoder interrupts avoid GPIO 36/39.')]},
                                    {'title': 'Follow terminal names, not wire colours',
                                     'bullets': ['J2 and J3 define this course’s terminal assignments.',
                                                 'They are not a promise about the factory cable’s pin '
                                                 'order.',
                                                 'Match the actual board labels and keep motor leads '
                                                 'separate from encoder signals.'],
                                     'takeaway': '',
                                     'notes': 'J2 and J3 define the course’s encoder terminal assignments.\n'
                                              'Match them to the actual motor-board markings or verified '
                                              'documentation.\n'
                                              'Keep motor leads separate from encoder supply and A/B '
                                              'signals.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'checklist'},
                                    {'title': 'Check encoder voltage before wiring GPIO',
                                     'bullets': ['The designed encoder rail is 3.3 V; verify board '
                                                 'compatibility.',
                                                 'GPIO 34/35 have no internal pull resistors.',
                                                 'Fit the optional external pulls only if the output type '
                                                 'needs them.'],
                                     'takeaway': '',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'comparison',
                                     'panels': [('DESIGNED SUPPLY',
                                                 '3.3 V',
                                                 'Confirm the encoder board supports it.'),
                                                ('GPIO SIGNALS',
                                                 'Check compatibility',
                                                 'Fit optional pulls only when required.')]},
                                    {'title': 'Two motors on one side, one encoder input',
                                     'bullets': ['The pair shares a motor-drive channel.',
                                                 'This circuit reads one encoder from that side.',
                                                 'Never join the front and rear A/B outputs together.'],
                                     'takeaway': '',
                                     'notes': 'Left and right motor pairs share their respective drive '
                                              'channels.\n'
                                              'The course reads one encoder from each pair.\n'
                                              'Do not join the front and rear encoder output wires.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'story'},
                                    {'title': 'Keep the complete robot firmware',
                                     'bullets': ['100 Hz: motor updates, encoder speed, filtering, timing.',
                                                 '10 Hz: battery sensing, low-battery status, and telemetry.',
                                                 'Once per second: toggle the GPIO 4 heartbeat.'],
                                     'takeaway': 'The notes and downloadable .ino contain the full '
                                                 'integrated sketch.',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'sequence',
                                     'steps': [('100 Hz',
                                                'MOTION + SPEED',
                                                'Update motors and sample encoders.'),
                                               ('10 Hz',
                                                'BATTERY + SERIAL',
                                                'Measure voltage and report data.'),
                                               ('1 Hz', 'HEARTBEAT', 'Toggle GPIO 4.')]},
                                    {'title': 'Map the integrated firmware',
                                     'bullets': ['onEncoder() counts edges; snapshot() copies shared state.',
                                                 'sampleEncoders() calculates speed; drive() applies motor '
                                                 'commands.',
                                                 'The loop also services battery, telemetry, commands, and '
                                                 'heartbeat.'],
                                     'takeaway': '',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'sequence',
                                     'steps': [('COUNT',
                                                'onEncoder()',
                                                'Capture edges; snapshot shared state.'),
                                               ('CALCULATE',
                                                'sampleEncoders()',
                                                'Convert counts and time into speed.'),
                                               ('DRIVE + REPORT',
                                                'loop()',
                                                'Motor commands, battery, and heartbeat.')]},
                                    {'title': 'An unlocked snapshot can mix readings',
                                     'layout': 'matrix',
                                     'headers': ['STEP', 'EXECUTION', 'SHARED COUNTS'],
                                     'rows': [('1', 'Loop copies left = 100', '(100, 200)'),
                                              ('2', 'Left ISR increments left', '(101, 200)'),
                                              ('3', 'Right ISR increments right', '(101, 201)'),
                                              ('4', 'Loop copies right = 201', '(101, 201)')],
                                     'takeaway': 'Local pair (100, 201) never existed in the shared counters.',
                                     'notes': 'Begin with shared counters (100, 200). Without a reader critical '
                                              'section, interrupts can run between the two copies. Each '
                                              'individual count is valid, but the pair mixes different moments. '
                                              'An atomic individual load does not make the whole snapshot atomic. '
                                              'Do not justify locking merely by the CPU cycles in a 32-bit read.'},
                                    {'title': 'Choose a lock that fits the execution context',
                                     'layout': 'comparison',
                                     'panels': [('TASK / THREAD MUTEX', 'Tasks can block',
                                                 'Use for task-to-task sharing. A FreeRTOS mutex cannot be taken in an ISR.'),
                                                ('ESP32 CRITICAL SECTION', 'Short shared access',
                                                 'Use one portMUX_TYPE spinlock for the encoder ISR and main-loop snapshot.')],
                                     'takeaway': 'Mutual exclusion is the goal; this ISR needs a critical section.',
                                     'notes': 'portMUX_TYPE is a spinlock, not a FreeRTOS task mutex. On the '
                                              'dual-core ESP32, disabling local interrupts alone does not '
                                              'exclude the other core. The critical-section API also takes '
                                              'a shared spinlock. Keep it short and never block or yield inside. '
                                              'Sources: Espressif FreeRTOS Critical Sections and FreeRTOS Mutexes '
                                              'in the handout references.'},
                                    {'title': 'Keep encoder state together',
                                     'bullets': [],
                                     'code': 'struct Encoder {\n'
                                             '  uint8_t a, b;\n'
                                             '  volatile uint32_t ticks;\n'
                                             '};\n'
                                             'Encoder leftEncoder = {34, 35, 0};\n'
                                             'Encoder rightEncoder = {16, 17, 0};\n'
                                             'portMUX_TYPE encoderMux = portMUX_INITIALIZER_UNLOCKED;',
                                     'code_size': 17,
                                     'takeaway': 'Each encoder stores A, B, and its count; both share one '
                                                 'critical-section lock.',
                                     'notes': 'Exact executable excerpt from the full course firmware; '
                                              'surrounding declarations and setup remain in the handout.',
                                     'layout': 'code'},
                                    {'title': 'Handle one rising edge',
                                     'bullets': [],
                                     'code': 'void ARDUINO_ISR_ATTR onEncoder(void* arg) {\n'
                                             '  Encoder* enc = static_cast<Encoder*>(arg);\n'
                                             '  const bool positive = digitalRead(enc->b) == LOW;\n'
                                             '  portENTER_CRITICAL_ISR(&encoderMux);\n'
                                             '  if (positive) enc->ticks = enc->ticks + 1u;\n'
                                             '  else enc->ticks = enc->ticks - 1u;\n'
                                             '  portEXIT_CRITICAL_ISR(&encoderMux);\n'
                                             '}',
                                     'code_size': 17,
                                     'takeaway': 'The handler updates the count; it does not print or '
                                                 'calculate RPM.',
                                     'notes': 'Exact executable excerpt from the full course firmware; '
                                              'surrounding declarations and setup remain in the handout.',
                                     'layout': 'code'},
                                    {'title': 'Count now. Calculate later.',
                                     'bullets': ['Inside the ISR: read B and update the count.',
                                                 'Use the shared lock when copying the count into the loop.',
                                                 'Do division, filtering, and printing after releasing the '
                                                 'lock.'],
                                     'takeaway': '',
                                     'notes': 'Read B and update the pulse count.\n'
                                              'Use a shared critical-section lock for count snapshots.\n'
                                              'Calculate speed, filter, and print outside the ISR.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'sequence',
                                     'steps': [('READ B', 'CHOOSE THE SIGN', 'A rising is the trigger.'),
                                               ('COUNT',
                                                'UPDATE SHARED STATE',
                                                'Protect the count with the lock.'),
                                               ('RETURN',
                                                'LEAVE SLOW WORK',
                                                'Calculate and print in the loop.')]},
                                    {'title': 'Volatile is not a lock',
                                     'bullets': ['It tells the compiler that a value can change '
                                                 'unexpectedly.',
                                                 'It cannot stop an interrupt between two separate reads.',
                                                 'A short critical section gives the loop a consistent '
                                                 'snapshot.'],
                                     'takeaway': '',
                                     'notes': 'Volatile tells the compiler the value can change '
                                              'unexpectedly.\n'
                                              'It does not prevent an interrupt between separate reads.\n'
                                              'Use the shared critical-section lock for a consistent '
                                              'snapshot.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'comparison',
                                     'panels': [('VOLATILE',
                                                 'Compiler visibility',
                                                 'The value can change unexpectedly.'),
                                                ('CRITICAL SECTION',
                                                 'Consistent access',
                                                 'Protect the shared snapshot.')]},
                                    {'title': 'Copy counts and time together',
                                     'bullets': [],
                                     'code': 'void snapshot(uint32_t& left, uint32_t& right, uint32_t& '
                                             'timeUs) {\n'
                                             '  portENTER_CRITICAL(&encoderMux);\n'
                                             '  left = leftEncoder.ticks;\n'
                                             '  right = rightEncoder.ticks;\n'
                                             '  timeUs = micros();\n'
                                             '  portEXIT_CRITICAL(&encoderMux);\n'
                                             '}',
                                     'code_size': 17,
                                     'takeaway': 'Copy shared state quickly; release the lock before doing '
                                                 'calculations.',
                                     'notes': 'Exact executable excerpt from the full course firmware; '
                                              'surrounding declarations and setup remain in the handout.',
                                     'layout': 'code'},
                                    {'title': 'One shared lock joins both execution paths',
                                     'layout': 'figure',
                                     'image': '../figures/encoder_critical_section.png',
                                     'takeaway': 'Protect the count update and copy. Calculate after releasing the lock.',
                                     'notes': 'The ISR uses portENTER_CRITICAL_ISR / portEXIT_CRITICAL_ISR; '
                                              'snapshot uses portENTER_CRITICAL / portEXIT_CRITICAL. Both pass '
                                              'the same encoderMux. A pending ISR cannot modify these counts '
                                              'while snapshot holds the lock. The timestamp is nearby, not '
                                              'simultaneous hardware capture. Long sections delay handling '
                                              'and can cause pulses to be missed.'},
                                    {'title': 'Would locking only the ISR be enough?',
                                     'layout': 'story',
                                     'bullets': ['Trace the unlocked pair (100, 201).',
                                                 'Keep the ISR lock; remove only the reader lock.',
                                                 'Can updates still occur between the count copies?'],
                                     'takeaway': 'Trace this on paper, then find both critical sections in the sketch.',
                                     'answer': 'Yes. The reader must take the same lock to protect the whole '
                                               'snapshot. Volatile alone or a separate reader lock does not '
                                               'establish mutual exclusion. In the sketch, division and '
                                               'filtering begin after snapshot has released the lock.',
                                     'notes': 'Paper exercise: keep the working firmware unchanged. Ask students '
                                              'to identify the two critical sections, then locate the RPM '
                                              'calculation outside them.'},
                                    {'title': 'Attach interrupts to the two A channels',
                                     'bullets': [],
                                     'code': 'attachInterruptArg(leftEncoder.a, onEncoder, &leftEncoder, '
                                             'RISING);\n'
                                             '  attachInterruptArg(rightEncoder.a, onEncoder, &rightEncoder, '
                                             'RISING);',
                                     'code_size': 17,
                                     'takeaway': 'Each handler receives the corresponding Encoder object '
                                                 'through its argument.',
                                     'notes': 'Exact executable excerpt from the full course firmware; '
                                              'surrounding declarations and setup remain in the handout.',
                                     'layout': 'code'},
                                    {'title': 'No RPM field yet? That is intentional.',
                                     'bullets': ['Both CPR constants start at zero.',
                                                 'Counts still appear so you can calibrate each encoder.',
                                                 'Speed fields stay disabled until both measured CPR values '
                                                 'are entered.'],
                                     'takeaway': '',
                                     'notes': 'LEFT_CPR and RIGHT_CPR initially equal zero.\n'
                                              'Counts remain available for calibration.\n'
                                              'RPM and wheel-speed fields stay disabled until both CPR '
                                              'values are set.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'story'},
                                    {'title': 'One result is a guess. Repeat it.',
                                     'bullets': ['Turn through several complete wheel revolutions and record '
                                                 'the count change.',
                                                 'Repeat with a different number of turns.',
                                                 'Counts divided by turns should agree; record each side '
                                                 'separately.'],
                                     'takeaway': '',
                                     'notes': 'Repeat the measurement using several complete turns.\n'
                                              'Counts divided by turns should give a consistent value.\n'
                                              'Record left and right CPR separately; investigate '
                                              'inconsistent results.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'lab',
                                     'done': 'Repeatable CPR values for left and right.'},
                                    {'title': 'Calibrate counts per wheel turn',
                                     'bullets': ['Keep motor power off and mark the output shaft or wheel.',
                                                 'Turn gently through several full turns; record the count '
                                                 'change.',
                                                 '$\\mathrm{CPR}=\\frac{|\\Delta N|}{N_{\\mathrm{turns}}}$.'],
                                     'takeaway': 'Do not force the gearbox. Set each measured CPR before '
                                                 'trusting RPM.',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'lab',
                                     'done': 'Measured CPR entered in both constants.'},
                                    {'title': 'Work through a measured CPR example',
                                     'bullets': ['Example measurement: 3500 counts across 10 wheel turns.',
                                                 '$\\mathrm{CPR}=\\frac{3500}{10}=350\\,\\mathrm{counts/rev}$.',
                                                 'This is a worked measurement example, not the motor’s '
                                                 'known specification.'],
                                     'takeaway': '',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'calculation',
                                     'formula': '$\\mathrm{CPR}=\\frac{3500\\,\\mathrm{counts}}{10\\,\\mathrm{rev}}$',
                                     'result': '$350\\,\\mathrm{counts/rev}$',
                                     'result_label': 'WORKED EXAMPLE ONLY'},
                                    {'title': 'CPR is not the only measurement you need',
                                     'bullets': ['CPR converts pulses into wheel revolutions.',
                                                 'Wheel radius converts those revolutions into distance.',
                                                 'Measure your wheel; 0.033 m in the sketch is only an '
                                                 'example.'],
                                     'takeaway': '',
                                     'notes': 'CPR converts counts to wheel revolutions.\n'
                                              'Wheel radius converts revolutions to travel distance.\n'
                                              'The sketch’s 0.033 m radius is an example; replace it with '
                                              'your measurement.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'focus'},
                                    {'title': 'Handle a wrapped counter difference',
                                     'bullets': [],
                                     'code': 'int32_t tickDelta(uint32_t now, uint32_t previous) {\n'
                                             '  const uint32_t difference = now - previous;\n'
                                             '  if (difference <= 0x7FFFFFFFu) {\n'
                                             '    return static_cast<int32_t>(difference);\n'
                                             '  }\n'
                                             '  return -static_cast<int32_t>(0xFFFFFFFFu - difference) - 1;\n'
                                             '}',
                                     'code_size': 17,
                                     'takeaway': 'The helper handles both signs across unsigned wrap; fewer '
                                                 'than 2³¹ counts may occur per sample.',
                                     'notes': 'Exact executable excerpt from the full course firmware; '
                                              'surrounding declarations and setup remain in the handout.',
                                     'layout': 'code'},
                                    {'title': 'A late sample needs a different denominator',
                                     'bullets': ['Ten milliseconds is the target, not a guarantee.',
                                                 'Other work can delay the next count snapshot.',
                                                 'Use the measured elapsed time so a late sample does not '
                                                 'look artificially fast.'],
                                     'takeaway': '',
                                     'notes': 'The target sample interval is 10 ms.\n'
                                              'Interrupts and other work can make a sample late.\n'
                                              'Divide by measured elapsed time rather than assuming every '
                                              'sample is exactly 10 ms.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'comparison',
                                     'panels': [('TARGET',
                                                 '10 ms',
                                                 'How often the sample is intended to run.'),
                                                ('MEASUREMENT',
                                                 'Actual elapsed time',
                                                 'What belongs in the speed calculation.')]},
                                    {'title': 'From counts to speed',
                                     'bullets': ['$n=\\frac{60\\,\\Delta N}{\\mathrm{CPR}\\,\\Delta t}\\,\\mathrm{rpm}$.',
                                                 'Target a 10 ms sample; use the measured elapsed time.',
                                                 'For wheel speed: $v=\\frac{n\\,2\\pi R}{60}$.'],
                                     'takeaway': '',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'story'},
                                    {'title': 'Work through counts to RPM',
                                     'bullets': ['Example: 7 counts in 0.010 s with measured $\\mathrm{CPR}=350$.',
                                                 '$n=\\frac{7\\times60}{350\\times0.010}=120\\,\\mathrm{rpm}$.',
                                                 'Negative count change gives negative speed under the '
                                                 'chosen sign convention.'],
                                     'takeaway': '',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'calculation',
                                     'formula': '$n=\\frac{7\\times60}{350\\times0.010}\\,\\mathrm{rpm}$',
                                     'result': '$120\\,\\mathrm{rpm}$',
                                     'result_label': 'WORKED EXAMPLE'},
                                    {'title': 'Convert wheel RPM into ground-speed units',
                                     'bullets': ['Wheel circumference $C=2\\pi R$.',
                                                 'At 120 RPM and $R=0.033\\,\\mathrm{m}$: $v\\approx0.415\\,\\mathrm{m/s}$.',
                                                 'This assumes rolling without slip; wheel speed is not a '
                                                 'direct ground-speed measurement.'],
                                     'takeaway': '',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'calculation',
                                     'formula': '$v=\\frac{120\\times2\\pi\\times0.033}{60}\\,\\mathrm{m/s}$',
                                     'result': '$0.415\\,\\mathrm{m/s}$',
                                     'result_label': 'ROLLING WITHOUT SLIP'},
                                    {'title': 'Why does a slow wheel show jumpy RPM?',
                                     'bullets': ['At 350 CPR and a 10 ms window, one count represents about '
                                                 '17.1 RPM.',
                                                 'Some windows may contain no edge; the next contains one.',
                                                 'The steps can come from quantization even when the wheel '
                                                 'turns smoothly.'],
                                     'takeaway': '',
                                     'notes': 'With $\\mathrm{CPR}=350$ and a 10 ms sample, one count is about 17.1 RPM.\nA slow wheel may produce zero counts in one window and one in the next.\nThat step is measurement quantization, not necessarily changing motor speed.\n\nSource: course handout. Discuss the observation before moving to the next step.',
                                     'layout': 'calculation',
                                     'formula': '$\\Delta n=\\frac{60}{350\\times0.010}\\,\\mathrm{rpm}$',
                                     'result': '$17.1\\,\\mathrm{rpm}$',
                                     'result_label': 'ONE COUNT PER WINDOW'},
                                    {'title': 'Convert and smooth outside the interrupt',
                                     'bullets': [],
                                     'code': 'const float dt = elapsed * 1e-6f;\n'
                                             'rawLeftRPM = dl * 60.0f / (LEFT_CPR * dt);\n'
                                             'rawRightRPM = dr * 60.0f / (RIGHT_CPR * dt);\n'
                                             'leftRPM += FILTER_ALPHA_SPEED * (rawLeftRPM - leftRPM);\n'
                                             'rightRPM += FILTER_ALPHA_SPEED * (rawRightRPM - rightRPM);',
                                     'code_size': 17,
                                     'takeaway': 'Exact calculation from sampleEncoders(); the full function '
                                                 'guards against zero time and unset CPR.',
                                     'notes': 'Teaching excerpt; use the complete course firmware for '
                                              'upload.',
                                     'layout': 'code'},
                                    {'title': 'Smooth the estimate without hiding its delay',
                                     'bullets': ['The speed EMA uses $\\alpha$ = 0.20.',
                                                 'More smoothing reduces the jumps but makes the response '
                                                 'slower.',
                                                 'Compare the raw and filtered readings while changing one '
                                                 'setting.'],
                                     'takeaway': '',
                                     'notes': 'Few counts per sample make the raw speed jump.\nThe EMA starts at $\\alpha$ = 0.20.\nMore smoothing also delays the response.\n\nSource: course handout. Discuss the observation before moving to the next step.',
                                     'layout': 'comparison',
                                     'panels': [('RAW RPM',
                                                 'Responds immediately',
                                                 'Shows the jumps from sparse counts.'),
                                                ('FILTERED RPM',
                                                 'Smoother, later',
                                                 'The EMA adds response delay.')]},
                                    {'title': 'Fix the sign before judging the speed',
                                     'bullets': ['CPR controls the scale; the A/B convention controls the '
                                                 'sign.',
                                                 'Lift the wheels and command forward.',
                                                 'Both sides should report the sign you have chosen for '
                                                 'forward motion.'],
                                     'takeaway': '',
                                     'notes': 'Counts per turn determine the speed scale.\n'
                                              'The A/B convention determines the sign.\n'
                                              'With wheels lifted, confirm that forward produces the '
                                              'intended sign on both sides.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'comparison',
                                     'panels': [('COUNTS PER TURN',
                                                 'The scale',
                                                 'Calibrate CPR for each side.'),
                                                ('A / B CONVENTION',
                                                 'The sign',
                                                 'Check against forward motion.')]},
                                    {'title': 'Apply a motor command',
                                     'bullets': [],
                                     'code': 'void setMotor(const Motor& motor, int16_t duty) {\n'
                                             '  ledcWrite(motor.pwm, 0);\n'
                                             '  digitalWrite(motor.in1, duty > 0 ? HIGH : LOW);\n'
                                             '  digitalWrite(motor.in2, duty < 0 ? HIGH : LOW);\n'
                                             '  ledcWrite(motor.pwm, static_cast<uint8_t>(duty < 0 ? -duty : '
                                             'duty));\n'
                                             '}',
                                     'code_size': 17,
                                     'takeaway': 'The integrated firmware sets PWM to zero before changing '
                                                 'direction outputs.',
                                     'notes': 'Exact executable excerpt from the full course firmware; '
                                              'surrounding declarations and setup remain in the handout.',
                                     'layout': 'code'},
                                    {'title': 'Coordinate the two motor channels',
                                     'bullets': [],
                                     'code': 'void drive(int16_t left, int16_t right) {\n'
                                             '  digitalWrite(PIN_STBY, LOW);\n'
                                             '  setMotor(LEFT_MOTOR, left);\n'
                                             '  setMotor(RIGHT_MOTOR, right);\n'
                                             '  leftDuty = left;\n'
                                             '  rightDuty = right;\n'
                                             '  digitalWrite(PIN_STBY, left == 0 && right == 0 ? LOW : '
                                             'HIGH);\n'
                                             '}',
                                     'code_size': 17,
                                     'takeaway': 'Standby stays LOW while the outputs change and remains LOW '
                                                 'for a full stop.',
                                     'notes': 'Exact executable excerpt from the full course firmware; '
                                              'surrounding declarations and setup remain in the handout.',
                                     'layout': 'code'},
                                    {'title': 'The battery can veto a motor command',
                                     'bullets': ['Read the divider on GPIO 32 using calibrated millivolts.',
                                                 'Filter the pack voltage before evaluating the threshold.',
                                                 'At or below 12 V, the integrated firmware stops and '
                                                 'inhibits drive.'],
                                     'takeaway': '',
                                     'notes': 'GPIO 32 reads the 100 kΩ / 22 kΩ divider.\n'
                                              'Battery voltage uses calibrated millivolts and an EMA.\n'
                                              'At or below the 12 V threshold, the firmware stops and blocks '
                                              'motor drive.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'focus'},
                                    {'title': 'Forward. Stop. Then reverse.',
                                     'bullets': ['Send f for forward and s to stop.',
                                                 'Let the wheels stop before sending r for reverse.',
                                                 'If automatic motion is running, s leaves that sequence '
                                                 'first.'],
                                     'takeaway': '',
                                     'notes': 'f starts forward; r starts reverse; s stops.\n'
                                              'Send s and let the wheels stop before requesting a new '
                                              'direction.\n'
                                              'If automatic motion is active, s exits that sequence first.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'sequence',
                                     'steps': [('f', 'FORWARD', 'Start only from stopped.'),
                                               ('s', 'STOP', 'Let the wheels stop.'),
                                               ('r', 'REVERSE', 'Request the new direction.')]},
                                    {'title': 'Follow the optional automatic sequence',
                                     'bullets': ['AUTO_SEQUENCE is false by default for calibration.',
                                                 'When enabled, phases request forward, reverse, turn, and '
                                                 'stop.',
                                                 'Each 2.5 s phase begins with a 0.5 s stop interval.'],
                                     'takeaway': '',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'checklist'},
                                    {'title': 'Run the fast tasks without catch-up samples',
                                     'bullets': [],
                                     'code': 'if ((uint32_t)(micros() - previousSampleUs) >= SAMPLE_US) {\n'
                                             '  const uint32_t started = micros();\n'
                                             '  updateMotion();\n'
                                             '  sampleEncoders();\n'
                                             '  executionUs = micros() - started;\n'
                                             '  if (executionUs > maximumExecutionUs)\n'
                                             '    maximumExecutionUs = executionUs;\n'
                                             '}',
                                     'code_size': 17,
                                     'takeaway': 'Loop excerpt; sampleEncoders() advances the timestamp to '
                                                 'the actual sample time.',
                                     'notes': 'Teaching excerpt; use the complete course firmware for '
                                              'upload.',
                                     'layout': 'code'},
                                    {'title': 'Keep the slow jobs visible',
                                     'bullets': ['Every 100 ms: update the battery and print telemetry.',
                                                 'Every second: toggle GPIO 4 heartbeat.',
                                                 'The fast path reports execution time, maximum time, and '
                                                 'sample-period jitter.'],
                                     'takeaway': '',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'sequence',
                                     'steps': [('100 ms',
                                                'BATTERY + SERIAL',
                                                'Measure the pack and print readings.'),
                                               ('1000 ms', 'HEARTBEAT', 'Toggle GPIO 4.'),
                                               ('FAST PATH',
                                                'TIMING',
                                                'Report duration and sample jitter.')]},
                                    {'title': 'Read counts before trusting RPM',
                                     'bullets': ['Counts and duty tell you whether sensing and commands are '
                                                 'alive.',
                                                 'Calibrated raw RPM shows the immediate estimate; filtered '
                                                 'RPM shows its trend.',
                                                 'Then inspect wheel speed, battery status, and timing '
                                                 'together.'],
                                     'takeaway': '',
                                     'notes': 'First verify L_Count, R_Count, and the commanded duties.\n'
                                              'After calibration, compare raw and filtered RPM.\n'
                                              'Then check wheel speed, battery status, and timing fields.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'sequence',
                                     'steps': [('01', 'COUNTS + DUTY', 'Sensing and commands are alive.'),
                                               ('02',
                                                'RAW + FILTERED RPM',
                                                'Check calibrated speed and its trend.'),
                                               ('03',
                                                'BATTERY + TIMING',
                                                'Inspect the supporting systems.')]},
                                    {'title': 'Run the integrated test',
                                     'bullets': ['Start with the wheels lifted; the sketch starts stopped.',
                                                 'Serial: f forward, r reverse, s stop. Stop before '
                                                 'reversing.',
                                                 'AUTO_SEQUENCE enables forward / reverse / turn / stop.'],
                                     'takeaway': 'Low battery stops the motors. Set calibrated CPR values to '
                                                 'enable RPM.',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'lab',
                                     'done': 'Counts first; calibrated speed second.'},
                                    {'title': 'Check counts before speed',
                                     'bullets': ['No counts: inspect power, ground, A/B, and pull-ups.',
                                                 'Wrong sign: swap that encoder’s A/B assignments.',
                                                 'Wrong speed scale: check CPR, decoding, and wheel size.'],
                                     'takeaway': 'Use a scope or logic analyzer to inspect pulses; a meter '
                                                 'shows only averages.',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'diagnostic',
                                     'rows': [('No counts',
                                               'Supply, GND, A/B, pulls',
                                               'Inspect the actual pulses.'),
                                              ('Forward gives the wrong sign',
                                               'A/B assignment',
                                               'Power off and correct the convention.'),
                                              ('Speed scale is wrong',
                                               'CPR, decoder, wheel radius',
                                               'Recheck the measured inputs.')]},
                                    {'title': 'Diagnose a missing speed field',
                                     'bullets': ['If counts work but RPM fields are absent, check both CPR '
                                                 'values.',
                                                 'Both LEFT_CPR and RIGHT_CPR must be greater than zero.',
                                                 'This prevents an uncalibrated count scale from looking '
                                                 'like valid speed.'],
                                     'takeaway': '',
                                     'notes': 'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'checklist'},
                                    {'title': 'Finish with evidence from both sides',
                                     'bullets': ['Record measured CPR and wheel radius.',
                                                 'Check stopped counts, forward sign, reverse sign, and '
                                                 'speed scaling.',
                                                 'Confirm that battery telemetry and heartbeat continue '
                                                 'throughout the test.'],
                                     'takeaway': '',
                                     'notes': 'Record measured CPR and wheel radius.\n'
                                              'Check stopped counts, forward sign, reverse sign, and speed '
                                              'scaling.\n'
                                              'Confirm that heartbeat and battery telemetry continue during '
                                              'motor tests.\n'
                                              '\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'lab',
                                     'done': 'Motion, battery, timing, and heartbeat checked.'},
                                    {'title': 'You can now compare command with motion',
                                     'bullets': ['The sketch still applies open-loop motor commands.',
                                                 'The difference is that wheel motion is now measured.',
                                                 'That is the starting point for a later speed-feedback '
                                                 'controller.'],
                                     'takeaway': 'Use firmware/encoder_demo/encoder_demo.ino and the matching KiCad '
                                                 'circuit as the integrated reference.',
                                     'notes': 'Motor commands are still open-loop in this sketch.\n'
                                              'You can now measure the motion produced by each command.\n'
                                              'That measurement supports a later closed-loop speed '
                                              'controller.\n'
                                              'Use firmware/encoder_demo/encoder_demo.ino and the matching KiCad '
                                              'circuit as the integrated reference.\n'
                                              'Source: course handout. Discuss the observation before moving '
                                              'to the next step.',
                                     'layout': 'checklist'}],
                         'closing': (None, 'What did your wheel actually do?'),
                         'cover_image': None},
 'communication-protocols': {'title': 'Embedded\nCommunication',
                             'subtitle': 'UART · I2C · SPI · I2S · CAN',
                             'label': 'COMMUNICATION',
                             'focus': 'CONNECT\nEXCHANGE\nVERIFY',
                             'cover_image': None,
                             'closing': (None,
                                         'Questions and discussion on wiring, firmware, and test results.'),
                             'slides': [{'title': 'Microcontroller Communication Interfaces',
                                         'layout': 'matrix',
                                         'bullets': [],
                                         'takeaway': 'Signal names do not define voltage compatibility; '
                                                     'share the required reference.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'headers': ('LINK', 'SIGNALS', 'A GOOD FIT'),
                                         'rows': [('UART', 'TX / RX', 'Commands and diagnostic text'),
                                                  ('I2C', 'SDA / SCL', 'Addressed sensors and registers'),
                                                  ('SPI', 'SCK / MOSI / MISO / CS', 'Fast local peripherals'),
                                                  ('I2S', 'BCLK / WS / SD', 'Continuous audio samples'),
                                                  ('CAN', 'CANH / CANL', 'Messages between controllers')]},
                                        {'title': 'Interface Selection and Logic Levels',
                                         'layout': 'story',
                                         'bullets': ['Use the interface supported by the device.',
                                                     'Check transfer rate, message size, and timing '
                                                     'requirements.',
                                                     'Confirm compatible logic levels and the required '
                                                     'ground reference.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.'},
                                        {'title': 'UART Transmit and Receive Connections',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'takeaway': 'A-TX → B-RX; B-TX → A-RX; shared ground. Use '
                                                     'compatible logic levels.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'image': '../../embedded-software/figures/uart.webp'},
                                        {'title': 'UART Baud Rate and Frame Configuration',
                                         'layout': 'comparison',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'panels': [('TRANSMITTER',
                                                     '115200 / 8N1',
                                                     'Baud, eight data bits, no parity, one stop bit.'),
                                                    ('RECEIVER',
                                                     'Same settings',
                                                     'There is no separate clock wire.')]},
                                        {'title': 'UART 8-N-1 Framing',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'takeaway': 'The line idles HIGH. A start bit and stop bit surround '
                                                     'eight LSB-first data bits.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'image': '../figures/uart_8n1.png'},
                                        {'title': 'Serial Throughput Calculation',
                                         'layout': 'calculation',
                                         'bullets': ['$120\\,\\mathrm{B}\\times100\\,\\mathrm{Hz}=12\\,000\\,\\mathrm{B/s}$, above the link capacity.',
                                                     'At 10 Hz the same line needs 1,200 B/s.',
                                                     'A buffer postpones waiting; it does not increase '
                                                     'sustained bandwidth.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'formula': '$R=\\frac{115\\,200\\,\\mathrm{bit/s}}{10\\,\\mathrm{bit/byte}}$',
                                         'result': '$11\\,520\\,\\mathrm{B/s}$',
                                         'result_label': 'IDEAL 8-N-1 CAPACITY'},
                                        {'title': 'UART Throughput and Update Rate',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'image': '../figures/uart_throughput_slide.png',
                                         'takeaway': 'The same 120-byte message fits at 10 Hz but exceeds '
                                                     'ideal capacity at 100 Hz.',
                                         'notes': 'Read the required throughput from the blue line and '
                                                  'compare it with the dashed 11520 B/s capacity. These are '
                                                  'calculated values, not measured data.'},
                                        {'title': 'UART Message Formatting',
                                         'layout': 'focus',
                                         'bullets': ['The application defines the message format.',
                                                     'Use a delimiter, maximum length, units, and a receive '
                                                     'timeout.',
                                                     'Validate the complete command and reject stale data '
                                                     'before updating motion.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.'},
                                        {'title': 'I2C Shared Data and Clock Lines',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'takeaway': 'SDA and SCL need pull-ups. Check resistors already '
                                                     'fitted to the target boards.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'image': '../figures/i2c_bus.png'},
                                        {'title': 'I2C Pull-Up Resistors',
                                         'layout': 'comparison',
                                         'bullets': [],
                                         'takeaway': 'This bench uses 3.3 V logic. Pull-up resistance '
                                                     'depends on capacitance, speed, and sink current.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'panels': [('DEVICE PULLS',
                                                     'LOW',
                                                     'Open-drain outputs pull the net toward ground.'),
                                                    ('RESISTOR RESTORES',
                                                     'HIGH',
                                                     'Pull up to a voltage supported by all devices.')]},
                                        {'title': 'I2C Addressing and Acknowledgement',
                                         'layout': 'sequence',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'steps': (('START',
                                                    'BUS BEGINS',
                                                    'The controller starts the transaction.'),
                                                   ('7 + 1',
                                                    'ADDRESS + R/W',
                                                    'Select a target and transfer direction.'),
                                                   ('ACK',
                                                    'NINTH CLOCK',
                                                    'The addressed receiver pulls SDA LOW.'))},
                                        {'title': 'Seven-Bit Address and Read/Write Bit',
                                         'layout': 'comparison',
                                         'bullets': [],
                                         'takeaway': 'This is an address example, not a claim that a '
                                                     'particular sensor is installed.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'panels': [('API ADDRESS',
                                                     '0x68',
                                                     'Example address passed to Wire.'),
                                                    ('ON THE WIRE',
                                                     '0xD0 / 0xD1',
                                                     'Address shifted left, plus write/read bit.')]},
                                        {'title': 'I2C Address Transaction Timing',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'image': '../figures/i2c_address_timing_slide.png',
                                         'takeaway': 'Sample address and data while SCL is HIGH. The ninth '
                                                     'clock carries the target’s ACK.',
                                         'notes': 'Trace START, address 0x68, write bit 0, target ACK 0, and '
                                                  'STOP. This idealized address-only probe illustrates the '
                                                  'scanner. Timing is not to scale.'},
                                        {'title': 'I2C Address Scanning',
                                         'layout': 'focus',
                                         'bullets': ['The scanner checks for a responding address.',
                                                     'An ACK does not identify the device or validate its '
                                                     'measurements.',
                                                     'Read the target datasheet for registers, byte order, '
                                                     'scaling, and timing.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.'},
                                        {'title': 'I2C Sensor Register Read Sequence',
                                         'layout': 'sequence',
                                         'bullets': [],
                                         'takeaway': 'The target datasheet defines the exact transaction; '
                                                     'the scanner is not a register driver.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'steps': (('WRITE',
                                                    'REGISTER INDEX',
                                                    'Send the device-specific register address.'),
                                                   ('RESTART',
                                                    'READ DIRECTION',
                                                    'Use a repeated START when required.'),
                                                   ('READ',
                                                    'COUNT + STATUS',
                                                    'Check byte count; NACK the final byte, then STOP.'))},
                                        {'title': 'SPI Connections and Chip Select',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'takeaway': 'Share SCK and data with compatible devices; give each '
                                                     'peripheral its own CS.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'image': '../figures/spi_bus.png'},
                                        {'title': 'SPI Data Direction',
                                         'layout': 'sequence',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'steps': (('MOSI',
                                                    'CONTROLLER → DEVICE',
                                                    'Commands and outgoing data.'),
                                                   ('MISO',
                                                    'DEVICE → CONTROLLER',
                                                    'Incoming data during the clocks.'),
                                                   ('CS',
                                                    'SELECT DEVICE',
                                                    'Only the selected device drives shared MISO.'))},
                                        {'title': 'SPI Clock Polarity and Phase',
                                         'layout': 'matrix',
                                         'bullets': [],
                                         'takeaway': 'Also match bit order, maximum frequency, and '
                                                     'chip-select timing to the target.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'headers': ('MODE', 'IDLE CLOCK', 'SAMPLE EDGE'),
                                         'rows': [('0', 'LOW', 'First edge: rising'),
                                                  ('1', 'LOW', 'Second edge: falling'),
                                                  ('2', 'HIGH', 'First edge: falling'),
                                                  ('3', 'HIGH', 'Second edge: rising')]},
                                        {'title': 'SPI Mode 0 Sampling Edges',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'image': '../figures/spi_mode0_timing_slide.png',
                                         'takeaway': 'Read MOSI and MISO on each rising edge while CS is '
                                                     'LOW; data changes on falling edges.',
                                         'notes': 'MOSI 0xA5 and MISO 0x3C are illustrative peripheral data. '
                                                  'MSB first, CPOL 0, CPHA 0. This is not the local loopback '
                                                  'result, which should equal the transmitted byte.'},
                                        {'title': 'SPI Read Transactions',
                                         'layout': 'focus',
                                         'bullets': ['The controller generates clocks during reads.',
                                                     'Dummy bytes can create the clocks needed for returned '
                                                     'data.',
                                                     'Commands, addresses, and dummy cycles are defined by '
                                                     'the target device.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.'},
                                        {'title': 'SPI Transfer Time',
                                         'layout': 'calculation',
                                         'bullets': ['One eight-bit byte requires eight clocks.',
                                                     'Add command bytes, dummy cycles, CS gaps, and driver '
                                                     'overhead.',
                                                     'Measure the complete transaction when checking a task '
                                                     'deadline.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'formula': '$t_{\\mathrm{payload}}=\\frac{16\\times8}{1\\,000\\,000}\\,\\mathrm{s}$',
                                         'result': '$128\\,\\mu\\mathrm{s}$',
                                         'result_label': '16 PAYLOAD BYTES AT 1 MHZ'},
                                        {'title': 'I2S Digital Audio Signals',
                                         'layout': 'comparison',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'panels': [('CLOCKS',
                                                     'BCLK + WS',
                                                     'Shift bits and identify left/right slots.'),
                                                    ('PAYLOAD',
                                                     'PCM samples',
                                                     'SD carries a sequence of digital audio values.')]},
                                        {'title': 'I2S Sample Alignment',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'takeaway': 'Standard Philips I2S: the new channel MSB follows WS '
                                                     'by one BCLK; match the receiver’s format.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'image': '../figures/i2s_timing.png'},
                                        {'title': 'I2S Format and Clock Configuration',
                                         'layout': 'focus',
                                         'bullets': ['Clock ownership is separate from data direction.',
                                                     'Match sample rate, channels, slot width, and I2S '
                                                     'alignment.',
                                                     'A codec may need MCLK and a separate control '
                                                     'interface; this bench provides no MCLK.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.'},
                                        {'title': 'I2S Bit Clock Calculation',
                                         'layout': 'calculation',
                                         'bullets': ['WS repeats at 16 kHz in this stereo example.',
                                                     'With 32-bit slots, BCLK would be 1.024 MHz at the same '
                                                     'sample rate.',
                                                     'Meaningful sample bits and transmitted slot width can '
                                                     'differ.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'formula': '$f_{\\mathrm{BCLK}}=16\\,000\\times2\\times16\\,\\mathrm{Hz}$',
                                         'result': '$512\\,\\mathrm{kHz}$',
                                         'result_label': 'TWO 16-BIT SLOTS PER FRAME'},
                                        {'title': 'I2S Sample Rate and Audio Frequency',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'image': '../figures/i2s_pcm_samples_slide.png',
                                         'takeaway': '16 frames at 16 kHz occupy 1 ms: the decoded pattern '
                                                     'is a 1 kHz square wave.',
                                         'notes': 'This graph plots signed sample values from i2s_tone.ino, '
                                                  'not serial data pin voltage. Both channels use the same '
                                                  'sequence. Distinguish 16 kHz frame rate, 512 kHz bit '
                                                  'clock, and 1 kHz tone.'},
                                        {'title': 'I2S Buffering and DMA',
                                         'layout': 'calculation',
                                         'bullets': ['DMA moves buffered samples; software must keep '
                                                     'refilling it.',
                                                     'A write can wait for DMA space.',
                                                     'Use a separate audio task when integrating with fast '
                                                     'motor control.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'formula': '$t=\\frac{128}{16\\,000}\\,\\mathrm{s}$',
                                         'result': '$8\\,\\mathrm{ms}$',
                                         'result_label': '128 STEREO FRAMES / 512 BYTES'},
                                        {'title': 'TWAI Controller and CAN Transceiver',
                                         'layout': 'comparison',
                                         'bullets': [],
                                         'takeaway': 'The original ESP32 supports Classical CAN; it does not '
                                                     'support CAN FD.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'panels': [('ESP32 TWAI',
                                                     'Frames',
                                                     'Handles identifiers, arbitration, and frame checks.'),
                                                    ('TRANSCEIVER',
                                                     'CANH / CANL',
                                                     'Connects logic signals to the differential bus.')]},
                                        {'title': 'CAN Differential Signaling',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'image': '../figures/can_differential_levels_slide.png',
                                         'takeaway': 'Recessive = 1: little voltage difference. Dominant = '
                                                     '0: CANH − CANL is positive.',
                                         'notes': 'Idealized nominal high-speed CAN example, based on TI '
                                                  'SLOA101B Figure 7. Typical illustrated bus levels are '
                                                  '2.5/2.5 V recessive and 3.5/1.5 V dominant; actual '
                                                  'transceiver levels vary. These are not ESP32 GPIO levels. '
                                                  'https://www.ti.com/lit/an/sloa101b/sloa101b.pdf'},
                                        {'title': 'CAN Common-Mode Noise Rejection',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'image': '../figures/can_common_mode_noise_slide.png',
                                         'takeaway': 'Equal noise cancels in the difference; unequal noise '
                                                     'and receiver limits still matter.',
                                         'notes': 'At the peak, CANH=4.1 V and CANL=2.1 V, preserving a 2 V '
                                                  'difference. The noise is an ideal equal disturbance, not '
                                                  'a measured capture. Check the chosen receiver’s '
                                                  'common-mode range and retain a suitable reference. '
                                                  'https://www.ti.com/lit/an/sloa101b/sloa101b.pdf'},
                                        {'title': 'CAN Bus Connections',
                                         'layout': 'figure',
                                         'bullets': [],
                                         'takeaway': 'TX21 → TXD; RX22 ← RXD on each transceiver. Match '
                                                     'logic levels and bit rate.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'image': '../figures/can_bus.png'},
                                        {'title': 'CAN Bus Termination',
                                         'layout': 'calculation',
                                         'bullets': ['Fit 120 Ω across CANH/CANL at each physical end.',
                                                     'Account for terminators already fitted to the modules.',
                                                     'Other circuitry can affect the measurement; this is a '
                                                     'wiring clue, not proof of communication.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'formula': '$R_{\\mathrm{bus}}=\\frac{120\\,\\Omega\\times120\\,\\Omega}{120\\,\\Omega+120\\,\\Omega}$',
                                         'result': '$\\approx60\\,\\Omega$',
                                         'result_label': 'IDEAL POWER-OFF BUS MEASUREMENT'},
                                        {'title': 'CAN Frame and Payload Format',
                                         'layout': 'sequence',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'steps': [('0x123',
                                                    'STANDARD ID',
                                                    'The application assigns the message meaning.'),
                                                   ('2 BYTES',
                                                    'DLC',
                                                    'This counter uses two of the eight available payload '
                                                    'bytes.'),
                                                   ('HI / LO',
                                                    'COUNTER',
                                                    'Unsigned 16-bit value, high byte first.')]},
                                        {'title': 'CAN Identifier Arbitration',
                                         'layout': 'comparison',
                                         'bullets': [],
                                         'takeaway': 'Dominant 0 overrides recessive 1. This comparison uses '
                                                     'standard data frames.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'panels': [('STANDARD FRAME A',
                                                     '0x100',
                                                     'Wins at the first differing identifier bit.'),
                                                    ('STANDARD FRAME B',
                                                     '0x120',
                                                     'Loses arbitration, waits, and retries.')]},
                                        {'title': 'CAN Message Identifiers',
                                         'layout': 'focus',
                                         'bullets': ['The application assigns meaning to the CAN ID.',
                                                     'Nodes can filter which messages they deliver to '
                                                     'software.',
                                                     'Define units, byte order, update rate, and stale-data '
                                                     'behavior alongside the identifier.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.'},
                                        {'title': 'CAN Transmission and Acknowledgement',
                                         'layout': 'comparison',
                                         'bullets': [],
                                         'takeaway': 'An ACK does not prove application action. A '
                                                     'listen-only monitor does not acknowledge.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'panels': [('DRIVER QUEUE',
                                                     'Accepted',
                                                     'The driver has accepted work for transmission.'),
                                                    ('BUS ACK',
                                                     'Frame accepted',
                                                     'Another active node acknowledged the frame.')]},
                                        {'title': 'How to Test Communication Hardware',
                                         'layout': 'checklist',
                                         'bullets': ['Power off: check ground, shorts, pull-ups, and '
                                                     'termination.',
                                                     'Power on: measure supplies and idle levels with the '
                                                     'multimeter.',
                                                     'Use suitable signal-decoding equipment to verify '
                                                     'framing and timing.'],
                                         'takeaway': 'Use a suitable CAN interface or probe compatible '
                                                     'transceiver logic signals.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.'},
                                        {'title': 'Implementation: Board Configuration',
                                         'layout': 'checklist',
                                         'bullets': ['Use the original ESP32-WROOM DevKit and Arduino-ESP32 '
                                                     '3.3.10.',
                                                     'Power down and disconnect motor and encoder wiring '
                                                     'before repurposing pins.',
                                                     'Upload one complete example from the communication '
                                                     'firmware folder.'],
                                         'takeaway': 'These are standalone bench assignments. Build a '
                                                     'combined pin map before robot integration.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.'},
                                        {'title': 'UART Loopback Firmware',
                                         'layout': 'code',
                                         'bullets': [],
                                         'takeaway': 'Excerpt from uart_loopback.ino; the complete sketch '
                                                     'includes setup() and loop().',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'code': 'HardwareSerial uartPort(2);\n'
                                                 '\n'
                                                 '// In setup(): RX first, then TX.\n'
                                                 'uartPort.begin(115200, SERIAL_8N1, 16, 17);\n'
                                                 '\n'
                                                 '// In the once-per-second send branch:\n'
                                                 'uartPort.printf("seq:%lu\\n", (unsigned long)sequence++);',
                                         'code_size': 18},
                                        {'title': 'UART Loopback Test',
                                         'layout': 'lab',
                                         'bullets': ['Power off; jumper GPIO17 TX to GPIO16 RX on the same '
                                                     'board.',
                                                     'Upload uart_loopback.ino; open the USB monitor at '
                                                     '115200 baud.',
                                                     'Expect seq:0, seq:1, and following lines about once '
                                                     'per second.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'done': 'Increasing sequence numbers return through the local '
                                                 'UART.'},
                                        {'title': 'I2C Scanner Firmware and Timeout',
                                         'layout': 'code',
                                         'bullets': [],
                                         'takeaway': 'Excerpt from i2c_scan.ino. A 10 ms bus timeout is not '
                                                     'a guarantee of the robot task deadline.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'code': '// In setup():\n'
                                                 'Wire.begin(21, 22, 100000);\n'
                                                 'Wire.setTimeOut(10);\n'
                                                 '\n'
                                                 '// One address per scheduled probe:\n'
                                                 'Wire.beginTransmission(address);\n'
                                                 'uint8_t status = Wire.endTransmission();\n'
                                                 'if (status == 0) Serial.printf("ACK at 0x%02X\\n", '
                                                 'address);',
                                         'code_size': 18},
                                        {'title': 'I2C Address Scanner Test',
                                         'layout': 'lab',
                                         'bullets': ['Connect the target to SDA21, SCL22, compatible power, '
                                                     'and ground.',
                                                     'Check pull-ups to 3.3 V; upload i2c_scan.ino at 100 '
                                                     'kHz.',
                                                     'Compare the reported address with the target’s '
                                                     'datasheet or address setting.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'done': 'A repeatable ACK at the expected seven-bit address.'},
                                        {'title': 'SPI Transaction Firmware',
                                         'layout': 'code',
                                         'bullets': [],
                                         'takeaway': 'Excerpt from spi_loopback.ino; CS_PIN is GPIO27 in '
                                                     'this standalone bench test.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'code': 'SPI.beginTransaction(SPISettings(1000000, MSBFIRST, '
                                                 'SPI_MODE0));\n'
                                                 'digitalWrite(CS_PIN, LOW);\n'
                                                 'uint8_t received = SPI.transfer(sent);\n'
                                                 'digitalWrite(CS_PIN, HIGH);\n'
                                                 'SPI.endTransaction();',
                                         'code_size': 18},
                                        {'title': 'SPI Loopback Test',
                                         'layout': 'lab',
                                         'bullets': ['With no target attached, jumper MOSI23 to MISO19.',
                                                     'Upload spi_loopback.ino; SCK is GPIO18 and CS is '
                                                     'GPIO27.',
                                                     'Expect matching 0x55 and 0xAA bytes with PASS every '
                                                     'half second.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'done': 'Both alternating patterns return correctly; inspect CS and '
                                                 'clocks if available.'},
                                        {'title': 'Loopback and Peripheral Verification',
                                         'layout': 'comparison',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'panels': [('LOCAL LOOPBACK',
                                                     'Shift path',
                                                     'Checks the controller and the MOSI-to-MISO jumper.'),
                                                    ('REAL PERIPHERAL',
                                                     'Device protocol',
                                                     'Also requires correct commands, timing, and CS '
                                                     'behavior.')]},
                                        {'title': 'I2S Sample Generation Firmware',
                                         'layout': 'code',
                                         'bullets': [],
                                         'takeaway': 'Excerpt from i2s_tone.ino. The complete sketch checks '
                                                     'initialization and handles partial writes.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'code': 'I2SClass audio;\n'
                                                 '\n'
                                                 '// In setup(): BCLK, WS, DOUT.\n'
                                                 'audio.setPins(26, 25, 27);\n'
                                                 'audio.begin(I2S_MODE_STD, 16000,\n'
                                                 '            I2S_DATA_BIT_WIDTH_16BIT, '
                                                 'I2S_SLOT_MODE_STEREO);',
                                         'code_size': 18},
                                        {'title': 'I2S Signal and Sample Test',
                                         'layout': 'lab',
                                         'bullets': ['Upload i2s_tone.ino and probe BCLK26, WS25, DOUT27, '
                                                     'and ground.',
                                                     'Decode standard I2S with 16-bit stereo slots; check '
                                                     'the one-bit offset.',
                                                     'Expect +1000 for eight frames, then −1000 for eight, '
                                                     'on both channels.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'done': '$f_{\\mathrm{BCLK}}\\approx512\\,\\mathrm{kHz}$, $f_{\\mathrm{WS}}\\approx16\\,\\mathrm{kHz}$, and a 16-frame repeating pattern.'},
                                        {'title': 'CAN Controller Initialization',
                                         'layout': 'code',
                                         'bullets': [],
                                         'takeaway': 'Configuration excerpt from can_counter.ino; the '
                                                     'complete sketch installs and starts the driver.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'code': 'twai_general_config_t general =\n'
                                                 '    TWAI_GENERAL_CONFIG_DEFAULT(GPIO_NUM_21, GPIO_NUM_22,\n'
                                                 '                                TWAI_MODE_NORMAL);\n'
                                                 'twai_timing_config_t timing = '
                                                 'TWAI_TIMING_CONFIG_500KBITS();\n'
                                                 'twai_filter_config_t filter = '
                                                 'TWAI_FILTER_CONFIG_ACCEPT_ALL();',
                                         'code_size': 18},
                                        {'title': 'CAN Counter Transmission',
                                         'layout': 'code',
                                         'bullets': [],
                                         'takeaway': 'A successful queue call does not by itself confirm '
                                                     'successful transmission.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'code': 'twai_message_t message = {};\n'
                                                 'message.identifier = 0x123;\n'
                                                 'message.data_length_code = 2;\n'
                                                 'message.data[0] = uint8_t(counter >> 8);\n'
                                                 'message.data[1] = uint8_t(counter);\n'
                                                 'esp_err_t result = twai_transmit(&message, 0);',
                                         'code_size': 18},
                                        {'title': 'CAN Two-Node Test',
                                         'layout': 'lab',
                                         'bullets': ['Wire two transceiver-equipped boards with a terminated '
                                                     'bench bus.',
                                                     'Build can_counter.ino with CAN_SENDER 1 on one board '
                                                     'and 0 on the other.',
                                                     'Look for TX acknowledged and matching incrementing '
                                                     'receiver values.'],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'done': 'ID 0x123 and DLC 2 are received; the high-byte-first '
                                                 'counter decodes correctly.'},
                                        {'title': 'Robot GPIO Assignments and Pin Conflicts',
                                         'layout': 'matrix',
                                         'bullets': [],
                                         'takeaway': 'Prepare one combined pin map; the separate bench '
                                                     'examples do not run together unchanged.',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'headers': ('BENCH', 'PINS', 'INTEGRATION CHECK'),
                                         'rows': [('UART', '16 / 17', 'Already used by the right encoder'),
                                                  ('I2C',
                                                   '21 / 22',
                                                   'Review all attached devices and addresses'),
                                                  ('SPI',
                                                   '18 / 19 / 23 / 27',
                                                   'Motor PWM and direction pins overlap'),
                                                  ('I2S', '26 / 25 / 27', 'Motor direction pins overlap'),
                                                  ('CAN',
                                                   '21 / 22',
                                                   'Conflicts with this I2C bench assignment')]},
                                        {'title': 'Communication Task Scheduling',
                                         'layout': 'sequence',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'steps': (('RECEIVE',
                                                    'BOUNDED WORK',
                                                    'Collect bytes or frames without an endless wait.'),
                                                   ('VALIDATE',
                                                    'COMPLETE MESSAGE',
                                                    'Check length, type, units, and freshness.'),
                                                   ('PUBLISH',
                                                    'LATEST VALID STATE',
                                                    'Let the control task consume a stable command.'))},
                                        {'title': 'Debugging: UART Output',
                                         'layout': 'diagnostic',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'rows': (('Garbled text', 'Baud and framing', 'Compare both ends.'),
                                                  ('No returned line',
                                                   'GPIO17 → GPIO16',
                                                   'Check jumper and monitor port.'),
                                                  ('Late control task',
                                                   'Bytes per line / rate',
                                                   'Reduce output and remeasure.'))},
                                        {'title': 'Debugging: I2C Transactions',
                                         'layout': 'diagnostic',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'rows': (('No ACK',
                                                   'Power / pull-ups / address',
                                                   'Verify idle levels and address bits.'),
                                                  ('SDA stays LOW',
                                                   'Short or stalled target',
                                                   'Inspect the powered circuit state.'),
                                                  ('ACK, wrong data',
                                                   'Register / byte order',
                                                   'Compare the complete transaction.'))},
                                        {'title': 'Debugging: SPI Data',
                                         'layout': 'diagnostic',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'rows': (('Always 0xFF',
                                                   'Selection / MISO drive',
                                                   'An undriven line can read HIGH.'),
                                                  ('Shifted bits',
                                                   'CPOL / CPHA / order',
                                                   'Compare sample edges.'),
                                                  ('Intermittent errors',
                                                   'Clock rate / wiring',
                                                   'Reduce speed and inspect signals.'))},
                                        {'title': 'Debugging: I2S Output',
                                         'layout': 'diagnostic',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'rows': (('No clock',
                                                   'Pin setup / initialization',
                                                   'Check BCLK and WS first.'),
                                                  ('Wrong sample values',
                                                   'Format / slot width',
                                                   'Decode a known pattern.'),
                                                  ('Gaps or clicks',
                                                   'Producer / buffer timing',
                                                   'Look for late refills.'))},
                                        {'title': 'Debugging: CAN Delivery',
                                         'layout': 'diagnostic',
                                         'bullets': [],
                                         'takeaway': '',
                                         'notes': 'Source: communication course handout. Full bench sketches '
                                                  'are in firmware/.',
                                         'rows': (('Queued, no success',
                                                   'Active peer / rate / ACK',
                                                   'A lone normal-mode sender lacks a peer ACK.'),
                                                  ('Repeated errors',
                                                   'Transceivers / wiring',
                                                   'Check CANH/L, reference, and termination.'),
                                                  ('BUS OFF',
                                                   'Correct fault, then reset',
                                                   'The bench sketch stops sending.'))},
                                        {'title': 'References',
                                         'layout': 'story',
                                         'bullets': ['Use the linked references in the course handout.',
                                                     'Espressif: UART, Wire, SPI, I2S, and classic TWAI '
                                                     'APIs.',
                                                     'NXP: I2C specification. Texas Instruments: CAN '
                                                     'physical layer.'],
                                         'takeaway': '',
                                         'notes': 'Official references are linked in the handout References '
                                                  'section.\n'
                                                  'https://docs.espressif.com/projects/arduino-esp32/en/latest/api/serial.html\n'
                                                  'https://docs.espressif.com/projects/arduino-esp32/en/latest/api/i2c.html\n'
                                                  'https://docs.espressif.com/projects/arduino-esp32/en/latest/api/spi.html\n'
                                                  'https://docs.espressif.com/projects/arduino-esp32/en/latest/api/i2s.html\n'
                                                  'https://docs.espressif.com/projects/esp-idf/en/v5.4/esp32/api-reference/peripherals/twai.html\n'
                                                  'https://www.nxp.com/docs/en/user-guide/UM10204.pdf\n'
                                                  'https://www.ti.com/lit/an/sloa101b/sloa101b.pdf'}]}}
