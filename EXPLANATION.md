# How Defect Detection Works

## Overview

The system uses **computer vision heuristics** (no machine learning) to detect cracks and corrosion in inspection images. All processing happens locally on your device.

## Crack Detection Method

### Step 1: Edge Detection
- Uses **Canny edge detection** to find edges in the image
- Converts image to grayscale and applies Gaussian blur
- Detects edges using gradient thresholds (50, 150)

### Step 2: Line Detection
- Uses **HoughLinesP** (Probabilistic Hough Line Transform) to find line segments
- Cracks typically appear as straight or slightly curved lines
- Parameters:
  - `minLineLength`: 30 pixels (minimum line length)
  - `maxLineGap`: 10 pixels (maximum gap between line segments)
  - `threshold`: Adaptive based on image size

### Step 3: Analysis & Scoring
The system analyzes multiple metrics:

1. **Line Density**: Total line length normalized by image diagonal
2. **Line Count**: Number of lines normalized by image area
3. **Clustering**: How close lines are to each other (cracks often cluster)
4. **Orientation Consistency**: Whether lines have similar angles
5. **Maximum Line Length**: Long lines are more significant

**Scoring Formula:**
```
base_score = (length_density * 0.4) + 
             (line_count * 0.2) + 
             (max_length * 0.2) + 
             (clustering * 0.1) + 
             (orientation * 0.1)

crack_likelihood = sigmoid(6.0 * (base_score - 0.4))
```

This produces scores from 0.0 (no cracks) to ~0.95 (significant cracks).

## Corrosion Detection Method

### Step 1: Color Space Conversion
- Converts image from **BGR to HSV** color space
- HSV is better for color-based detection than RGB

### Step 2: Color Range Detection
Defines three rust color ranges in HSV:

1. **Orange/Brown Rust**: H: 10-25, S: 50-255, V: 50-255
2. **Reddish-Brown Rust**: H: 0-10, S: 50-255, V: 30-200
3. **Dark Brown Rust**: H: 5-30, S: 30-150, V: 30-200

Creates a mask of all rust-colored pixels.

### Step 3: Cluster Analysis
- Uses **Connected Component Analysis** to find rust clusters
- Identifies individual rust spots/patches
- Calculates cluster sizes and distribution

### Step 4: Analysis & Scoring
The system analyzes:

1. **Rust Pixel Ratio**: Percentage of image that's rust-colored
2. **Maximum Cluster Size**: Size of largest rust patch
3. **Cluster Concentration**: How concentrated rust is (few large clusters vs many small)
4. **Cluster Density**: Number of clusters per area

**Scoring Formula:**
```
base_score = (rust_ratio * 0.5) + 
             (max_cluster_ratio * 0.3) + 
             (concentration * 0.2)

corrosion_likelihood = sigmoid(5.0 * (base_score - 0.5))
```

This produces scores from 0.0 (no corrosion) to ~0.95 (significant corrosion).

## Severity Classification

Based on the likelihood scores:

- **Critical**: Either crack_likelihood > 0.7 OR corrosion_likelihood > 0.7
- **Needs Attention**: Either crack_likelihood > 0.3 OR corrosion_likelihood > 0.3
- **OK**: Both likelihoods ≤ 0.3

## Why These Methods?

1. **No Training Required**: Uses heuristics, not ML models
2. **Fast Processing**: Simple operations that run in milliseconds
3. **Interpretable**: You can understand why it detected something
4. **Local-Only**: No cloud APIs or external services needed
5. **Robust**: Works on various image types and qualities

## Limitations

- **Heuristic-Based**: Not as accurate as trained ML models
- **False Positives**: May detect non-cracks (scratches, shadows) as cracks
- **False Negatives**: May miss subtle or very small defects
- **Color-Dependent**: Corrosion detection relies on color, may miss non-rusty corrosion
- **Image Quality**: Works best with clear, well-lit images

## Future Improvements

For production use, consider:
- Training ML models on labeled defect data
- Using deep learning for more accurate detection
- Combining multiple detection methods
- Adding more defect types (dents, wear, etc.)

