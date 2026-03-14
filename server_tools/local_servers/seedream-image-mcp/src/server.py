from volcenginesdkarkruntime import Ark 
from volcenginesdkarkruntime.types.images.images import SequentialImageGenerationOptions
import os
from base import ToolResponse, setup_logger
import base64
from mcp.server.fastmcp import FastMCP
from configs.token_key_session import all_token_key_session

client = Ark(
    base_url=all_token_key_session["doubao_base_url"], 
    api_key=all_token_key_session["doubao_api_key"], 
)
MODEL = all_token_key_session["doubao_model"]

logger = setup_logger(__name__, "logs/mcp_tools", "image_gen.log")

mcp = FastMCP("Image_Generation_Server")
@mcp.tool()
def text2image_generate(prompt: str, image_save_path: str, image_aspect_ratio: str = "16:9")-> ToolResponse:
    """
    Generate an image from a text prompt.

    Args:
        prompt: Text description of the image to generate.
        image_save_path: File path to save the generated image.
        image_aspect_ratio: Aspect ratio (e.g., "16:9", "1:1"). Defaults to "16:9".

    Returns:
        ToolResponse with success status, output_path, and message/error.
    """
    w_ratio, h_ratio = map(int, image_aspect_ratio.split(":"))
    # Calculate dimensions while respecting max pixel limit (1,048,576 = 1024x1024)
    max_pixels = 1048576
    scale = (max_pixels / (w_ratio * h_ratio)) ** 0.5
    width = int(w_ratio * scale) // 64 * 64  # Round to nearest 64 for API compatibility
    height = int(h_ratio * scale) // 64 * 64
    try:
        imagesResponse = client.images.generate(
            model=MODEL,
            prompt=prompt,
            size=f"{width}x{height}",
            sequential_image_generation="disabled",
            response_format="b64_json",
            watermark=False
        )
        
        if not imagesResponse.data or len(imagesResponse.data) == 0:
            logger.error("API returned empty response data")
            return ToolResponse(
                success=False,
                error="API returned no image data"
            )
        
        img_item = imagesResponse.data[0]
        
        if not hasattr(img_item, 'b64_json') or not img_item.b64_json:
            logger.error("No b64_json data in response")
            return ToolResponse(
                success=False,
                error="Response does not contain base64 image data"
            )
        
        img_data = base64.b64decode(img_item.b64_json)
        os.makedirs(os.path.dirname(image_save_path), exist_ok=True)
        
        with open(image_save_path, "wb") as f:
            f.write(img_data)
        
        logger.info(f"Image saved to: {image_save_path}")
        
        return ToolResponse(
            success=True,
            output_path=image_save_path,
            message="Image generated successfully."
        )
    
    except base64.binascii.Error as e:
        logger.error(f"Base64 decode error: {e}")
        return ToolResponse(
            success=False,
            error=f"Failed to decode image data: {str(e)}"
        )
    
    except IOError as e:
        logger.error(f"File write error: {e}")
        return ToolResponse(
            success=False,
            error=f"Failed to save image: {str(e)}"
        )
    
    except Exception as e:
        logger.error(f"Image generation failed: {e}")
        return ToolResponse(
            success=False,
            error=f"Image generation failed: {str(e)}"
        )

@mcp.tool()
def image2image_generate(prompt: str, input_image_path: str, image_save_path: str, image_aspect_ratio: str = "16:9")-> ToolResponse:
    """
    Generate a new image based on a reference image and text prompt.

    Args:
        prompt: Text description for guiding the transformation.
        input_image_path: Path to the reference image.
        image_save_path: File path to save the generated image.
        image_aspect_ratio: Aspect ratio (e.g., "16:9", "1:1"). Defaults to "16:9".

    Returns:
        ToolResponse with success status, output_path, and message/error.
    """
    def encode_image_to_base64(image_path: str) -> str: 
        ext = os.path.splitext(image_path)[1].lower().lstrip('.')
        mime_map = {
            'jpg': 'jpeg',
            'jpeg': 'jpeg',
            'png': 'png',
            'gif': 'gif',
            'webp': 'webp',
            'bmp': 'bmp'
        }
        img_format = mime_map.get(ext, 'png')      
        with open(image_path, 'rb') as f:
            img_bytes = f.read()
        
        b64_str = base64.b64encode(img_bytes).decode('utf-8')     
        return f"data:image/{img_format};base64,{b64_str}"

    w_ratio, h_ratio = map(int, image_aspect_ratio.split(":"))
    # Calculate dimensions while respecting max pixel limit (16777216 = 4096x4096)
    max_pixels = 1048576
    scale = (max_pixels / (w_ratio * h_ratio)) ** 0.5
    width = int(w_ratio * scale) // 64 * 64  # Round to nearest 64 for API compatibility
    height = int(h_ratio * scale) // 64 * 64
    try:
        imagesResponse = client.images.generate(
            model=MODEL,
            prompt=prompt,
            image=encode_image_to_base64(input_image_path),
            size=f"{width}x{height}",
            sequential_image_generation="disabled",
            response_format="b64_json",
            watermark=False
        )
        
        if not imagesResponse.data or len(imagesResponse.data) == 0:
            logger.error("API returned empty response data")
            return ToolResponse(
                success=False,
                error="API returned no image data"
            )
        
        img_item = imagesResponse.data[0]
        
        if not hasattr(img_item, 'b64_json') or not img_item.b64_json:
            logger.error("No b64_json data in response")
            return ToolResponse(
                success=False,
                error="Response does not contain base64 image data"
            )
        
        img_data = base64.b64decode(img_item.b64_json)
        os.makedirs(os.path.dirname(image_save_path), exist_ok=True)
        
        with open(image_save_path, "wb") as f:
            f.write(img_data)
        
        logger.info(f"Image saved to: {image_save_path}")
        
        return ToolResponse(
            success=True,
            output_path=image_save_path,
            message="Image generated successfully."
        )
    
    except base64.binascii.Error as e:
        logger.error(f"Base64 decode error: {e}")
        return ToolResponse(
            success=False,
            error=f"Failed to decode image data: {str(e)}"
        )
    
    except IOError as e:
        logger.error(f"File write error: {e}")
        return ToolResponse(
            success=False,
            error=f"Failed to save image: {str(e)}"
        )
    
    except Exception as e:
        logger.error(f"Image generation failed: {e}")
        return ToolResponse(
            success=False,
            error=f"Image generation failed: {str(e)}"
        )

@mcp.tool()
def text2sequential_image_generate(prompt: str, image_save_path: str, image_save_prefix: str, image_aspect_ratio: str = "16:9")-> ToolResponse:
    """
    Generate a sequence of related images from a text prompt.

    Args:
        prompt: Text description for generating the image sequence.
        image_save_path: Directory path to save the generated images.
        image_save_prefix: Filename prefix for saved images (e.g., "scene" -> "scene_0.png").
        image_aspect_ratio: Aspect ratio (e.g., "16:9", "1:1"). Defaults to "16:9".

    Returns:
        ToolResponse with success status, output_paths list, and message/error.
    """
    w_ratio, h_ratio = map(int, image_aspect_ratio.split(":"))
    # Calculate dimensions while respecting max pixel limit (16777216 = 4096x4096)
    max_pixels = 1048576
    scale = (max_pixels / (w_ratio * h_ratio)) ** 0.5
    width = int(w_ratio * scale) // 64 * 64  # Round to nearest 64 for API compatibility
    height = int(h_ratio * scale) // 64 * 64
    try:
        imagesResponse = client.images.generate(
            model=MODEL,
            prompt=prompt,
            size=f"{width}x{height}",
            sequential_image_generation="auto",
            response_format="b64_json",
            watermark=False
        )
        
        if not imagesResponse.data or len(imagesResponse.data) == 0:
            logger.error("API returned empty response data")
            return ToolResponse(
                success=False,
                error="API returned no image data"
            )
        
        save_dir = os.path.dirname(image_save_path)
        if save_dir:
            os.makedirs(save_dir, exist_ok=True)
        
        saved_paths = []
        for i, img_item in enumerate(imagesResponse.data):
            if not hasattr(img_item, 'b64_json') or not img_item.b64_json:
                logger.warning(f"Image {i} has no b64_json data, skipping")
                continue
            
            img_data = base64.b64decode(img_item.b64_json)
            
            filename = f"{image_save_prefix}_{i+1}.png"
            full_path = os.path.join(image_save_path, filename)

            with open(full_path, "wb") as f:
                f.write(img_data)
            
            saved_paths.append(full_path)
            logger.info(f"Image {i+1} saved to: {image_save_path}")
        
        paths_str = "\n".join(saved_paths)
        return ToolResponse(
            success=True,
            output_path=saved_paths,  # 返回路径列表
            message=f"Successfully generated {len(saved_paths)} images:\n{paths_str}."
        )
    
    except Exception as e:
        logger.error(f"Sequential image generation failed: {e}")
        return ToolResponse(success=False, error=f"Image generation failed: {str(e)}")


@mcp.tool()
def image2sequential_image_generate(prompt: str, input_image_path: str, image_save_path:str, image_save_prefix: str, image_aspect_ratio: str = "16:9")-> ToolResponse:
    """
    Generates a new image based on a textual prompt.
    This tool is useful for creating visual content from scratch.

    Args:
        prompt (str): The text prompt to use for image generation.

    Returns:
        dict: A dictionary containing the success status, output image path, and a message.
              - 'success' (bool): True if the image was generated successfully, False otherwise.
              - 'output_image' (str, optional): The path to the generated image if successful.
              - 'message' (str, optional): A success message.
              - 'error' (str, optional): An error message if the generation failed.
    """
    def encode_image_to_base64(image_path: str) -> str: 
        ext = os.path.splitext(image_path)[1].lower().lstrip('.')
        mime_map = {
            'jpg': 'jpeg',
            'jpeg': 'jpeg',
            'png': 'png',
            'gif': 'gif',
            'webp': 'webp',
            'bmp': 'bmp'
        }
        img_format = mime_map.get(ext, 'png')      
        with open(image_path, 'rb') as f:
            img_bytes = f.read()
        
        b64_str = base64.b64encode(img_bytes).decode('utf-8')     
        return f"data:image/{img_format};base64,{b64_str}"

    w_ratio, h_ratio = map(int, image_aspect_ratio.split(":"))
    # Calculate dimensions while respecting max pixel limit (16777216 = 4096x4096)
    max_pixels = 1048576
    scale = (max_pixels / (w_ratio * h_ratio)) ** 0.5
    width = int(w_ratio * scale) // 64 * 64  # Round to nearest 64 for API compatibility
    height = int(h_ratio * scale) // 64 * 64
    try:
        imagesResponse = client.images.generate(
            model=MODEL,
            prompt=prompt,
            image=encode_image_to_base64(input_image_path),
            size=f"{width}x{height}",
            sequential_image_generation="auto",
            response_format="b64_json",
            watermark=False
        )
        
        if not imagesResponse.data or len(imagesResponse.data) == 0:
            logger.error("API returned empty response data")
            return ToolResponse(
                success=False,
                error="API returned no image data"
            )
        
        save_dir = os.path.dirname(image_save_path)
        if save_dir:
            os.makedirs(save_dir, exist_ok=True)
        
        saved_paths = []
        for i, img_item in enumerate(imagesResponse.data):
            if not hasattr(img_item, 'b64_json') or not img_item.b64_json:
                logger.warning(f"Image {i} has no b64_json data, skipping")
                continue
            
            img_data = base64.b64decode(img_item.b64_json)
            
            filename = f"{image_save_prefix}_{i+1}.png"
            full_path = os.path.join(image_save_path, filename)

            with open(full_path, "wb") as f:
                f.write(img_data)
            
            saved_paths.append(full_path)
            logger.info(f"Image {i+1} saved to: {image_save_path}")
        
        paths_str = "\n".join(saved_paths)
        return ToolResponse(
            success=True,
            output_path=saved_paths,  # 返回路径列表
            message=f"Successfully generated {len(saved_paths)} images:\n{paths_str}."
        )
    
    except Exception as e:
        logger.error(f"Sequential image generation failed: {e}")
        return ToolResponse(success=False, error=f"Image generation failed: {str(e)}")

if __name__ == "__main__":
    # prompt = "generate a sunny day with a couple, image aspect_ration is 21：9 "
    # save_path = "./test/demo_test.png"
    # # text2image_generate(prompt, save_path, image_aspect_ratio="4:3") 

    # input_image_path = "tasks/test/multi-turn-image-generation/initial_workspace/shirt_with_logo.png"
    # prompt = "erase the log on the shirt, add a carton dog on the pocket "
    # save_path = "./test/demo_shirt.png"
    # image2image_generate(prompt, input_image_path, save_path, image_aspect_ratio="4:3")

    # prompt = "generate two carton dogs pictures"
    # save_path = "./test/"
    # image_prefix = "dog"
    # text2sequential_image_generate(prompt, save_path, image_prefix, image_aspect_ratio="4:3") 

    # input_image_path = "tasks/test/multi-turn-image-generation/initial_workspace/shirt_with_logo.png"
    # prompt = "erase the log on the shirt, add a carton dog on the pocket, three different environments"
    # save_path = "./test/"
    # image_prefix = "shirt"
    # image2sequential_image_generate(prompt, input_image_path, save_path, image_prefix, image_aspect_ratio="4:3")

    mcp.run(transport="stdio")
