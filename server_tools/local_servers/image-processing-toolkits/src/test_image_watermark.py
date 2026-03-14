import os
import sys
from PIL import Image, ImageDraw
try:
    from server import add_image_watermark
except ImportError:
    # If running from different directory, adjust path
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from server import add_image_watermark

def create_test_resources():
    """Create a base image and a watermark image for testing."""
    # Base image: 800x600 white background with a border
    base_img = Image.new('RGB', (800, 600), color='white')
    draw = ImageDraw.Draw(base_img)
    draw.rectangle([10, 10, 790, 590], outline='black', width=5)
    draw.text((350, 280), "Base Image", fill='black')
    base_path = "test_base.jpg"
    base_img.save(base_path)
    print(f"Created base image: {base_path}")

    # Watermark image: 100x100 red circle with transparency
    watermark_img = Image.new('RGBA', (100, 100), (0, 0, 0, 0))
    draw = ImageDraw.Draw(watermark_img)
    draw.ellipse([0, 0, 100, 100], fill=(255, 0, 0, 180))
    draw.text((20, 40), "Watermark", fill='white')
    watermark_path = "test_watermark.png"
    watermark_img.save(watermark_path)
    print(f"Created watermark image: {watermark_path}")

    return base_path, watermark_path

def test_add_image_watermark():
    base_path, watermark_path = create_test_resources()
    output_path = "test_output_watermarked.jpg"

    print("\n--- Testing add_image_watermark ---")
    
    # Test parameters
    x_pos = 100
    y_pos = 100
    scale = 1.5
    opacity = 0.6
    
    print(f"Parameters: x={x_pos}, y={y_pos}, scale={scale}, opacity={opacity}")

    try:
        # Call the tool function
        result = add_image_watermark(
            file_path=base_path,
            watermark_path=watermark_path,
            x=x_pos,
            y=y_pos,
            scale=scale,
            opacity=opacity,
            output_path=output_path
        )
        
        print(f"Result: {result}")
        
        if os.path.exists(output_path):
            print(f"SUCCESS: Output file generated at {output_path}")
            
            # Optional: verification (not strict, just checking if it opens)
            with Image.open(output_path) as img:
                print(f"Output image size: {img.size}")
        else:
            print("FAILURE: Output file was not generated.")
            
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()

    finally:
        # Cleanup input files
        if os.path.exists(base_path):
            os.remove(base_path)
        if os.path.exists(watermark_path):
            os.remove(watermark_path)
        # We generally keep output_path for user inspection, or we can delete it.
        # os.remove(output_path) 

if __name__ == "__main__":
    test_add_image_watermark()
