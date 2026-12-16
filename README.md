# FM-1 Case 180

[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](#run-with-docker)
[![OpenSCAD](https://img.shields.io/badge/CAD-OpenSCAD-F9D72C?logo=openscad&logoColor=black)](https://github.com/ekim-pl/fm1-case180/blob/main/designs/case.scad)
[![Export formats](https://img.shields.io/badge/Exports-STL%20%7C%203MF-536DFE)](#configure-and-export)

A parametric, 3D-printable case that slips over the assembled M-VAVE FM-1 from above. Its one-piece shell covers the front panel and sides, with cutouts for the display, keyboard, buttons, knobs, and rear connectors. The underside stays open.

[Downloads](#downloads) · [Quick start](#quick-start) · [Configure and export](#configure-and-export) · [Check the fit](#check-the-fit) · [License](LICENSE)

![Exploded view of the FM-1 Case 180 slip-on shell above the assembled FM-1](branding/fm1-case180-poster.png)

## Downloads

The default print files are available in [FM-1 Case 180 v0.1.0](https://github.com/ekim-pl/fm1-case180/releases/tag/v0.1.0). Start with the [fit sample](#check-the-fit) before printing the full case.

| Model | STL | 3MF |
| --- | --- | --- |
| Full case | [Download STL](https://github.com/ekim-pl/fm1-case180/releases/download/v0.1.0/fm1-case180.stl) | [Download 3MF](https://github.com/ekim-pl/fm1-case180/releases/download/v0.1.0/fm1-case180.3mf) |
| Fit sample | [Download STL](https://github.com/ekim-pl/fm1-case180/releases/download/v0.1.0/fm1-case180-fit-sample.stl) | [Download 3MF](https://github.com/ekim-pl/fm1-case180/releases/download/v0.1.0/fm1-case180-fit-sample.3mf) |

## Quick start

### Run with Docker

Install Docker with Compose v2 and start Docker. The 3D preview requires a browser with WebGL support.

```sh
git clone https://github.com/ekim-pl/fm1-case180.git
cd fm1-case180
docker compose up --build -d
```

Open the [local configurator](http://127.0.0.1:18767/). The first build installs Python dependencies and OpenSCAD inside the container. Compose publishes the configurator on localhost.

- Check startup with `docker compose ps` or follow the log with `docker compose logs -f case180`.
- If port 18767 is busy, add `FM1_PORT=18768` to a `.env` file next to `compose.yaml`, rerun Compose, and open [port 18768](http://127.0.0.1:18768/).
- Stop the configurator with `docker compose down`.

### Run without Docker

Install Python 3 with `venv` and add OpenSCAD to your PATH. From the repository directory, run:

```sh
./setup
./start
```

Open the [local configurator](http://127.0.0.1:18767/). Keep the terminal open while using it and press **Ctrl+C** to stop it. If the port is busy, run `./start --port 18768` and open [port 18768](http://127.0.0.1:18768/). Set the `OPENSCAD` environment variable if you use a custom OpenSCAD executable.

## Configure and export

1. Switch **Show FM-1** on to see the case fitted to the device or off to inspect the cutouts and interior. Drag to rotate the model, or use **Top view** and **Bottom view**.
2. Adjust wall and faceplate thickness, control clearance, and grip under **Fit**. The cutouts and device preview use the same [measurement profile](profile.json). Save a JSON variant to reuse your settings.
3. Select **Full case** or **Fit sample**, then click **Download ZIP**. The archive includes one STL, one standard 3MF, the configured OpenSCAD source (`case.scad`), the measurement profile, and the variant.

### Command-line exports

Generate a ZIP from the Compose image and save it to the host (`output/`):

```sh
mkdir -p output
docker compose run --rm --user "$(id -u):$(id -g)" -v "$PWD/output:/output" \
  case180 ./start --export /output/case.zip
```

With a native installation, run:

```sh
./start --samples --export fit-sample.zip
./start --export case.zip
./start --config variant.json --export custom-case.zip
```

## Check the fit

This is a prototype. Start with the fit sample before printing the full case. The sample includes the faceplate and cutouts plus 6.5 mm of side wall with the grip ribs. Check that it seats from above and that the keys, buttons, and knobs move freely. Check your cable plugs against the rear opening on the full model.

The default dimensions are based on a **161.5 × 96.5 × 18.7 mm** FM-1 body, measured without knobs or feet. The full case measures **166.8 × 101.8 × 19.9 mm**, with a **1.2 mm** faceplate. The export places the outside of the faceplate on the build plate. Lower the grip rib projection or increase the clearance per side for a looser fit.

## Credits

FM-1 Case 180 is an independent project by **ekiM**, based on [FM-1 Case 360 by ekiM](https://github.com/ekim-pl/fm1-case360). M-VAVE and FM-1 are names of their respective owner.

You may share project and model files or give away prints for free with credit. Selling files or prints, including through paid bundles or print-on-demand services, is prohibited under the [Case 180 license](LICENSE).
