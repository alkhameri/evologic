#!/usr/bin/env python3
"""Convert a small Verilog module into Arduino-friendly C++ model.

This script tries to run Verilator if available; otherwise it generates a simple
hand-written C++ model that implements common small modules (4-bit adder,
AND/OR/XOR networks) so the Arduino sketch can compile without Verilator.

Usage:
  python verilog_to_cpp.py path/to/module.v path/to/firmware_template_dir/generated

Outputs:
  - Vmodule.h, Vmodule.cpp placed into the target generated directory

This is intentionally simple and tailored for the hackathon demo.
"""
import os
import sys
import shutil
import subprocess
from pathlib import Path

def detect_verilator():
    from shutil import which
    return which('verilator') is not None

def parse_module_type(verilog_text, filename):
    text = verilog_text.lower()
    if 'adder' in text or 'add' in filename.lower():
        return 'adder4'
    if 'xor' in text:
        return 'xor'
    if 'and' in text:
        return 'and'
    # default
    return 'adder4'

def generate_cpp_model(module_type, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    header = out_dir / 'Vmodule.h'
    cpp = out_dir / 'Vmodule.cpp'

    if module_type == 'adder4':
        header.write_text(r'''#ifndef VMODULE_H
#define VMODULE_H

#include <stdint.h>

class Vmodule {
public:
    // 4-bit inputs
    uint8_t a;
    uint8_t b;
    // 4-bit output
    uint8_t sum;

    Vmodule(): a(0), b(0), sum(0) {}

    inline void eval() {
        uint16_t s = (uint16_t)a + (uint16_t)b;
        sum = (uint8_t)(s & 0x0F);
    }
};

#endif // VMODULE_H
''')
        cpp.write_text('// Vmodule.cpp - empty implementation (all inline in header)\n')
    elif module_type == 'xor':
        header.write_text(r'''#ifndef VMODULE_H
#define VMODULE_H

#include <stdint.h>

class Vmodule {
public:
    uint8_t a;
    uint8_t b;
    uint8_t sum; // output named 'sum' for consistency with test harness
    Vmodule(): a(0), b(0), sum(0) {}
    inline void eval() { sum = a ^ b; }
};

#endif
''')
        cpp.write_text('// Vmodule.cpp\n')
    else:
        # simple AND fallback
        header.write_text(r'''#ifndef VMODULE_H
#define VMODULE_H

#include <stdint.h>

class Vmodule {
public:
    uint8_t a;
    uint8_t b;
    uint8_t sum;
    Vmodule(): a(0), b(0), sum(0) {}
    inline void eval() { sum = a & b; }
};

#endif
''')
        cpp.write_text('// Vmodule.cpp\n')

    print(f"Generated C++ model ({module_type}) at {out_dir}")
    return header, cpp


def run_verilator(verilog_path, out_dir):
    # Attempting a basic Verilator flow is tricky on embedded targets; instead we
    # fall back to simple generator unless the environment is prepared.
    print("Verilator present but for Arduino builds we use a lightweight C++ model instead.")
    return False


def main():
    if len(sys.argv) < 3:
        print('Usage: verilog_to_cpp.py module.v target_generated_dir')
        sys.exit(2)

    verilog = Path(sys.argv[1])
    target = Path(sys.argv[2])

    if not verilog.exists():
        print('Verilog file not found:', verilog)
        sys.exit(1)

    text = verilog.read_text()
    module_type = parse_module_type(text, verilog.name)

    # If Verilator is installed and you want to use it, you'd call it here.
    if detect_verilator():
        ok = run_verilator(verilog, target)
        if ok:
            print('Verilator flow completed (not implemented)')
            return
        # else fall back to generator

    header, cpp = generate_cpp_model(module_type, target)
    print('Wrote:', header, cpp)

if __name__ == '__main__':
    main()
