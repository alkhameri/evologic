// Parametric case for Seeed XIAO BLE Sense (simple holder)

// Parameters
width = 24; // mm
height = 30; // mm
thickness = 2.5; // mm
lip = 2; // mm

module holder() {
    difference() {
        // Outer box
        translate([0,0,0])
            cube([width, height, thickness]);
        // Inner cutout
        translate([1.5,1.5,0.5])
            cube([width-3, height-3, thickness+1]);
    }
}

module lid() {
    translate([0,0,0])
        cube([width, height, thickness/2]);
}

// Export
holder();
translate([0,0,thickness]) lid();
