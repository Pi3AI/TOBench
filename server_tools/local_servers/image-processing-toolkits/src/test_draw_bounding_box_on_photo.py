import os
import sys
from PIL import Image, ImageDraw

# Allow importing from the same folder
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from server import draw_bounding_box_on_photo


def create_base_image(path: str) -> None:
    img = Image.new('RGB', (800, 600), color='white')
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, 790, 590], outline='black', width=4)
    d.text((290, 280), "Bounding Box Test", fill='black')
    img.save(path)


def main():
    base_path = "test_base_box.jpg"
    output_path = "test_box_output.jpg"

    create_base_image(base_path)

    try:
        msg = draw_bounding_box_on_photo(
            image_path=base_path,
            ymin=150,  # 15%
            xmin=200,  # 20%
            ymax=500,  # 50%
            xmax=700,  # 70%
            color="yellow",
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
        # Keep output for inspection


if __name__ == "__main__":
    main()
