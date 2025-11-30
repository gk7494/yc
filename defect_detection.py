"""
Defect detection module using simple computer vision heuristics.
Detects cracks and corrosion without requiring ML models.
"""

import cv2
import numpy as np
from typing import Dict


def detect_cracks(edges_image, gray_image):
    """
    Detect cracks using HoughLinesP on edge-detected image.
    
    Cracks typically appear as long, straight or slightly curved lines.
    We use probabilistic Hough line transform to detect line segments.
    
    Args:
        edges_image: Canny edge detection result
        gray_image: Grayscale image for context
    
    Returns:
        float: Crack likelihood score (0.0 to 1.0)
    """
    # Use HoughLinesP to detect line segments
    lines = cv2.HoughLinesP(
        edges_image,
        rho=1,
        theta=np.pi/180,
        threshold=50,
        minLineLength=30,
        maxLineGap=10
    )
    
    if lines is None:
        return 0.0
    
    # Calculate total line length
    total_length = 0
    for line in lines:
        x1, y1, x2, y2 = line[0]
        length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        total_length += length
    
    # Normalize by image size (ratio of line length to image size)
    image_area = gray_image.shape[0] * gray_image.shape[1]
    line_density = total_length / image_area if image_area > 0 else 0
    
    # Map to 0-1 range
    # Higher line density = higher crack likelihood
    # Scale so that 0.001 (0.1% of image) maps to ~0.5
    likelihood = min(1.0, line_density * 500)
    
    return likelihood


def detect_corrosion(original_image):
    """
    Detect corrosion by looking for brown/orange color ranges in HSV space.
    
    Corrosion typically appears as brown, orange, or reddish-brown discoloration.
    We convert to HSV and look for colors in the brown/orange/rust range.
    
    Args:
        original_image: Original BGR image
    
    Returns:
        float: Corrosion likelihood score (0.0 to 1.0)
    """
    # Convert BGR to HSV
    hsv = cv2.cvtColor(original_image, cv2.COLOR_BGR2HSV)
    
    # Define color ranges for corrosion (brown/orange/rust colors)
    # Brown/Orange in HSV: H ~10-25, S ~50-255, V ~50-255
    lower_brown1 = np.array([10, 50, 50])
    upper_brown1 = np.array([25, 255, 255])
    
    # Also check for darker browns (lower saturation)
    lower_brown2 = np.array([5, 30, 30])
    upper_brown2 = np.array([30, 150, 200])
    
    # Create masks for brown/orange regions
    mask1 = cv2.inRange(hsv, lower_brown1, upper_brown1)
    mask2 = cv2.inRange(hsv, lower_brown2, upper_brown2)
    
    # Combine masks
    corrosion_mask = cv2.bitwise_or(mask1, mask2)
    
    # Calculate ratio of image that matches corrosion colors
    total_pixels = original_image.shape[0] * original_image.shape[1]
    corrosion_pixels = cv2.countNonZero(corrosion_mask)
    corrosion_ratio = corrosion_pixels / total_pixels if total_pixels > 0 else 0
    
    # Map to 0-1 range
    # If more than 5% of image is brown/orange, consider it significant
    likelihood = min(1.0, corrosion_ratio * 20)
    
    return likelihood


def determine_severity(crack_likelihood, corrosion_likelihood):
    """
    Determine overall severity based on crack and corrosion likelihoods.
    
    Args:
        crack_likelihood: Crack detection score (0.0 to 1.0)
        corrosion_likelihood: Corrosion detection score (0.0 to 1.0)
    
    Returns:
        tuple: (severity_string, notes_string)
    """
    # Determine severity based on thresholds
    if crack_likelihood > 0.7 or corrosion_likelihood > 0.7:
        severity = "Critical"
        notes = f"Significant defects detected. Cracks: {crack_likelihood:.2f}, Corrosion: {corrosion_likelihood:.2f}. Immediate inspection recommended."
    elif crack_likelihood > 0.3 or corrosion_likelihood > 0.3:
        severity = "Needs Attention"
        notes = f"Minor defects detected. Cracks: {crack_likelihood:.2f}, Corrosion: {corrosion_likelihood:.2f}. Recommend follow-up inspection."
    else:
        severity = "OK"
        notes = f"No significant defects detected. Cracks: {crack_likelihood:.2f}, Corrosion: {corrosion_likelihood:.2f}."
    
    return severity, notes


def detect_defects(processed_images, original_image):
    """
    Main defect detection function.
    
    Args:
        processed_images: Dict from preprocess_for_defect_detection containing:
            - 'gray': Grayscale image
            - 'edges': Canny edge detection result
            - 'original': Original BGR image
        original_image: Original BGR image (for consistency)
    
    Returns:
        dict: Contains:
            - 'crack_likelihood': float (0.0 to 1.0)
            - 'corrosion_likelihood': float (0.0 to 1.0)
            - 'severity': str ("OK", "Needs Attention", or "Critical")
            - 'notes': str (description of findings)
    """
    edges = processed_images['edges']
    gray = processed_images['gray']
    
    # Detect cracks
    crack_likelihood = detect_cracks(edges, gray)
    
    # Detect corrosion
    corrosion_likelihood = detect_corrosion(original_image)
    
    # Determine severity
    severity, notes = determine_severity(crack_likelihood, corrosion_likelihood)
    
    return {
        'crack_likelihood': round(crack_likelihood, 3),
        'corrosion_likelihood': round(corrosion_likelihood, 3),
        'severity': severity,
        'notes': notes
    }
