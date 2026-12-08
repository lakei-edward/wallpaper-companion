"""Export a finished wallpaper or preview with a 3840-pixel long edge."""

import argparse
from pathlib import Path

from PIL import Image, ImageOps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="Destination JPG or PNG")
    args = parser.parse_args()

    suffix = args.output.suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png"}:
        parser.error("output must end in .jpg, .jpeg, or .png")
    if args.output.resolve() == args.source.resolve():
        parser.error("source and output must be different files")

    with Image.open(args.source) as source:
        image = ImageOps.exif_transpose(source)
        if image.mode == "P":
            image = image.convert("RGBA" if "transparency" in image.info else "RGB")
        icc_profile = image.info.get("icc_profile")
        scale = 3840 / max(image.size)
        size = tuple(max(1, round(edge * scale)) for edge in image.size)
        if image.size != size:
            image = image.resize(size, Image.Resampling.LANCZOS)

        options = {"icc_profile": icc_profile} if icc_profile else {}
        if suffix in {".jpg", ".jpeg"}:
            if image.mode not in {"RGB", "L", "CMYK"}:
                if "A" in image.getbands():
                    parser.error("use PNG output to preserve transparency")
                image = image.convert("RGB")
            options.update(quality=95, subsampling=0)

        args.output.parent.mkdir(parents=True, exist_ok=True)
        image.save(args.output, **options)
    print(f"{args.output} ({size[0]} × {size[1]})")


if __name__ == "__main__":
    main()
