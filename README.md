# AI Inspection Assistant

A local-only MVP for an on-device inspection assistant that processes inspection images to extract text, detect defects, and generate reports. All processing happens entirely on your machine with no external APIs or network calls.

## Features

- **100% Local Processing**: All processing happens on your device - no cloud APIs or network calls
- **OCR Text Extraction**: Extracts text, serial numbers, and labels from images
- **Defect Detection**: Detects cracks and corrosion using computer vision heuristics
- **Dual Interface**: CLI for batch processing and Streamlit for interactive demo
- **Report Generation**: Auto-generates plain-text inspection reports

## Installation

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Tesseract OCR

**macOS:**
```bash
brew install tesseract
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr
```

**Windows:**
Download and install from: https://github.com/UB-Mannheim/tesseract/wiki

## Usage

### CLI Batch Processing

Process multiple images from a folder:

```bash
python main.py --input_dir ./sample_images --output_dir ./reports
```

This will:
- Find all `.jpg`, `.jpeg`, and `.png` files in the input directory
- Process each image through the full pipeline
- Generate a `<filename>_report.txt` file for each image in the output directory

### Streamlit Interactive Demo

Run the interactive web interface:

```bash
streamlit run app.py
```

The app will open automatically in your browser. You can:
- Upload one or more inspection images
- See real-time analysis results
- View extracted text, serial numbers, and defect analysis
- Download full reports

## Project Structure

```
.
├── app.py                          # Streamlit demo interface
├── main.py                          # CLI batch processing entrypoint
├── inspection_pipeline/             # Core logic package
│   ├── __init__.py
│   ├── image_processing.py         # Image loading and preprocessing
│   ├── ocr_extraction.py          # OCR text and serial extraction
│   ├── defect_detection.py        # Crack and corrosion detection
│   └── report_generator.py        # Report generation
├── requirements.txt                # Python dependencies
└── README.md                       # This file
```

## How It Works

### Image Processing
- Converts images to grayscale and applies preprocessing
- Optimizes images for OCR (thresholding, blur reduction)
- Prepares images for defect detection (edge detection)

### OCR Extraction
- Uses Tesseract OCR to extract raw text
- Applies pattern matching to identify serial numbers (6-20 chars, alphanumeric)
- Separates serial numbers from other label text

### Defect Detection
- **Cracks**: Uses HoughLinesP on edge-detected images to find line segments
- **Corrosion**: Analyzes HSV color space for brown/orange discoloration
- **Severity**: 
  - Critical: Either likelihood > 0.7
  - Needs Attention: Either likelihood > 0.3
  - OK: Both likelihoods ≤ 0.3

### Report Generation
- Combines OCR and defect results into structured plain-text reports
- Provides actionable insights based on findings

## Privacy & Security

**Everything runs locally on your machine:**
- No data is sent to external servers
- No cloud APIs or network calls
- All processing happens on-device
- Your images never leave your computer

## Troubleshooting

### Tesseract Not Found
- Make sure Tesseract is installed and in your PATH
- On macOS/Linux, verify with: `which tesseract`
- Restart terminal after installation

### Poor OCR Results
- Ensure images are clear and well-lit
- Text should be reasonably sized
- Try different image preprocessing if needed

### Import Errors
- Make sure you're in the project root directory
- Verify all dependencies are installed: `pip list`
- Check that `inspection_pipeline` package is in the same directory

## License

This is a local-only tool with no external dependencies beyond the listed packages.
