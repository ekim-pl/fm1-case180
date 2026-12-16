// FM-1 top-mounted case, mm. Origin: center of the faceplate on the print bed.
// Front is negative Y. The frame is mirrored along X for the upside-down print orientation.
part = "cover"; // [cover,fit_sample,device]
body_w = 161.5;
body_d = 96.5;
body_h = 18.7;
corner = 9;
port_x = -26.75;
port_w = 53.5;
port_plugs = [[-5.5, 9.4, 14, 13], [-18.2, 9.4, 12, 11],
              [-31.5, 9.4, 16, 12], [-45, 9.4, 18, 16]];
knobs = [[-67.3, 81.3], [-50.1, 81.3], [-67.3, 64.3], [-50.1, 64.3],
         [10.3, 81.3], [28.5, 81.3], [46.8, 81.3], [65, 81.3]];
knob_d = 8.1;
knob_h = 7;
screen = [-19.9, 70.1];
glass = [38.4, 38.5];
display = [28.1, 28.1];
keyboard = [0.1, 23.6, 149.8, 35.6];
buttons = [[-58.9, 50.9, 25.1, 8, 1.6], [37.8, 58.5, 64.8, 22.8, 2.8]];
key_h = 1.4;
button_h = 1.4;
feet = [[-67.8, 14.1], [67.8, 14.1], [-67.8, 82.6], [67.8, 82.6]];
foot_d = 13.6;
foot_h = 2.9;

wall = 2.4;
rim_h = 1.2;          // faceplate thickness
control_clearance = 0.45; // clearance per edge around a control
clearance = 0.25;     // nominal gap per side away from the grip ribs
grip_inset = 0.35;    // rib projection from the inner wall
port_clearance = 0.5;
port_top_margin = 3.65; // stock connector area starts this far below the top
outer_bevel = 0.6;
mouth_flare = 0.45;
entry_bevel = 1.2;
grip_length = 11;
grip_spacing = min(23, body_d/2 - corner - grip_length/2 - 1);
sample_h = 6.5;       // wall height below the rim on the fit sample
$fn = 80;
eps = 0.02;

inner_x = body_w / 2 + clearance;
inner_y = body_d / 2 + clearance;

assert(part == "cover" || part == "fit_sample" || part == "device", "Unknown part");
assert(wall > max(outer_bevel, mouth_flare) && rim_h > 0);
assert(body_h >= sample_h && sample_h > 4.8 + entry_bevel);
assert(grip_inset >= 0 && grip_inset <= 0.6 && clearance >= 0);
assert(grip_spacing > grip_length / 2);

module section(extra, z) {
    translate([0, 0, z])
        linear_extrude(eps)
            offset(r = corner + clearance + extra)
                square([body_w - 2*corner, body_d - 2*corner], center = true);
}

module rear_cutout(x, width, distance_from_top, end) {
    start = rim_h + max(0, distance_from_top);
    if (start < end)
        translate([x - width/2 - port_clearance, inner_y - eps, start])
            cube([width + 2*port_clearance, wall + 2*eps, end - start + eps]);
}

// Control coordinates in the measurement profile are relative to the front edge.
module rounded_at(x, y, w, d, radius, z, height) {
    $fn = part == "device" ? 24 : 48;
    r = min(radius, min(w, d)/2 - eps);
    translate([x, y - body_d/2, z])
        linear_extrude(height)
            offset(r = r) square([w - 2*r, d - 2*r], center = true);
}

// Button locations use the measured group extents from Case 360.
module each_button() {
    // The preview and printable apertures share the same button positions.
    gap = part == "device" ? 0 : control_clearance;
    start = part == "device" ? rim_h + eps - button_h : -eps;
    for (j = [0:1:len(buttons)-1])
        let(b = buttons[j], cols = j == 0 ? 2 : 6, rows = j == 0 ? 1 : 2)
        for (i = [0:cols-1], row = [0:rows-1])
            let(x = b[0] + (i-(cols-1)/2)*b[2]/cols,
                y = b[1] + (row-(rows-1)/2)*b[3]/rows)
                rounded_at(x, y, b[2]/cols*.8+2*gap, b[3]/rows*.75+2*gap,
                           b[4]+gap, start, rim_h+2*eps-start);
}

module panel_openings() {
    gap = 2*control_clearance;
    rounded_at(screen[0], screen[1], glass[0]+gap, glass[1]+gap, 1.5, -eps, rim_h+3*eps);
    rounded_at(keyboard[0], keyboard[1], keyboard[2]+gap, keyboard[3]+gap,
               3.5, -eps, rim_h+3*eps);
    for (p = knobs)
        translate([p[0], p[1]-body_d/2, -eps])
            cylinder(d = knob_d+gap, h = rim_h+3*eps, $fn = 48);
    each_button();
}

module shell(height) {
    end = rim_h + height;
    difference() {
        hull() {
            section(wall - outer_bevel, 0);
            section(wall, outer_bevel);
            section(wall, end - eps);
        }
        panel_openings();
        hull() {
            section(0, rim_h);
            section(0, end - entry_bevel);
        }
        hull() {
            section(0, end - entry_bevel - eps);
            section(mouth_flare, end + eps);
        }

        // Open the ends of the walls for cables, keeping as much rear wall above them as possible.
        rear_cutout(port_x, port_w, port_top_margin - port_clearance, end);
        for (plug = port_plugs)
            rear_cutout(plug[0], plug[2], body_h - plug[1] - plug[3]/2 - port_clearance, end);
    }
}

module grip_rib() {
    rotate([90, 0, 0])
        linear_extrude(grip_length, center = true)
            polygon([[eps, 0.6], [-grip_inset, 1.5], [-grip_inset, 3.2], [eps, 4.8]]);
}

module frame(height) {
    shell(height);
    if (grip_inset > 0)
        for (side = [-1, 1], y = [-grip_spacing, grip_spacing])
            translate([side*inner_x, y, rim_h])
                scale([side, 1, 1]) grip_rib();
}

module device() {
    seat = rim_h + eps;  // avoids z-fighting with the inside of the faceplate
    difference() {
        rounded_at(0, body_d/2, body_w, body_d, corner, seat, body_h);
        for (i = [0:1:len(port_plugs)-1])
            let(p = port_plugs[i])
            translate([p[0], body_d/2 + eps, seat + body_h - p[1]])
                rotate([90, 0, 0])
                    scale(i == 2 ? [2, 1, 1] : [1, 1, 1])
                        cylinder(d = i == 3 ? 5.6 : 3.8, h = 2, $fn = 32);
    }
    for (p = knobs)
        translate([p[0], p[1]-body_d/2, seat-knob_h])
            cylinder(d = knob_d, h = knob_h+eps, $fn = 48);
    for (p = feet)
        translate([p[0], p[1]-body_d/2, seat+body_h-eps])
            cylinder(d = foot_d, h = foot_h+eps, $fn = 48);
    rounded_at(screen[0], screen[1], glass[0], glass[1], 1, seat-.12, .12+eps);
    rounded_at(screen[0], screen[1], display[0], display[1], 1, seat-.22, .12);
    for (i = [0:15])
        rounded_at(keyboard[0]+(i-7.5)*keyboard[2]/16.3, keyboard[1]-keyboard[3]*.24,
                   7.5, 14, 3.4, seat-key_h, key_h+eps);
    for (i = [.5,1.5,2.5,4.5,5.5,7.5,8.5,9.5,11.5,12.5,14.5])
        rounded_at(keyboard[0]+(i-7.5)*keyboard[2]/16.3, keyboard[1]+keyboard[3]*.24,
                   7.5, 14, 3.4, seat-key_h, key_h+eps);
    each_button();
}

mirror([1, 0, 0])
    if (part == "device") device();
    else frame(part == "cover" ? body_h : sample_h);
