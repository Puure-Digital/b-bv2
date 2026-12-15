"""python seo/blog/add_photos.py <job-name> <photo> [photo ...]
Makes the web sizes the site uses (images/opt/<job-name>-N-640/1024/1440.webp) and strips location data. Never enlarges or retouches a photo."""
import sys, pathlib
from PIL import Image, ImageOps
try:
    import pillow_heif; pillow_heif.register_heif_opener()
except ImportError: pass
out = pathlib.Path(__file__).resolve().parents[2] / "images/opt"
for i, f in enumerate(sys.argv[2:], 1):
    im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
    for w in [w for w in (640, 1024, 1440) if w < im.width] + ([im.width] if im.width < 1440 else []):
        im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(out / f"{sys.argv[1]}-{i}-{w}.webp", quality=82)
    print(f"{sys.argv[1]}-{i}", im.size, "from", f)
