import os
import sys
from PIL import Image, ImageDraw

# Allow importing from the same folder
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from server import add_text_to_photo


def create_base_image(path: str) -> None:
    img = Image.new('RGB', (800, 600), color='white')
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, 790, 590], outline='black', width=4)
    d.text((320, 280), "Base", fill='black')
    img.save(path)


def main():
    base_path = "test_base_add_text.jpg"
    output_path = "test_add_text_output.jpg"

    create_base_image(base_path)

    try:
        msg = add_text_to_photo(
            file_path=base_path,
            watermark_text="Hello World",
            ymin=150,  # normalized 0-1000 -> 15% from top
            xmin=200,  # normalized 0-1000 -> 20% from left
            color="blue",
            font_size=48,
            opacity=0.7,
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
