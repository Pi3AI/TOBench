import os
import sys
from PIL import Image, ImageDraw

# Allow importing from the same folder
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from server import overlay_image_on_photo


def create_base_image(path: str) -> None:
    img = Image.new('RGB', (800, 600), color='white')
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, 790, 590], outline='black', width=4)
    d.text((310, 280), "Base Image", fill='black')
    img.save(path)


def create_overlay_image(path: str) -> None:
    # Transparent PNG with red circle and label
    ov = Image.new('RGBA', (200, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.ellipse([10, 10, 110, 110], fill=(255, 0, 0, 180))
    d.text((120, 45), "Overlay", fill=(255, 255, 255, 255))
    ov.save(path)


def main():
    base_path = "test_base_overlay.jpg"
    overlay_path = "test_overlay.png"
    output_path = "test_overlay_output.jpg"

    create_base_image(base_path)
    create_overlay_image(overlay_path)

    try:
        msg = overlay_image_on_photo(
            base_image_path=base_path,
            overlay_image_path=overlay_path,
            ymin=100,  # 10%
            xmin=100,  # 10%
            scale=0.6,
            output_path=output_path,
        )
        print(msg)
        if os.path.exists(output_path):
            with Image.open(output_path) as out:
                print("Output size:", out.size)
        else:
            print("Output file missing:", output_path)
    except Exception as e:
        print("Error:", e)
    finally:
        if os.path.exists(base_path):
            os.remove(base_path)
        if os.path.exists(overlay_path):
            os.remove(overlay_path)
        # Keep output for inspection


if __name__ == "__main__":
    main()
