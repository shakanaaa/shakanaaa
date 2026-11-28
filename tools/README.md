# Panel generator

Every panel in `assets/` is generated here, with text converted to outlines so the fonts look the same on any device.

```bash
cd tools
npm install
pip install fonttools
python3 build.py ../assets
```

- Colors and layout live in `lib.py` (palette constants) and `build.py` (one function per panel, each with a desktop and a mobile version).
- Latin text uses Archivo. Japanese text needs Noto Sans CJK Bold at `/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc`; change the path in `lib.py` if yours differs.

## Hero artwork

The hero's wordmark is tall RIZKI letters (`tools/blob.py`, `tall_path`) filled with the character from `tools/art/`. The same picture is drawn twice in `hero()`: clipped to the letters, and again in front for the face (a soft round piece, collar included), the hair and both hands (not the rest of the clothes), so they cross the gaps between letters.

`tools/matte.py` prepares both layers. The background-removed PNG (`wallhaven-ml2j69-nobg.png`) lost thin hair strands, so the transparency is rebuilt from the original (`wallhaven-ml2j69.jpg`, flat grey backdrop). The cyan web is removed. The regions that pop out (head, pointing hand, raised hand) are the polygons in `build()`, in the coordinates of the 2952 x 1352 picture.

To change what pops out, edit those polygons. `dx` in `hero()` moves the figure sideways, now set so the face sits over the Z. A different picture needs a flat light backdrop and new polygons.

Needs `pip install -r requirements.txt` (fontTools, Pillow, NumPy, OpenCV).
