"""
Image processing utilities for loading and preprocessing images.
"""

import cv2
import numpy as np
from typing import Union, Optional


def load_image_from_bytes(file_bytes: bytes) -> Optional[np.ndarray]:
    """
    Load an image from bytes (e.g., from Streamlit file upload).
    
    Args:
        file_bytes: Image file as bytes
    
    Returns:
        numpy.ndarray: Loaded image in BGR format, or None if loading fails
    """
    try:
        nparr = np.frombuffer(file_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        return image
    except Exception as e:
        print(f"Error loading image from bytes: {str(e)}")
        return None


def load_image_from_path(path: str) -> Optional[np.ndarray]:
    """
    Load an image from a file path.
    
    Args:
        path: Path to the image file
    
    Returns:
        numpy.ndarray: Loaded image in BGR format, or None if loading fails
    """
    try:
        image = cv2.imread(path)
        if image is None:
            print(f"Warning: Could not load image from {path}")
            return None
        return image
    except Exception as e:
        print(f"Error loading image from {path}: {str(e)}")
        return None


def preprocess_for_ocr(image: np.ndarray, method: str = 'auto') -> np.ndarray:
    """
    Preprocess image to improve OCR accuracy.
    Uses multiple techniques optimized for nameplates and clear text.
    
    Steps:
    1. Convert to grayscale
    2. Resize if needed (larger = better OCR)
    3. Denoise
    4. Enhance contrast
    5. Apply thresholding
    
    Args:
        image: Input image in BGR format (numpy.ndarray)
    
    Returns:
        numpy.ndarray: Preprocessed grayscale image optimized for OCR
    """
    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Resize if image is small (larger images = better OCR accuracy)
    height, width = gray.shape
    min_dimension = min(height, width)
    if min_dimension < 500:
        scale = 500 / min_dimension
        new_width = int(width * scale)
        new_height = int(height * scale)
        gray = cv2.resize(gray, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
    
    # Denoise using Non-local Means (better than Gaussian blur for text)
    try:
        denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
    except:
        # Fallback to Gaussian blur if NLM not available
        denoised = cv2.GaussianBlur(gray, (3, 3), 0)
    
    # Apply CLAHE for better contrast (especially for nameplates)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(denoised)
    
    # Try multiple thresholding methods and pick the best for numeric accuracy
    # Method 1: Adaptive threshold (good for varying lighting)
    thresh1 = cv2.adaptiveThreshold(
        enhanced,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11,
        2
    )
    
    # Method 2: Otsu's threshold (good for clear nameplates, better for numbers)
    _, thresh2 = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Method 3: Sharper threshold for better number recognition
    # Use a slightly higher threshold to avoid noise
    _, thresh3 = cv2.threshold(enhanced, 127, 255, cv2.THRESH_BINARY)
    
    # Method 4: Morphological operations to enhance text (especially numbers)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    thresh4 = cv2.morphologyEx(thresh2, cv2.MORPH_CLOSE, kernel)
    thresh4 = cv2.morphologyEx(thresh4, cv2.MORPH_OPEN, kernel)
    
    # Use Otsu's with morphology (best for numeric serial numbers on nameplates)
    if method == 'auto':
        return thresh4
    elif method == 'otsu':
        return thresh2
    elif method == 'adaptive':
        return thresh1
    else:
        return thresh4


def preprocess_for_defect_detection(image: np.ndarray) -> dict:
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
            - 'edges': Canny edge detection result
            - 'original': Original BGR image (for color-based detection)
    """
    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    
    # Apply Canny edge detection for crack detection
    edges = cv2.Canny(blurred, 50, 150)
    
    return {
        'edges': edges,
        'original': image  # Keep original for color-based corrosion detection
    }

