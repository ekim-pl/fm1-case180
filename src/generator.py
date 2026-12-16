"""Local FM-1 Case 180 configurator and print export."""
import argparse
import json
import mimetypes
import os
import re
import subprocess
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

import trimesh

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / 'designs/case.scad'
PROFILE = json.loads((ROOT / 'profile.json').read_text())
LABELS = {
    'wall': 'Wall thickness', 'rim_h': 'Faceplate thickness',
    'control_clearance': 'Clearance around controls',
    'clearance': 'Clearance per side', 'grip_inset': 'Grip rib projection',
}
LIMITS = {
    'wall': (1.6, 4, 2.4), 'rim_h': (1.2, 4, 1.2), 'control_clearance': (0.2, 0.7, 0.45),
    'clearance': (0, 0.8, 0.25), 'grip_inset': (0, 0.6, 0.35),
}
DEFAULTS = {key: limit[2] for key, limit in LIMITS.items()}
LEGACY_OPTIONS = {'roof', 'headroom', 'skirt', 'floor_h', 'rim_overlap'}
COLORS = {'cover': '#6e9592'}
PROFILE_LIMITS = {
    'body_w': (124, 220), 'body_d': (80, 150), 'corner': (2, 20),
    'body_h': (6.5, 45), 'port_x': (-100, 100), 'port_w': (10, 100),
    'knob_d': (2, 20), 'knob_h': (1, 25), 'key_h': (0.2, 8), 'button_h': (0.2, 8),
    'foot_d': (2, 30), 'foot_h': (0.2, 15),
}
PROFILE_ARRAYS = {'port_plugs': 4, 'knobs': 2, 'screen': 2, 'glass': 2, 'display': 2,
                  'keyboard': 4, 'buttons': 5, 'feet': 2}
SINGLE_ROWS = {'screen', 'glass', 'display', 'keyboard'}


def validate_rows(rows, length, name):
    if not isinstance(rows, list) or any(
        not isinstance(row, list) or len(row) != length or any(
            type(value) not in (int, float) or not -250 <= value <= 250
            for value in row
        ) for row in rows
    ):
        raise ValueError(f'Invalid format for profile field {name}.')


def configuration(data):
    sections = {'options': DEFAULTS, 'colors': COLORS, 'profile': PROFILE}
    if not isinstance(data, dict) or set(data) - sections.keys():
        raise ValueError('Invalid variant format.')
    config = {}
    for key, defaults in sections.items():
        overrides = data.get(key, {})
        legacy = LEGACY_OPTIONS if key == 'options' else set()
        if not isinstance(overrides, dict) or set(overrides) - defaults.keys() - legacy:
            raise ValueError(f'Invalid fields in {key}.')
        config[key] = defaults | {name: value for name, value in overrides.items()
                                  if name not in legacy}

    for key, values, limits in [('option', config['options'], LIMITS),
                                ('profile', config['profile'], PROFILE_LIMITS)]:
        for name, (low, high, *_) in limits.items():
            value = values[name]
            if type(value) not in (int, float) or not low <= value <= high:
                raise ValueError(f'The {key} parameter {name} must be between {low} and {high} mm.')
    color = config['colors']['cover']
    if not isinstance(color, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
        raise ValueError('Invalid case color.')
    profile = config['profile']
    for name, length in PROFILE_ARRAYS.items():
        value = profile[name]
        validate_rows([value] if name in SINGLE_ROWS else value, length, name)
    if (any(width <= 0 or height <= 0 for _, _, width, height in profile['port_plugs'])
            or min(*profile['glass'], *profile['display'], *profile['keyboard'][2:]) <= 0
            or any(w <= 0 or d <= 0 or r < 0 for _, _, w, d, r in profile['buttons'])):
        raise ValueError('Invalid cutout dimensions in the profile.')
    return config


def case_source(config):
    profile = config['profile']
    parameters = {key: profile[key] for key in (*PROFILE_LIMITS, *PROFILE_ARRAYS)}
    parameters.update(config['options'])
    source = DESIGN.read_text()
    for name, value in parameters.items():
        source, count = re.subn(rf'^{name} = [^;]+;', f'{name} = {json.dumps(value)};', source,
                               count=1, flags=re.MULTILINE)
        if count != 1:
            raise RuntimeError(f'Missing OpenSCAD parameter {name}.')
    return source


@lru_cache(maxsize=12)
def mesh(source, part):
    # Snap has a private /tmp, and OpenSCAD needs a seekable output for binary STL.
    result = subprocess.run(
        [os.environ.get('OPENSCAD', 'openscad'), '--export-format', 'asciistl',
         '-D', f'part="{part}"', '-o', '-', '-'],
        input=source.encode('utf-8'), capture_output=True, timeout=100,
    )
    stderr = result.stderr.decode('utf-8', errors='replace')
    if result.returncode or 'ERROR:' in stderr or not result.stdout:
        raise ValueError(f'OpenSCAD ({part}): {stderr.strip()[-900:]}')
    model = trimesh.load_mesh(BytesIO(result.stdout), file_type='stl')
    if not model.is_volume or model.body_count != 1:
        raise ValueError(f'{part}: the mesh does not form a single watertight solid.')
    return model


def scene_data(model):
    return {'vertices': model.vertices.round(5).tolist(),
            'faces': model.faces.tolist(), 'size': model.extents.tolist()}


def device_scene(model, config):
    profile = config['profile']
    seat = config['options']['rim_h'] + .02
    keyboard_y = profile['keyboard'][1]
    screen_x, screen_y = profile['screen']
    glass_w, glass_d = profile['glass']
    colors = []
    for x, y, z in model.triangles_center:
        x, y = -x, y + profile['body_d'] / 2
        color = '#b3b5ae'
        if z > seat + profile['body_h']:
            color = '#414441'
        elif z < seat - .025:
            if (abs(x-screen_x) <= glass_w/2 and abs(y-screen_y) <= glass_d/2
                    and z > seat - .23):
                color = '#1f292d'
            elif y < keyboard_y:
                color = '#eee8d7'
            else:
                color = '#383b39'
        colors.append(color)
    return scene_data(model) | {'faceColors': colors}


def three_mf(name, model, color):
    # Core 3MF layout and material metadata adapted from FM-1 Case 360 by ekiM.
    root = ET.Element('model', unit='millimeter',
                      xmlns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02')
    ET.SubElement(root, 'metadata', name='LicenseTerms').text = (ROOT / 'LICENSE').read_text()
    resources = ET.SubElement(root, 'resources')
    materials = ET.SubElement(resources, 'basematerials', id='1')
    ET.SubElement(materials, 'base', name=name, displaycolor=color.upper())
    obj = ET.SubElement(resources, 'object', id='2', name=name, type='model', pid='1', pindex='0')
    geometry = ET.SubElement(obj, 'mesh')
    vertices = ET.SubElement(geometry, 'vertices')
    triangles = ET.SubElement(geometry, 'triangles')
    for point in model.vertices:
        ET.SubElement(vertices, 'vertex', dict(zip('xyz', (f'{coord:.9g}' for coord in point))))
    for face in model.faces:
        ET.SubElement(triangles, 'triangle', dict(zip(('v1', 'v2', 'v3'), map(str, face))))
    ET.SubElement(ET.SubElement(root, 'build'), 'item', objectid='2')
    output = BytesIO()
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        archive.writestr('3D/3dmodel.model', ET.tostring(root, encoding='utf-8', xml_declaration=True))
        archive.writestr('_rels/.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel" Target="/3D/3dmodel.model"/></Relationships>')
        archive.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/></Types>')
    return output.getvalue()


def package(config, part):
    source = case_source(config)
    model = mesh(source, part).copy()
    model.apply_translation(-model.bounds[0])
    name = 'fm1-case180' if part == 'cover' else 'fm1-case180-fit-sample'
    color = config['colors']['cover']
    output = BytesIO()
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        archive.writestr(f'STL/{name}.stl', model.export(file_type='stl'))
        archive.writestr(f'3MF/{name}.3mf', three_mf(name, model, color))
        archive.writestr('colors.csv', f'part,quantity,color,plate\n{name},1,{color},1\n')
        archive.writestr('variant.json', json.dumps(config, indent=2))
        archive.writestr('profile.json', json.dumps(config['profile'], indent=2))
        archive.writestr('case.scad', source.replace('part = "cover";', f'part = "{part}";', 1))
        for filename in ('README.md', 'LICENSE', 'branding/fm1-case180-poster.png'):
            archive.write(ROOT / filename, filename)
    return output.getvalue()


class Handler(BaseHTTPRequestHandler):
    def send(self, body, mime, status=200, filename=None):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        if filename:
            self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, data):
        self.send(json.dumps(data).encode(), 'application/json')

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/defaults':
            self.send_json(configuration({}) | {'limits': LIMITS, 'labels': LABELS})
        elif path == '/LICENSE':
            self.send((ROOT / 'LICENSE').read_bytes(), 'text/plain; charset=utf-8')
        elif path in ('/', '/app.js', '/style.css'):
            asset = ROOT / 'web' / ('index.html' if path == '/' else path[1:])
            self.send(asset.read_bytes(), mimetypes.guess_type(asset)[0] + '; charset=utf-8')
        else:
            self.send_error(404)

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in ('/scene', '/sample-scene', '/device-scene', '/export', '/samples'):
            return self.send_error(404)
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 8192 or self.headers.get_content_type() != 'application/json':
                raise ValueError('A JSON variant no larger than 8 KiB is required.')
            config = configuration(json.loads(self.rfile.read(size)))
            sample = path in ('/samples', '/sample-scene')
            part = 'fit_sample' if sample else 'cover'
            if path == '/device-scene':
                self.send_json(device_scene(mesh(case_source(config), 'device'), config))
            elif path in ('/scene', '/sample-scene'):
                self.send_json(scene_data(mesh(case_source(config), part)))
            else:
                filename = 'fm1-case180-fit-sample.zip' if sample else 'fm1-case180.zip'
                self.send(package(config, part), 'application/zip', filename=filename)
        except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
            self.send(str(exc).encode(), 'text/plain; charset=utf-8', 400)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=18767)
    parser.add_argument('--export', type=Path, help='Write a printable ZIP')
    parser.add_argument('--config', type=Path, help='Load a JSON variant for CLI export')
    parser.add_argument('--samples', action='store_true', help='Export the fit sample')
    args = parser.parse_args()
    if args.export:
        try:
            config = configuration(json.loads(args.config.read_text()) if args.config else {})
            args.export.write_bytes(package(config, 'fit_sample' if args.samples else 'cover'))
        except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
            parser.exit(1, f'{exc}\n')
        return
    if args.config or args.samples:
        parser.error('--config and --samples require --export')
    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        print(f'FM-1 Case 180: http://{args.host}:{server.server_port}/', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
