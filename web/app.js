// Mesh lighting adapted from FM-1 Case 360 by ekiM.
const $ = id => document.getElementById(id);
const canvas = $('view');
const gl = canvas.getContext('webgl', { antialias: true });
const inputs = {};
let model, render, version = 0, timer;
let yaw = -.45, pitch = .95, drag;

function rgb(hex) {
  const value = parseInt(hex.slice(1), 16);
  return [16, 8, 0].map(bits => ((value >> bits) & 255) / 255);
}

function createRenderer() {
  const program = gl.createProgram();
  const sources = [
    [gl.VERTEX_SHADER, `
      attribute vec4 point;
      attribute vec3 surfaceColor;
      uniform vec4 view;
      uniform vec2 scale;
      varying vec3 shadedColor;
      void main() {
        float x = dot(point.xy, view.xy);
        float y = dot(point.xy, vec2(-view.y, view.x));
        gl_Position = vec4(x * scale.x, (y * view.z + point.z * view.w) * scale.y,
                           (y * view.w - point.z * view.z) / 400.0, 1.0);
        shadedColor = surfaceColor * point.w;
      }`],
    [gl.FRAGMENT_SHADER, `
      precision mediump float;
      uniform vec3 color;
      varying vec3 shadedColor;
      void main() { gl_FragColor = vec4(color * shadedColor, 1.0); }`],
  ];
  for (const [type, source] of sources) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.enable(gl.DEPTH_TEST);
  const point = gl.getAttribLocation(program, 'point');
  const surfaceColor = gl.getAttribLocation(program, 'surfaceColor');
  gl.enableVertexAttribArray(point);
  gl.enableVertexAttribArray(surfaceColor);
  const uniforms = Object.fromEntries(['view', 'scale', 'color'].map(key => [key, gl.getUniformLocation(program, key)]));
  return {...uniforms, point, surfaceColor, buffers: {
    cover: gl.createBuffer(), device: gl.createBuffer(),
  }};
}

function upload({vertices, faces, faceColors}, name, centerZ) {
  if (!gl) return;
  render ||= createRenderer();
  const data = faces.flatMap((face, i) => {
    const [a, b, c] = face.map(i => vertices[i]);
    const u = b.map((val, i) => val - a[i]), v = c.map((val, i) => val - a[i]);
    const x = u[1]*v[2] - u[2]*v[1], y = u[2]*v[0] - u[0]*v[2], z = u[0]*v[1] - u[1]*v[0];
    const light = .76 + .29 * (.35*x + .4*y - .82*z) / (Math.hypot(x, y, z) || 1);
    const color = faceColors ? rgb(faceColors[i]) : [1, 1, 1];
    return [a, b, c].flatMap(([px, py, pz]) => [-px, py, centerZ - pz, light, ...color]);
  });
  gl.bindBuffer(gl.ARRAY_BUFFER, render.buffers[name]);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
}

function drawMesh(name, mesh, color) {
  gl.bindBuffer(gl.ARRAY_BUFFER, render.buffers[name]);
  gl.vertexAttribPointer(render.point, 4, gl.FLOAT, false, 28, 0);
  gl.vertexAttribPointer(render.surfaceColor, 3, gl.FLOAT, false, 28, 16);
  gl.uniform3fv(render.color, color);
  gl.drawArrays(gl.TRIANGLES, 0, mesh.faces.length * 3);
}

function draw() {
  if (!gl || !model || !render) return;
  const dpi = Math.min(devicePixelRatio, 2);
  canvas.width = Math.round(canvas.clientWidth * dpi);
  canvas.height = Math.round(canvas.clientHeight * dpi);
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  const scale = 1.65 * Math.min(canvas.width, canvas.height) / Math.hypot(...model.size);
  gl.uniform4f(render.view, Math.cos(yaw), Math.sin(yaw), Math.sin(pitch), Math.cos(pitch));
  gl.uniform2f(render.scale, scale / canvas.width, scale / canvas.height);
  if (model.device && $('show-device').checked) drawMesh('device', model.device, [1, 1, 1]);
  drawMesh('cover', model, rgb($('color').value));
}

function config() {
  if (!$('config').reportValidity()) throw Error('Check that the dimensions are within their allowed ranges.');
  return {
    options: Object.fromEntries(Object.entries(inputs).map(([key, input]) => [key, input.valueAsNumber])),
    colors: {cover: $('color').value},
    profile: JSON.parse($('profile').value),
  };
}

async function request(path) {
  const response = await fetch(path, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(config()),
  });
  if (!response.ok) throw Error(await response.text());
  return response;
}

function refresh() {
  const ticket = ++version;
  clearTimeout(timer);
  timer = setTimeout(async () => {
    $('status').textContent = 'Generating model…';
    try {
      const sample = $('part').value === 'sample';
      const next = await (await request(sample ? '/sample-scene' : '/scene')).json();
      if (ticket !== version) return;
      upload(next, 'cover', next.size[2]/2);
      model = next;
      draw();
      $('dimensions').textContent = next.size.map(n => n.toLocaleString('en', {maximumFractionDigits: 2})).join(' × ') + ' mm';
      $('status').textContent = gl ? '' : 'The 3D preview requires WebGL. You can still export the model.';
      if (gl && $('show-device').checked) {
        $('status').textContent = 'Loading the FM-1 model…';
        const device = await (await request('/device-scene')).json();
        if (ticket !== version) return;
        upload(device, 'device', next.size[2]/2);
        model.device = device;
        draw();
        $('status').textContent = '';
      }
    } catch (error) {
      if (ticket === version) $('status').textContent = error.message;
    }
  }, 250);
}

function save(blob, filename) {
  const url = URL.createObjectURL(blob);
  const anchor = Object.assign(document.createElement('a'), {href: url, download: filename});
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function orient(angle) { pitch = angle; draw(); }
$('top').onclick = () => orient(.95);
$('bottom').onclick = () => orient(-.95);
$('part').onchange = refresh;
$('show-device').onchange = () => {
  if ($('show-device').checked && !model?.device) refresh();
  else draw();
};
$('color').oninput = draw;
$('profile').oninput = refresh;
$('config').onsubmit = event => event.preventDefault();
canvas.onpointerdown = event => {
  drag = [event.clientX, event.clientY];
  canvas.setPointerCapture(event.pointerId);
};
canvas.onpointermove = event => {
  if (!drag) return;
  yaw += (event.clientX - drag[0]) * .01;
  orient(Math.max(-1.57, Math.min(1.57, pitch + (event.clientY - drag[1]) * .01)));
  drag = [event.clientX, event.clientY];
};
canvas.onlostpointercapture = () => { drag = null; };
canvas.onkeydown = event => {
  const step = {ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, .12], ArrowDown: [0, -.12]}[event.key];
  if (!step) return;
  event.preventDefault();
  yaw += step[0];
  orient(Math.max(-1.57, Math.min(1.57, pitch + step[1])));
};
new ResizeObserver(draw).observe(canvas);

try {
  const response = await fetch('/defaults');
  if (!response.ok) throw Error('Could not load the default configuration.');
  const defaults = await response.json();
  for (const [key, [min, max, value]] of Object.entries(defaults.limits)) {
    const input = Object.assign(document.createElement('input'), {
      type: 'number', min, max, value, step: 'any', required: true,
    });
    input.oninput = refresh;
    const label = document.createElement('label');
    label.append(defaults.labels[key] + ' (mm)', input);
    $('options').append(label);
    inputs[key] = input;
  }
  $('profile').value = JSON.stringify(defaults.profile, null, 2);
  $('color').value = defaults.colors.cover;
  $('save').onclick = () => {
    try {
      save(new Blob([JSON.stringify(config(), null, 2)], {type: 'application/json'}), 'variant.json');
    } catch (error) { $('status').textContent = error.message; }
  };
  $('load').onchange = async () => {
    const [file] = $('load').files;
    if (!file) return;
    try {
      const data = JSON.parse(await file.text());
      if (!data || typeof data !== 'object' || Array.isArray(data)) throw Error('Invalid variant.');
      for (const [key, input] of Object.entries(inputs)) input.value = data.options?.[key] ?? defaults.options[key];
      $('color').value = data.colors?.cover ?? defaults.colors.cover;
      $('profile').value = JSON.stringify({...defaults.profile, ...data.profile}, null, 2);
      refresh();
    } catch (error) { $('status').textContent = error.message; }
    finally { $('load').value = ''; }
  };
  $('download').onclick = async () => {
    $('download').disabled = true;
    const sample = $('part').value === 'sample';
    $('status').textContent = 'Preparing ZIP…';
    try {
      const response = await request(sample ? '/samples' : '/export');
      save(await response.blob(), sample ? 'fm1-case180-fit-sample.zip' : 'fm1-case180.zip');
      $('status').textContent = 'ZIP download started.';
    } catch (error) { $('status').textContent = error.message; }
    finally { $('download').disabled = false; }
  };
  refresh();
} catch (error) {
  $('status').textContent = error.message;
}
