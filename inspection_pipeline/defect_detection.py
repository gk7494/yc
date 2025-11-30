"""
Defect detection module using proper computer vision methods.
"""

import cv2
import numpy as np
from typing import Dict, Any


def analyze_defects(edges: np.ndarray, original_image: np.ndarray) -> Dict[str, Any]:
    """
    Analyze defects in an image using proper CV methods.
    
    Args:
        edges: Canny edge detection result (from preprocess_for_defect_detection)
        original_image: Original BGR image (for color-based detection)
    
    Returns:
        dict: Contains:
            - 'crack_likelihood': float (0.0 to 1.0)
            - 'corrosion_likelihood': float (0.0 to 1.0)
            - 'severity': str ("OK", "Needs Attention", or "Critical")
            - 'notes': str (short explanation)
    """
    # Crack likelihood: proper line analysis
    crack_likelihood = detect_cracks_proper(edges, original_image)
    
    # Corrosion likelihood: proper color and texture analysis
    corrosion_likelihood = detect_corrosion_proper(original_image)
    
    # Determine severity
    if crack_likelihood > 0.7 or corrosion_likelihood > 0.7:
        severity = "Critical"
        notes = f"Critical defects detected. Crack likelihood: {crack_likelihood:.2f}, Corrosion likelihood: {corrosion_likelihood:.2f}. Immediate attention required."
    elif crack_likelihood > 0.3 or corrosion_likelihood > 0.3:
        severity = "Needs Attention"
        notes = f"Minor defects detected. Crack likelihood: {crack_likelihood:.2f}, Corrosion likelihood: {corrosion_likelihood:.2f}. Recommend follow-up inspection."
    else:
        severity = "OK"
        notes = f"No significant defects detected. Crack likelihood: {crack_likelihood:.2f}, Corrosion likelihood: {corrosion_likelihood:.2f}."
    
    return {
        'crack_likelihood': round(crack_likelihood, 3),
        'corrosion_likelihood': round(corrosion_likelihood, 3),
        'severity': severity,
        'notes': notes
    }


def detect_cracks_proper(edges: np.ndarray, original_image: np.ndarray) -> float:
    """
    Detect cracks using proper line detection and analysis.
    
    Method:
    1. Use HoughLinesP to detect line segments
    2. Analyze line connectivity and patterns
    3. Calculate crack density and distribution
    4. Use statistical analysis for scoring
    
    Args:
        edges: Canny edge detection result
        original_image: Original image for context
    
    Returns:
        float: Crack likelihood (0.0 to 1.0)
    """
    height, width = edges.shape
    image_area = height * width
    diagonal = np.sqrt(height**2 + width**2)
    
    # Detect line segments using HoughLinesP
    lines = cv2.HoughLinesP(
        edges,
        rho=1,
        theta=np.pi/180,
        threshold=max(30, int(min(width, height) * 0.02)),  # Adaptive threshold
        minLineLength=max(20, int(diagonal * 0.02)),
        maxLineGap=max(5, int(diagonal * 0.01))
    )
    
    if lines is None or len(lines) == 0:
        return 0.0
    
    # Analyze line characteristics
    line_lengths = []
    line_angles = []
    line_positions = []
    
    for line in lines:
        x1, y1, x2, y2 = line[0]
        length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
        
        line_lengths.append(length)
        line_angles.append(angle)
        line_positions.append(((x1 + x2) / 2, (y1 + y2) / 2))
    
    line_lengths = np.array(line_lengths)
    line_angles = np.array(line_angles)
    
    # Calculate metrics
    total_length = np.sum(line_lengths)
    avg_length = np.mean(line_lengths)
    max_length = np.max(line_lengths)
    num_lines = len(lines)
    
    # Normalize by image size
    length_density = total_length / diagonal
    line_count_density = num_lines / (image_area / 10000)  # Lines per 10k pixels
    
    # Analyze line clustering (cracks often form clusters)
    if len(line_positions) > 1:
        # Calculate average distance between lines
        distances = []
        for i in range(len(line_positions)):
            for j in range(i + 1, len(line_positions)):
                dist = np.sqrt((line_positions[i][0] - line_positions[j][0])**2 + 
                              (line_positions[i][1] - line_positions[j][1])**2)
                distances.append(dist)
        
        if distances:
            avg_distance = np.mean(distances)
            # Closer lines = more clustered = more likely to be cracks
            clustering_score = 1.0 / (1.0 + avg_distance / diagonal)
        else:
            clustering_score = 0.5
    else:
        clustering_score = 0.0
    
    # Analyze line orientation consistency (cracks often have similar orientations)
    if len(line_angles) > 1:
        # Convert angles to 0-180 range (ignore direction)
        normalized_angles = np.abs(line_angles) % 180
        # Calculate variance in orientations
        angle_variance = np.var(normalized_angles)
        # Lower variance = more consistent = more likely to be cracks
        orientation_score = 1.0 / (1.0 + angle_variance / 100.0)
    else:
        orientation_score = 0.5
    
    # Combine metrics with proper weighting
    length_score = min(1.0, length_density * 1.5)  # Scale density
    count_score = min(1.0, line_count_density * 0.05)  # Scale count
    max_length_score = min(1.0, max_length / diagonal * 2.0)  # Long lines are significant
    
    # Weighted combination
    base_score = (
        length_score * 0.4 +
        count_score * 0.2 +
        max_length_score * 0.2 +
        clustering_score * 0.1 +
        orientation_score * 0.1
    )
    
    # Apply sigmoid function for realistic distribution
    crack_likelihood = 1.0 / (1.0 + np.exp(-6.0 * (base_score - 0.4)))
    
    # Cap at 0.95 unless truly extreme
    return min(0.95, crack_likelihood)


def detect_corrosion_proper(original_image: np.ndarray) -> float:
    """
    Detect corrosion using proper color and texture analysis.
    
    Method:
    1. Convert to HSV for better color analysis
    2. Use multiple color ranges for rust detection
    3. Analyze rust cluster characteristics
    4. Consider texture and distribution
    
    Args:
        original_image: Original BGR image
    
    Returns:
        float: Corrosion likelihood (0.0 to 1.0)
    """
    height, width = original_image.shape[:2]
    total_pixels = height * width
    
    # Convert to HSV for better color analysis
    hsv = cv2.cvtColor(original_image, cv2.COLOR_BGR2HSV)
    
    # Define rust color ranges in HSV
    # Rust colors span: reddish-brown (H: 0-10), orange (H: 10-25), brown (H: 5-30)
    
    # Primary rust range (orange/brown)
    lower_rust1 = np.array([10, 50, 50])
    upper_rust1 = np.array([25, 255, 255])
    mask1 = cv2.inRange(hsv, lower_rust1, upper_rust1)
    
    # Reddish-brown rust
    lower_rust2 = np.array([0, 50, 30])
    upper_rust2 = np.array([10, 255, 200])
    mask2 = cv2.inRange(hsv, lower_rust2, upper_rust2)
    
    # Dark brown rust (lower saturation)
    lower_rust3 = np.array([5, 30, 30])
    upper_rust3 = np.array([30, 150, 200])
    mask3 = cv2.inRange(hsv, lower_rust3, upper_rust3)
    
    # Combine masks
    rust_mask = cv2.bitwise_or(cv2.bitwise_or(mask1, mask2), mask3)
    
    # Calculate basic rust ratio
    rust_pixels = cv2.countNonZero(rust_mask)
    rust_ratio = rust_pixels / total_pixels if total_pixels > 0 else 0.0
    
    # Analyze rust clusters using connected components
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        rust_mask, connectivity=8
    )
    
    if num_labels <= 1:  # Only background
        return 0.0
    
    # Get rust cluster statistics (excluding background label 0)
    cluster_sizes = [stats[i, cv2.CC_STAT_AREA] for i in range(1, num_labels)]
    cluster_areas = np.array(cluster_sizes)
    
    if len(cluster_areas) == 0:
        return 0.0
    
    # Calculate cluster metrics
    max_cluster_size = np.max(cluster_areas)
    avg_cluster_size = np.mean(cluster_areas)
    total_cluster_area = np.sum(cluster_areas)
    num_clusters = len(cluster_areas)
    
    # Normalize metrics
    max_cluster_ratio = max_cluster_size / total_pixels
    avg_cluster_ratio = avg_cluster_size / total_pixels
    total_cluster_ratio = total_cluster_area / total_pixels
    
    # Analyze cluster distribution
    # Concentrated rust (few large clusters) is more significant than scattered rust
    if num_clusters > 0:
        concentration_ratio = max_cluster_size / total_cluster_area if total_cluster_area > 0 else 0.0
        # Higher concentration = more significant
        concentration_score = concentration_ratio
    else:
        concentration_score = 0.0
    
    # Calculate cluster density (clusters per area)
    cluster_density = num_clusters / (total_pixels / 10000)  # Clusters per 10k pixels
    
    # Combine metrics with proper weighting
    base_ratio_score = min(1.0, rust_ratio * 12.0)  # 8% rust = ~0.96
    max_cluster_score = min(1.0, max_cluster_ratio * 25.0)  # 4% in one cluster = significant
    concentration_score_weighted = concentration_score * 0.8  # Weight concentration
    
    # Cluster density: too many small clusters = less significant
    if cluster_density > 50:  # Very scattered
        density_penalty = 0.7
    elif cluster_density > 20:
        density_penalty = 0.85
    else:
        density_penalty = 1.0
    
    # Weighted combination
    combined_score = (
        base_ratio_score * 0.5 +
        max_cluster_score * 0.3 +
        concentration_score_weighted * 0.2
    ) * density_penalty
    
    # Apply sigmoid function for realistic distribution
    corrosion_likelihood = 1.0 / (1.0 + np.exp(-5.0 * (combined_score - 0.5)))
    
    # Cap at 0.95 unless truly extreme
    return min(0.95, corrosion_likelihood)
