import os
import shutil
import tempfile
import subprocess
import sys
from pdf2image import convert_from_path
from PIL import Image, ImageChops
import openpyxl
from openpyxl.utils import get_column_letter

def trim_whitespace(img):
    """
    Trim white borders from the image.
    """
    bg = Image.new(img.mode, img.size, img.getpixel((0,0)))
    diff = ImageChops.difference(img, bg)
    diff = ImageChops.add(diff, diff, 2.0, -100)
    bbox = diff.getbbox()
    if bbox:
        return img.crop(bbox)
    return img

def preprocess_excel(file_path):
    """
    Uses openpyxl to:
    1. Clear print areas (so all content is included).
    2. Explicitly set print area to the full dimension.
    3. Set page setup to Landscape and Fit to Page.
    4. Minimize margins.
    Returns path to temporary modified file and a boolean indicating if it's a temp file.
    """    
    # Create a temp copy to avoid modifying original
    fd, temp_path = tempfile.mkstemp(suffix=".xlsx")
    os.close(fd)
    shutil.copy2(file_path, temp_path)
    
    try:
        wb = openpyxl.load_workbook(temp_path)
        
        for sheet in wb.worksheets:
            # Clear existing print area
            sheet.print_area = None
            
            # Calculate the dimension of the sheet
            # If dimensions are not calculated, we calculate them manually
            max_row = sheet.max_row
            max_col = sheet.max_column
            
            # Construct print area string (e.g., "A1:G10") to explicitly include everything
            if max_row > 0 and max_col > 0:
                last_col_letter = get_column_letter(max_col)
                print_area = f"A1:{last_col_letter}{max_row}"
                sheet.print_area = print_area
            
            # Set to Landscape to provide more width
            sheet.page_setup.orientation = sheet.ORIENTATION_LANDSCAPE
            
            # Setup fit to page (hints for LibreOffice)
            sheet.page_setup.fitToPage = True
            sheet.page_setup.fitToWidth = 1
            sheet.page_setup.fitToHeight = 0 # 0 means auto/unspecified
            
            # Set margins to minimum to avoid truncation
            sheet.page_margins.left = 0
            sheet.page_margins.right = 0
            sheet.page_margins.top = 0    
            sheet.page_margins.bottom = 0
            sheet.page_margins.header = 0
            sheet.page_margins.footer = 0
            
        wb.save(temp_path)
        wb.close()
        return temp_path, True
    except Exception as e:
        print(f"Error during preprocessing: {e}")
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return file_path, False

def create_save_img(file_path, sheetname, img_name):
    """
    使用 LibreOffice 将 Excel 内容转换为图片 (Linux/Headless 兼容)
    1. 使用 openpyxl 预处理：清除打印区域、设置打印区域为全表、横向、适应页面、最小边距
    2. 使用 LibreOffice 强制单页导出 PDF
    3. 转为图片并裁剪空白
    """
    
    abs_file_path = os.path.abspath(file_path)
    if not os.path.exists(abs_file_path):
        print(f"Error: Input file not found: {abs_file_path}")
        return

    # Preprocess: Clear print areas and adjust page setup
    processed_path, is_temp = preprocess_excel(abs_file_path)
    
    output_dir = tempfile.mkdtemp()
    
    # LibreOffice usually outputs [filename].pdf in the output dir
    base_name = os.path.splitext(os.path.basename(processed_path))[0]
    pdf_path = os.path.join(output_dir, f"{base_name}.pdf")

    try:
        # 1. LibreOffice Convert
        # Force SinglePageSheets to fit content on one page
        cmd = [
            "libreoffice",
            "--headless",
            "--convert-to",
            'pdf:calc_pdf_Export:{"SinglePageSheets":{"type":"boolean","value":"true"}}',
            "--outdir",
            output_dir,
            processed_path
        ]
        
        print(f"Executing: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"LibreOffice conversion failed. Return code: {result.returncode}")
            print(f"Stderr: {result.stderr}")
            return
        
        # Locate the PDF
        if not os.path.exists(pdf_path):
            # Fallback search
            files = [f for f in os.listdir(output_dir) if f.endswith(".pdf")]
            if files:
                pdf_path = os.path.join(output_dir, files[0])
            else:
                print("PDF file was not generated.")
                return

        # 2. Convert PDF to Image
        # Use high DPI (e.g. 300) to ensure text is legible
        images = convert_from_path(pdf_path, dpi=100)
        
        if images:
            # Take the first page
            img = images[0]
            
            # 3. Trim whitespace
            img = trim_whitespace(img)

            img.save(img_name)
            print(f"Image saved to {img_name}")
        else:
            print("No images extracted from PDF")

    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Cleanup
        if os.path.exists(output_dir):
            shutil.rmtree(output_dir)
        if is_temp and os.path.exists(processed_path):
            os.remove(processed_path)

if __name__ == "__main__":
    # 示例用法
    test_excel = "./Norma_Mortenson.xlsx"
    output_image = "./output.png"
    
    if os.path.exists(test_excel):
        create_save_img(test_excel, "Sheet1", output_image)
    else:
        print(f"Test file {test_excel} not found.")
