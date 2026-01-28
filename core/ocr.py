import pytesseract
from PIL import Image
import cv2
import numpy as np

def extract_text_from_image(image_path):
    """Extract text from image using OCR"""
    try:
        # Load image
        image = cv2.imread(image_path)
        
        # Preprocess image for better OCR
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply denoising
        denoised = cv2.fastNlMeansDenoising(gray)
        
        # Apply threshold to get better contrast
        _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Convert back to PIL Image for pytesseract
        pil_image = Image.fromarray(thresh)
        
        # Extract text using pytesseract
        text = pytesseract.image_to_string(pil_image, config='--psm 6')
        
        return text.strip()
        
    except Exception as e:
        print(f"Error extracting text from image: {e}")
        return ""

def is_image_file(filename):
    """Check if file is an image"""
    image_extensions = {'.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.webp', '.gif'}
    return any(filename.lower().endswith(ext) for ext in image_extensions)