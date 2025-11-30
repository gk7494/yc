"""
Image processing utilities for loading and preprocessing images.
"""

import cv2
import numpy as np
from PIL import Image
import io


def load_image_from_bytes(file_bytes):
    """
    Load an image from bytes (e.g., from Streamlit file upload).
    
    Args:
        file_bytes: Image file as bytes
    
    Returns:
        numpy.ndarray: Loaded image in BGR format, or None if loading fails
    """
    try:
        # Convert bytes to numpy array
        nparr = np.frombuffer(file_bytes, np.uint8)
        # Decode image
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            return None
        
        return image
    except Exception as e:
        print(f"Error loading image from bytes: {str(e)}")
        return None


def preprocess_for_ocr(image):
    """
    Preprocess image to improve OCR accuracy.
    
    Steps:
    1. Convert to grayscale
    2. Apply Gaussian blur to reduce noise
    3. Apply adaptive thresholding for better text contrast
    
    Args:
        image: Input image in BGR format (numpy.ndarray)
    
    Returns:
        numpy.ndarray: Preprocessed grayscale image optimized for OCR
    """
    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    
    # Apply adaptive thresholding for better text contrast
    # This helps with varying lighting conditions
    thresh = cv2.adaptiveThreshold(
        blurred,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11,
        2
    )
    
    return thresh


def preprocess_for_defect_detection(image):
    """
    Preprocess image for defect detection (cracks and corrosion).
    
    Steps:
    1. Convert to grayscale
    2. Apply Gaussian blur
    3. Apply Canny edge detection for crack detection
    
    Args:
        image: Input image in BGR format (numpy.ndarray)
    
    Returns:
        dict: Contains processed images for different defect detection methods
            - 'gray': Grayscale image
            - 'edges': Canny edge detection result
            - 'original': Original BGR image (for color-based detection)
    """
    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    
    # Apply Canny edge detection for crack detection
    # Lower threshold: 50, Upper threshold: 150
    edges = cv2.Canny(blurred, 50, 150)
    
    return {
        'gray': gray,
        'edges': edges,
        'original': image  # Keep original for color-based corrosion detection
    }
