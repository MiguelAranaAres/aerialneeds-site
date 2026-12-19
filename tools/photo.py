"""Aerial Needs product photo standard: cut out product, place on grey studio background,
center at ~80% fill, 2048x2048 square, soft floor shadow. Usage: photo.py IN OUT [--fill 0.8]"""
import sys, numpy as np, cv2
from PIL import Image, ImageFilter
from rembg import remove, new_session
S = 2048
SESSION = None
def studio_bg():
    # grey seamless with a soft center light (#5c5c62 center -> #242428 edges), the storefront photo standard
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    d = (np.sqrt(((x - S/2) / (S*0.62))**2 + ((y - S*0.45) / (S*0.62))**2).clip(0, 1)) ** 1.2
    c0, c1 = np.array([92, 92, 98], np.float32), np.array([36, 36, 40], np.float32)
    img = (c0 * (1 - d[..., None]) + c1 * d[..., None])
    noise = np.random.default_rng(1).normal(0, 1.2, img.shape)  # avoid banding
    return Image.fromarray((img + noise).clip(0, 255).astype(np.uint8))
def white_bg_mask(im, tol=7):
    """Most supplier shots sit on white: remove only near-white pixels connected to the border,
    so white parts inside the product (trim, pads) survive. Returns alpha or None if bg isn't white."""
    a = np.array(im); h, w = a.shape[:2]
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    if (border.min(axis=1) > 235).mean() < 0.7: return None
    near = (a.min(axis=2) > 255 - tol).astype(np.uint8)
    n, lab = cv2.connectedComponents(near, connectivity=4)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(edge))
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    # soft 1-2 px edge so it doesn't look cut out with scissors
    return cv2.GaussianBlur(alpha, (0, 0), 0.8)
def process(src, dst, fill=0.8, keep_components=True):
    global SESSION
    im = Image.open(src).convert("RGB")
    a = white_bg_mask(im)
    if a is None:
        SESSION = SESSION or new_session("birefnet-general")
        a = np.array(remove(im, session=SESSION, only_mask=True))
    cut = im.copy(); cut.putalpha(Image.fromarray(a))
    if keep_components:  # drop small detached blobs (stray text, icons) under 3% of the largest
        n, lab, stats, _ = cv2.connectedComponentsWithStats((a > 128).astype(np.uint8), 8)
        if n > 2:
            big = stats[1:, cv2.CC_STAT_AREA].max()
            for i in range(1, n):
                if stats[i, cv2.CC_STAT_AREA] < 0.03 * big: a[lab == i] = 0
            cut.putalpha(Image.fromarray(a))
    # defringe: pull the edge in 1 px so no white halo shows on charcoal
    a = cv2.erode(a, np.ones((3, 3), np.uint8)); cut.putalpha(Image.fromarray(cv2.GaussianBlur(a, (0, 0), 0.8)))
    hit_top = (a[:3] > 128).mean() > 0.02  # body shots cropped at the top edge stay anchored to it
    bbox = Image.fromarray(a).point(lambda v: 255 if v > 20 else 0).getbbox()
    cut = cut.crop(bbox)
    k = fill * S / max(cut.size); cut = cut.resize((round(cut.width*k), round(cut.height*k)), Image.LANCZOS)
    if hit_top:
        k2 = S * 0.92 / cut.height
        if cut.width * k2 <= S * 0.9: cut = cut.resize((round(cut.width * k2), round(cut.height * k2)), Image.LANCZOS)
    bg = studio_bg(); ox = (S - cut.width)//2; oy = 0 if hit_top else (S - cut.height)//2
    # contact shadow: blurred, flattened alpha under the product
    sh = Image.new("L", (S, S), 0); al = cut.split()[-1].point(lambda v: int(v*0.55))
    sh.paste(al.resize((cut.width, max(1, cut.height//10))), (ox, oy + cut.height - cut.height//20))
    sh = sh.filter(ImageFilter.GaussianBlur(40))
    bg.paste(Image.new("RGB", (S, S), (6, 6, 7)), (0, 0), sh)
    bg.paste(cut, (ox, oy), cut)
    bg.save(dst, quality=90)
if __name__ == "__main__":
    process(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.8)
