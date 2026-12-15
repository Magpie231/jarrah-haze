# Wave 1 offline build

Run from the repository root with Python 3.12 (also resolves on 3.11), a C compiler, pkg-config, Cairo development headers and a Blender build with Cycles and Freestyle. The production run used Debian Blender 5.2.3 and ONNX Runtime on CPU. Debian's Blender extension manager also needs python3-cattrs.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r scripts/requirements.txt
scripts/build_all.py --synthetic-test
python3 scripts/build_all.py --jobs 2
```

The first build downloads [Depth Anything V2 Small (ONNX)](https://huggingface.co/onnx-community/depth-anything-v2-small/tree/4472b7362082ad9968fee890ca0f1e5aca36b93d) and [Hosek–Wilkie RGB coefficients](https://github.com/mmp/pbrt-v3/blob/master/src/ext/ArHosekSkyModelData_RGB.h) into the ignored `models/` directory. SHA-256 checks run before use. The [sky dataset license](HOSEK-WILKIE-LICENSE.txt) accompanies the build. The sky calculation uses the model's RGB fit at turbidity 3, ground albedo 0.2 and equinox, with colour-science blackbody chromaticity for direct light. Twilight and night colours are artistic grades outside the daylight model.

Synthetic mode works in a temporary directory. It runs real depth inference on a generated inked plate with an enclosed black patch, checks a known 8 px translation and exercises the independent production stages. The normal build verifies the locked master, processes all eight core plates and warns about missing Wave 2 inputs. Use `--stage plates|tams|glass|solar|motion|fluid|qa|manifest` to rerun one stage. Run plates before motion and QA. Regenerate the manifest after any partial build. The standalone Blender command uses the repository virtual environment unless JH_PYTHON points to another interpreter.

## Consumer notes

- Use [MANIFEST.json](../assets/processed/MANIFEST.json) for paths relative to assets/processed and SHA-256 hashes. Normal maps are RGB with positive Y up. Flow and cone travel use positive Y down.
- Flow and curl are stored as 16-bit RGB PNGs because PNG lacks an RG colour type. Read R and G as data and ignore B. Decode signed values with (sample − 32768) / 32767. Multiply flow by the shared max_disp_px in motion/flow_meta.json.
- Glass textures cover the contract's bong rectangle. The ink plate is black on white. Invert it for coverage. Bubble sprites are straight RGBA. The glass albedo is premultiplied. Bubble and canopy atlases are row-major. Wrap UV within each tile and cycle frames using the adjacent metadata.
- Treat packed channels as linear data. The speaker selector and fourth hatch level occupy alpha channels and must survive loading without automatic premultiplication.

## Verification

Run `python scripts/build_all.py --stage glass` after the plate build to refresh the [400% glass comparison](../docs/qa/bong_polish_compare.png). It pairs the key art with the Freestyle pass, a daylight composite over the table and couch, and three solid backdrops. The build checks the glass edge against the nearest fully covered pigment and tests compositing at full, half and quarter resolution. The contact shadow is part of the premultiplied albedo only. Use the water and chamber masks directly to preserve the projected meniscus.

The [geometry report](../assets/processed/plates/geometry_qa.json) records peak depth-gradient residual at opaque ink pixels against a Gaussian neighbourhood (sigma 2 px). A residual of 0.025 or higher fails the build. The contact sheets in [docs/qa](../docs/qa/) show selected edges at 1× and 4×. All partially covered pixels between 5% and 95% opacity are compared against a nearest-opaque-colour composite on each backdrop, with one code value allowed for rounding.

```sh
python tools/qa_contact_sheets.py
python tools/qa_wf_audit.py --help
python tools/qa_wf_audit.py --self-test
```

For the separate live audit, keep the scene still except for the test pulses and wisps. Use a lossless 4K idle baseline PNG with the overlay off and a text region excluding the caret. Supply a JSON array of known Audacious bass onset times in milliseconds relative to the first frame, synchronized to the recording. Include a quiet interval between pulses. The audit reads both locked speaker regions unless overridden. It rejects a changed text pixel, a missing response or a delay over 25 ms.

```sh
python tools/qa_wf_audit.py --capture captures/test.mkv --reference captures/idle.png \
  --text-roi 600,400,500,160 --beats captures/onsets.json
```

Add `--record 5` to capture five seconds of DP-1 to a new file on a compositor supporting wf-recorder. No desktop recording occurs during the build. Nominal 120 fps in the file alone cannot verify GPU timing or rule out duplicated frames.
