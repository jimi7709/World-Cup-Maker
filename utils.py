import os
import socket
import uuid
import shutil
from pathlib import Path

from PIL import Image, ImageOps

UPLOAD_DIR = "uploads"
ASSETS_DIR = "assets"

def save_uploaded_file(uploaded_file):
    """
    Saves an uploaded file to the uploads directory with a unique name.
    Returns the relative path to the saved file.
    """
    if uploaded_file is None:
        return None
    
    # Create uploads directory if it doesn't exist
    if not os.path.exists(UPLOAD_DIR):
        os.makedirs(UPLOAD_DIR)

    # Generate unique filename
    file_ext = os.path.splitext(uploaded_file.name)[1]
    if not file_ext:
        file_ext = ".jpg" # Default fallback
        
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)

    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    return file_path

def get_image_path(image_path):
    """
    Returns the valid image path.
    If image_path is None or empty, returns the placeholder image path.
    """
    if not image_path or not os.path.exists(image_path):
        return os.path.join(ASSETS_DIR, "placeholder.png")
    return image_path

def get_resized_image(image_path, size=(600, 600)):
    """
    Opens an image, resizes/crops it to the specified size (default 600x600)
    maintaining aspect ratio (center crop), and returns the PIL Image object.
    """
    valid_path = get_image_path(image_path)
    try:
        img = Image.open(valid_path)
        # Handle RGBA -> RGB if necessary, or keep RGBA.
        # ImageOps.fit works fine with both usually, but converts to RGB if saving as JPEG.
        # We return object, so mode matter less but good to be safe.
        img = ImageOps.fit(img, size, method=Image.Resampling.LANCZOS)
        return img
    except Exception as e:
        print(f"Error resizing image {valid_path}: {e}")
        # Return placeholder if failed
        return Image.open(os.path.join(ASSETS_DIR, "placeholder.png"))

def generate_share_link(base_url, game_id):
    """
    Generates a share link for the result page.
    """
    # Simply appending query param
    return f"{base_url}?game_id={game_id}"

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # doesn't even have to be reachable
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP
