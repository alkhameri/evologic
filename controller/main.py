#!/usr/bin/env python3
"""
EvoLogic Controller - AI-Driven Hardware Evolution
Manages the evolution loop:
1. Generate new parameters using AI
2. Update and flash firmware
3. Collect performance metrics
4. Log to Elasticsearch
5. Repeat
"""

import json
import random
import time
from pathlib import Path
import subprocess
import serial
import serial.tools.list_ports
from elasticsearch import Elasticsearch
import threading

# local modules
from optimizer import EvolutionOptimizer
from mcp_server import run_server
from pathlib import Path
import shutil
import sys
import os

# AI model integration is handled by ai_model.py

# Configuration
ARDUINO_FQBN = "Seeeduino:nrf52:xiaonRF52840Sense"  # Board identifier for XIAO BLE Sense
FIRMWARE_PATH = Path(__file__).parent.parent / "firmware" / "template" / "template.ino"
ITERATIONS = 5  # Number of evolution cycles
ELASTIC_CLOUD_ID = os.environ.get("ELASTIC_CLOUD_ID")
ELASTIC_API_KEY = os.environ.get("ELASTIC_API_KEY")
INDEX_NAME = "evologic-metrics"

# NOTE: optimization logic is provided in controller/optimizer.py

class FirmwareManager:
    """Handles firmware updates and flashing"""
    def __init__(self, firmware_path):
        self.firmware_path = Path(firmware_path)
        
    def update_delay(self, delay_ms):
        """Update the BLINK_DELAY value in the firmware"""
        # Backward-compatible wrapper
        return self.update_params({"target_delay": int(delay_ms)})

    def update_params(self, params: dict):
        """Update BLINK_DELAY and DUTY_CYCLE in the firmware file.

        params expected keys: target_delay (ms), duty_cycle (0-100)
        """
        with open(self.firmware_path, "r") as f:
            content = f.read()

        # Replace or insert BLINK_DELAY
        if "#define BLINK_DELAY" in content:
            lines = content.split("\n")
            for i, line in enumerate(lines):
                if line.strip().startswith("#define BLINK_DELAY"):
                    lines[i] = f"#define BLINK_DELAY {int(params.get('target_delay', 1000))}"
                    break
            content = "\n".join(lines)
        else:
            content = content.replace("*/", f"*/\n\n#define BLINK_DELAY {int(params.get('target_delay', 1000))}")

        # Replace or insert DUTY_CYCLE
        if "#define DUTY_CYCLE" in content:
            lines = content.split("\n")
            for i, line in enumerate(lines):
                if line.strip().startswith("#define DUTY_CYCLE"):
                    lines[i] = f"#define DUTY_CYCLE {int(params.get('duty_cycle', 50))}"
                    break
            content = "\n".join(lines)
        else:
            content = content.replace("*/", f"*/\n\n#define DUTY_CYCLE {int(params.get('duty_cycle', 50))}")

        with open(self.firmware_path, "w") as f:
            f.write(content)
            
    def wait_for_port(self, timeout=10, check_interval=0.5):
        """Wait for the device to appear on a serial port after reset"""
        end_time = time.time() + timeout
        while time.time() < end_time:
            ports = list(serial.tools.list_ports.grep("USB"))
            if ports:
                # Wait an additional second for the port to be fully ready
                time.sleep(1)
                return ports[0].device
            time.sleep(check_interval)
        raise RuntimeError("Device not found after timeout")

    def compile_and_flash(self):
        """Compile and upload firmware to the board"""
        try:
            # Compile
            subprocess.run([
                "arduino-cli", "compile",
                "--fqbn", ARDUINO_FQBN,
                str(self.firmware_path)
            ], check=True)
            
            # Find initial port
            ports = list(serial.tools.list_ports.grep("USB"))
            if not ports:
                raise RuntimeError("No USB serial port found")
            port = ports[0].device
            
            # Upload
            subprocess.run([
                "arduino-cli", "upload",
                "--port", port,
                "--fqbn", ARDUINO_FQBN,
                str(self.firmware_path)
            ], check=True)
            
            # Wait for device to reconnect after flashing
            print("Waiting for device to reconnect...")
            new_port = self.wait_for_port()
            print(f"Device reconnected on {new_port}")
            
            return new_port
        except subprocess.CalledProcessError as e:
            print(f"Error during compile/flash: {e}")
            return None
        except RuntimeError as e:
            print(f"Error: {e}")
            return None

class MetricsCollector:
    """Collects performance metrics from the device"""
    def __init__(self, port=None, baudrate=115200, connect_delay=2):
        self.serial = None
        if not port:
            ports = list(serial.tools.list_ports.grep("USB"))
            if not ports:
                raise RuntimeError("No USB serial port found")
            port = ports[0].device
        
        # Try to connect with retries
        retries = 3
        while retries > 0:
            try:
                self.serial = serial.Serial(port, baudrate, timeout=1)
                break
            except serial.SerialException:
                retries -= 1
                if retries == 0:
                    raise
                time.sleep(1)
        
        # Wait for board initialization
        time.sleep(connect_delay)
    
    def __del__(self):
        """Cleanup serial connection"""
        self.close()
    
    def close(self):
        """Explicitly close the serial connection"""
        if self.serial:
            try:
                self.serial.close()
            except:
                pass  # Ignore errors during cleanup
            self.serial = None
        
    def collect_metrics(self, timeout=10):
        """Read metrics from serial port"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.serial.in_waiting:
                line = self.serial.readline().decode('utf-8').strip()
                try:
                    return json.loads(line)
                except json.JSONDecodeError:
                    continue
        return None

class ElasticLogger:
    """Logs metrics to Elasticsearch"""
    def __init__(self, cloud_id, api_key, index_name):
        self.es = Elasticsearch(
            cloud_id=cloud_id,
            api_key=api_key
        )
        self.index_name = index_name
        
        # Ensure index exists
        if not self.es.indices.exists(index=index_name):
            self.es.indices.create(
                index=index_name,
                mappings={
                    "properties": {
                        "timestamp": {"type": "date"},
                        "generation": {"type": "integer"},
                        "target_delay": {"type": "float"},
                        "duty_cycle": {"type": "float"},
                        "measured_delay": {"type": "float"},
                        "sample_count": {"type": "integer"},
                        "error": {"type": "float"}
                    }
                }
            )
    
    def log_metrics(self, generation, metrics):
        """Log a set of metrics to Elasticsearch"""
        document = {
            "timestamp": int(time.time() * 1000),
            "generation": generation,
            **metrics
        }
        
        self.es.index(
            index=self.index_name,
            document=document
        )

def main():
    print("EvoLogic Controller Starting")
    
    # Initialize components
    optimizer = EvolutionOptimizer()
    firmware = FirmwareManager(FIRMWARE_PATH)
    if not ELASTIC_CLOUD_ID or not ELASTIC_API_KEY:
        print("Warning: ELASTIC_CLOUD_ID or ELASTIC_API_KEY not set. Elastic logging will be disabled.")
        elastic = None
    else:
        elastic = ElasticLogger(ELASTIC_CLOUD_ID, ELASTIC_API_KEY, INDEX_NAME)

    # Optionally start the MCP server in background to expose tools
    if elastic:
        mcp_thread = threading.Thread(target=run_server, args=(elastic.es, INDEX_NAME), daemon=True)
        mcp_thread.start()
    
    # Run a few generations; optimizer handles population internally
    GENERATIONS = ITERATIONS
    for gen in range(GENERATIONS):
        print(f"\nGeneration {gen+1}/{GENERATIONS}")
        population = optimizer.generate_population()

        for idx, candidate in enumerate(population):
            print(f" Evaluating candidate {idx+1}/{len(population)}: {candidate}")
            print(f" Testing LED parameters: delay={candidate['target_delay']}ms, duty_cycle={candidate['duty_cycle']}%")
            firmware.update_params({
                "target_delay": candidate["target_delay"],
                "duty_cycle": candidate["duty_cycle"]
            })
            new_port = firmware.compile_and_flash()
            if not new_port:
                print(" Error flashing candidate, skipping")
                continue

            # Collect metrics using the new port
            try:
                collector = MetricsCollector(port=new_port)
                print(" Collecting metrics...")
                metrics = collector.collect_metrics()

                if metrics:
                    measured = float(metrics.get("measured_delay", 0.0))
                    error = abs(candidate["target_delay"] - measured)
                    print(f"  Measured {measured:.2f}ms error {error:.2f}ms")
                    optimizer.add_result(candidate, measured)

                    # Log enriched document to Elastic
                    doc = {
                        "target_delay": candidate["target_delay"],
                        "duty_cycle": candidate["duty_cycle"],
                        "measured_delay": measured,
                        "sample_count": int(metrics.get("sample_count", 0)),
                        "error": error
                    }
                    if elastic:
                        elastic.log_metrics(gen + 1, doc)
                else:
                    print("  Error collecting metrics for candidate")
            finally:
                collector.close()

            # small pause between flashes
            time.sleep(1)
    
    print("\nEvolution complete!")

if __name__ == "__main__":
    main()
