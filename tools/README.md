# Rebuilding the pictures

Terminal pictures are real output from the scripts in `skills/`, run on the files in `examples/`. Run these from the repo root:

```bash
python3 tools/make_badges.py
sh tools/make_demos.sh
```

`assets/hero.png` is `tools/hero.html` captured at 1280 x 640 with a scale factor of 2. It uses the Rockwell font that ships with macOS:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars \
  --force-device-scale-factor=2 --window-size=1280,640 \
  --screenshot="$PWD/assets/hero.png" "file://$PWD/tools/hero.html"
```
