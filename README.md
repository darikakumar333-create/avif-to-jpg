# AVIF to JPG for Watch Photos

A Windows batch converter for **AVIF, PNG, and JPEG XL** watch photos. It saves each shot as a **1200 × 1500 px JPG**. Processing stays on your computer, and the source files stay intact.

<img width="902" height="744" alt="image" src="https://github.com/user-attachments/assets/aa43663c-275a-4e4c-a0b5-e88f591d8486" />



## Keep the buckle or fill the frame?

A straight-on dial shot and a full-length strap photo rarely need the same crop. Run them in separate batches to give each one the framing it needs.

| Photo | Framing option | What to check |
| --- | --- | --- |
| Dial, hands, or movement detail | **Center crop** (left) | Check that the crown, bezel, and outer minute track still fit. |
| Entire watch, bracelet, or clasp | **Fit with white margins** (right) | Make sure you can see the buckle and both ends of the strap. |

For a horizontal **1536 × 1024** watch photo, a center crop keeps about **53% of the original width**. With white margins, the full image measures **1200 × 800** and has **350 pixels of white space** above and below. Both options produce a 4:5 JPG.

## Convert a batch

1. Use the first toolbar button to select photos or the second to add a folder. The app skips subfolders.
2. Below the file list, select the left option for a center crop or the right option to keep the entire photo.
3. Start with **JPG quality 95**. Choose an output folder or keep the default.
4. Click the blue button at the bottom left to start the batch. When it finishes, use the button at the bottom right to open the output folder. Check the dial lettering at 100% zoom.

By default, the app writes to `JPG_1200x1500` beside your first input. Converting `field-watch.avif` twice produces `field-watch_1200x1500.jpg` and `field-watch_1200x1500_1.jpg`.

## Run from source

Open PowerShell in the project folder. Run these commands with Python 3.12 installed.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## What changes on export

- Both modes preserve proportions. Small photos are enlarged, so start with a sharp original.
- Transparent areas turn white. The converter applies EXIF orientation and converts supported embedded ICC profiles to sRGB. Original metadata is omitted.
- Animated AVIF and PNG files use the first frame. JPEG XL support covers still images.
- If a file fails, the batch continues. Double-click the failed row to see the error.

For a collection archive, keep the original files alongside the exported set. They preserve the framing and camera metadata you may want later.

Demo : www.kkjzg.com <a href="https://www.kkjzg.com/">copy watches</a>
