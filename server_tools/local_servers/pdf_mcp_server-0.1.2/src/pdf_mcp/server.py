"""PDF MCP Server using FastMCP."""

from __future__ import annotations

import logging
from typing import Optional

from fastmcp import FastMCP

from .pdf_tools import (
    add_text_watermark,
    add_watermark,
    create_text_image_file,
    encrypt_pdf,
    merge_pdf,
    pdf_to_image,
    split_pdf,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP("PDF Operations")


@mcp.tool()
def merge_pdfs(
    input_paths: list[str],
    output_path: str,
    title: Optional[str] = None,
) -> str:
    """Merge multiple PDF files into a single PDF.

    Args:
        input_paths: List of input PDF file paths
        output_path: Output PDF file path
        title: Optional PDF title

    Returns:
        Detailed information about the merge result
    """

    try:
        result = merge_pdf(input_paths, output_path, title)
        files_info = "\n".join([
            f"  - {f.name}: {f.pages} pages, {f.formatted_size}"
            for f in result.files
        ])
        return (
            f"✅ PDF merge succeeded\n"
            f"Output file: {result.output_path}\n"
            f"Total pages: {result.total_pages}\n"
            f"Output size: {result.output_stats.formatted_size}\n"
            f"Merged files:\n{files_info}"
        )
    except Exception as e:
        logger.error(f"Failed to merge PDF: {e}")
        raise


@mcp.tool()
def split_pdf_file(
    input_path: str,
    output_dir: str,
    split_mode: str = "ranges",
    ranges: Optional[list[str]] = None,
    prefix: Optional[str] = None,
) -> str:
    """Split a PDF file into multiple separate PDF files. Supports two modes.

    Split modes:
    1. "pages" mode (one file per page):
       - By default, split all pages, generating one PDF per page
       - If ``ranges`` is specified, only split pages within the given ranges,
         still generating one PDF per page
       - Example: ``ranges=["1-5"]`` → 5 files (page1.pdf ... page5.pdf)
       - Example: ``ranges=["1-3", "7-10"]`` → 7 files (pages 1,2,3,7,8,9,10)

    2. "ranges" mode (merge by ranges):
       - ``ranges`` must be specified
       - Each range expression produces one PDF containing all pages in that range
       - Example: ``ranges=["1-5"]`` → 1 file (pages 1-5)
       - Example: ``ranges=["1-3", "7-10"]`` → 2 files (pages 1-3 and 7-10)

    Args:
        input_path: Input PDF file path
        output_dir: Output directory path
        split_mode: Split mode, one of:
            - "pages": one file per page
            - "ranges": merge by ranges (default)
        ranges: List of page ranges, for example:
            - ["1-5"]: pages 1 to 5
            - ["1", "3", "5"]: pages 1, 3, 5
            - ["1-3", "7-10"]: pages 1-3 and 7-10
            - None: only valid in "pages" mode, means split all pages
        prefix: Output file name prefix, defaults to the input file name

    Returns:
        Detailed information about the split result, including file list and total pages
    """
    
    try:
        result = split_pdf(input_path, output_dir, split_mode, ranges, prefix)
        items_info = "\n".join([
            f"  - {item.name}: {item.pages} pages, {item.formatted_size}"
            for item in result.items
        ])
        return (
            f"✅ PDF split succeeded\n"
            f"Output directory: {result.output_dir}\n"
            f"Number of generated files: {len(result.items)}\n"
            f"Original total pages: {result.total_pages}\n"
            f"Split files:\n{items_info}"
        )
    
    except Exception as e:
        logger.error(f"Failed to split PDF: {e}")
        raise
        


@mcp.tool()
def convert_pdf_to_images(
    input_path: str,
    output_dir: str,
    format: str = "jpeg",
    quality: int = 80,
    dpi: int = 150,
    pages: Optional[str] = None,
    prefix: Optional[str] = None,
) -> str:
    """Convert PDF pages to images.

    Args:
        input_path: Input PDF file path
        output_dir: Output directory path
        format: Image format, "jpeg" or "png"
        quality: JPEG quality (1-100)
        dpi: Image resolution
        pages: Page range, e.g. "1-3,5,7-10" or "all"
        prefix: Output file name prefix

    Returns:
        Detailed information about the conversion result
    """
    
    try:
        result = pdf_to_image(input_path, output_dir, format, quality, dpi, pages, prefix)
        total_size = sum(f.size for f in result.files)
        from .utils import format_file_size
        
        return (
            f"✅ PDF to image conversion succeeded\n"
            f"Output directory: {result.output_dir}\n"
            f"Format: {result.format.upper()}\n"
            f"DPI: {result.dpi}\n"
            f"Quality: {result.quality}\n"
            f"Converted pages: {len(result.page_numbers)}\n"
            f"Number of generated files: {len(result.files)}\n"
            f"Total size: {format_file_size(total_size)}"
        )
    
    except Exception as e:
        logger.error(f"Failed to convert PDF to images: {e}")
        raise


@mcp.tool()
def add_pdf_watermark(
    input_path: str,
    output_path: str,
    watermark_text: Optional[str] = None,
    watermark_image_path: Optional[str] = None,
    opacity: float = 0.5,
    font_size: int = 24,
    position: str = "center",
    rotation: float = 0.0,
    layout: str = "tile",
) -> str:
    """Add a watermark to a PDF.

    Args:
        input_path: Input PDF file path
        output_path: Output PDF file path
        watermark_text: Watermark text content
        watermark_image_path: Watermark image path
        opacity: Opacity (0.0-1.0)
        font_size: Text font size
        position: Position, one of "center", "top-left", "top-right", "bottom-left", "bottom-right"
        rotation: Rotation angle
        layout: Layout mode, one of "single" (single), "corners" (four corners), "tile" (tiled)

    Returns:
        Detailed information about the watermarking result
    """
    
    try:
        result = add_watermark(
            input_path,
            output_path,
            watermark_text,
            watermark_image_path,
            opacity,
            font_size,
            position,
            rotation,
            layout,
        )
        return (
            f"✅ Watermark added successfully\n"
            f"Output file: {result.output_path}\n"
            f"Page count: {result.page_count}\n"
            f"Watermark type: {result.watermark_type}\n"
            f"Watermark description: {result.watermark_description}"
        )
    
    except Exception as e:
        logger.error(f"Failed to add watermark: {e}")
        raise


@mcp.tool()
def add_text_watermark_direct(
    input_path: str,
    output_path: str,
    watermark_text: str,
    opacity: float = 0.1,
    font_size: int = 24,
    position: str = "center",
    color_r: float = 0.5,
    color_g: float = 0.5,
    color_b: float = 0.5,
    layout: str = "tile",
) -> str:
    """Add a text watermark directly on the PDF (text is selectable and copyable).

    Args:
        input_path: Input PDF file path
        output_path: Output PDF file path
        watermark_text: Watermark text content
        opacity: Opacity (0.0-1.0), implemented by adjusting color brightness; recommended 0.03-0.1
        font_size: Font size
        position: Position, one of "center", "top-left", "top-right", "bottom-left", "bottom-right"
        color_r: Red component (0.0-1.0)
        color_g: Green component (0.0-1.0)
        color_b: Blue component (0.0-1.0)
        layout: Layout mode, one of "single" (single), "corners" (four corners), "tile" (tiled)

    Returns:
        Detailed information about the text watermark result
    """

    
    try:
        result = add_text_watermark(
            input_path,
            output_path,
            watermark_text,
            opacity,
            font_size,
            position,
            0.0,
            (color_r, color_g, color_b),
            layout,
        )
        
        layout_tips = {
            "single": "single position",
            "corners": "four corners",
            "tile": "tiled across page",
        }.get(layout, "single position")
        
        return (
            f"✅ Text watermark added successfully\n"
            f"Output file: {result.output_path}\n"
            f"Page count: {result.page_count}\n"
            f"Watermark type: {result.watermark_type}\n"
            f"Watermark text: {result.watermark_text}\n"
            f"Layout: {layout_tips}\n"
            f"Note: Text is selectable and copyable"
        )
    
    except Exception as e:
        logger.error(f"Failed to add text watermark: {e}")
        raise e

@mcp.tool()
def encrypt_pdf_file(
    input_path: str,
    output_path: str,
    user_password: str,
    owner_password: Optional[str] = None,
    allow_printing: bool = False,
    allow_modifying: bool = False,
    allow_copying: bool = False,
    allow_annotating: bool = False,
    allow_filling_forms: bool = False,
    mode: str = "basic",
    dpi: int = 144,
    image_format: str = "png",
    quality: int = 85,
) -> str:
    """Encrypt a PDF file and set permissions.

    Args:
        input_path: Input PDF file path
        output_path: Output PDF file path
        user_password: User password (open password)
        owner_password: Owner password (permissions password)
        allow_printing: Allow printing
        allow_modifying: Allow modifying
        allow_copying: Allow copying
        allow_annotating: Allow annotations
        allow_filling_forms: Allow filling forms
        mode: Encryption mode, "basic" (standard) or "rasterize" (rasterize + encrypt)
        dpi: Rasterization DPI (only used in "rasterize" mode)
        image_format: Rasterization image format (only used in "rasterize" mode)
        quality: Rasterization quality (only used in "rasterize" mode)

    Returns:
        Detailed information about the encryption result
    """
    
    try:
        permissions = {
            "printing": allow_printing,
            "modifying": allow_modifying,
            "copying": allow_copying,
            "annotating": allow_annotating,
            "fillingForms": allow_filling_forms,
        }
        result = encrypt_pdf(
            input_path,
            output_path,
            user_password,
            owner_password,
            permissions,
            mode,
            dpi,
            image_format,
            quality,
        )
        perms_info = "\n".join([
            f"  - {k}: {'✓' if v else '✗'}"
            for k, v in result.permissions.items()
        ])
        return (
            f"✅ PDF encryption succeeded\n"
            f"Output file: {result.output_path}\n"
            f"Page count: {result.page_count}\n"
            f"Encryption mode: {result.mode}\n"
            f"Permissions:\n{perms_info}"
        )
    
    except Exception as e:
        logger.error(f"Failed to encrypt PDF: {e}")
        raise e


@mcp.tool()
def create_watermark_image(
    text: str,
    output_path: Optional[str] = None,
    font_size: int = 24,
    color: str = "#808080",
    background_color: str = "transparent",
) -> str:
    """Create a text watermark image.

    Args:
        text: Watermark text content
        output_path: Output image path (optional, defaults to current directory)
        font_size: Font size
        color: Text color (hex string or color name)
        background_color: Background color (hex, color name, or "transparent")

    Returns:
        Detailed information about the creation result
    """
    
    try:
        result = create_text_image_file(text, output_path, font_size, color, background_color)
        return (
            f"✅ Watermark image created successfully\n"
            f"Output file: {result.output_path}\n"
            f"Text: {result.text}\n"
            f"Size: {result.width}x{result.height}\n"
            f"Font size: {result.font_size}\n"
            f"File size: {result.file_stats.formatted_size}"
        )
    except Exception as e:
        raise e


def main():
    """Start the MCP server."""
    mcp.run()


if __name__ == "__main__":
    main()
