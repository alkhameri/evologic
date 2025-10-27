# EvoLogic - AI-Driven Self-Evolving Circuits

A CalHacks project demonstrating AI-driven hardware evolution using the Seeed XIAO BLE Sense, Elastic Cloud, and Python.

![EvoLogic Demo](demo_assets/evolution_graph.png)

## What it Does

EvoLogic creates a feedback loop between AI and hardware:
1. AI generates LED blinking patterns
2. Pattern is flashed to XIAO BLE Sense board
3. Board measures actual timing performance
4. Results feed back to AI for next generation
5. All metrics stored in Elastic Cloud for analysis

The system demonstrates:
- Hardware/AI feedback loops
- Real-time performance measurement
- Elastic Cloud monitoring
- Arduino CLI automation

## Quick Start

### Prerequisites

1. Hardware:
   - Seeed XIAO BLE Sense (nRF52840)
   - USB cable

2. Software:
   ```bash
   # Install Arduino CLI
   curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | sh

   # Install Python dependencies
   pip install pyserial elasticsearch requests

   # Add Seeed board support
   arduino-cli config add board_manager.additional_urls https://files.seeedstudio.com/arduino/package_seeeduino_boards_index.json
   arduino-cli core update-index
   arduino-cli core install Seeeduino:nrf52
   ```

3. Elastic Cloud:
   - Create account at cloud.elastic.co
   - Create deployment (I/O Optimized template)
   - Update credentials in `controller/main.py`

### Running

1. Connect XIAO BLE Sense board via USB

2. Start the evolution:
   ```bash
   cd controller
   python main.py
   ```

3. Monitor results:
   - Check serial output for real-time metrics
   - View Kibana dashboard (see elastic/setup_notes.md)
   - Each generation tries to minimize difference between target and measured delay

## Project Structure

```
evologic/
├── controller/         # Python evolution controller
│   └── main.py
├── firmware/          # Arduino firmware
│   └── template.ino
├── elastic/           # Elastic Cloud setup
│   └── setup_notes.md
└── demo_assets/       # Screenshots, graphs
```

## Hackathon Tracks

1. **Elastic** - Demonstrates real-time metrics collection, visualization, and analysis using Elastic Cloud and Kibana.

2. **Crater** - Uses arduino-cli for automated firmware builds and flashing, showing CI/CD concepts for embedded systems.

3. **Best Hardware Hack** - Creates an AI-driven feedback loop with real hardware, measuring and optimizing physical system performance.

## Implementation Notes

- Firmware prints JSON metrics over serial
- Controller uses arduino-cli for hands-free operation
- Basic AI loop included; can be extended to use OpenAI/Claude
- All data stored in Elasticsearch for analysis
- Kibana dashboard shows evolution progress

## Next Steps

- Add more evolution parameters (brightness, pattern complexity)
- Implement proper AI model integration
- Add real-time Kibana dashboard updates
- Extend to multiple connected devices
- Add hardware-in-the-loop testing