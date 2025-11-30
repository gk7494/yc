#!/usr/bin/env python3
"""
CLI entrypoint for batch processing inspection images.
"""

import argparse
import sys
from pathlib import Path

from inspection_pipeline import (
    load_image_from_path,
    preprocess_for_ocr,
    preprocess_for_defect_detection,
    extract_text_and_fields,
    analyze_defects,
    generate_report
)


def get_image_files(input_dir: str) -> list:
    """Get all image files from the input directory."""
    image_extensions = {'.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG'}
    image_files = []
    
    input_path = Path(input_dir)
    if not input_path.exists():
        print(f"Error: Input directory '{input_dir}' does not exist.")
        sys.exit(1)
    
    for file_path in input_path.iterdir():
        if file_path.is_file() and file_path.suffix in image_extensions:
            image_files.append(file_path)
    
    return sorted(image_files)


def process_image(image_path: Path, output_dir: Path) -> bool:
    """
    Process a single image through the full inspection pipeline.
    
    Args:
        image_path: Path to the image file
        output_dir: Directory to write the report to
    
    Returns:
        bool: True if processing succeeded, False otherwise
    """
    try:
        print(f"Processing: {image_path.name}")
        
        # Load image
        image = load_image_from_path(str(image_path))
        if image is None:
            print(f"  Warning: Could not load image {image_path.name}")
            return False
        
        # Preprocess
        ocr_image = preprocess_for_ocr(image)
        defect_preprocessed = preprocess_for_defect_detection(image)
        
        # Extract OCR
        ocr_results = extract_text_and_fields(ocr_image)
        
        # Analyze defects
        defect_results = analyze_defects(defect_preprocessed['edges'], defect_preprocessed['original'])
        
        # Generate report
        report_data = {
            'image_label': image_path.name,
            'ocr': ocr_results,
            'defects': defect_results
        }
        report_text = generate_report(report_data)
        
        # Save report
        report_path = output_dir / f"{image_path.stem}_report.txt"
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report_text)
        
        print(f"  ✓ Report saved: {report_path.name}")
        return True
        
    except Exception as e:
        print(f"  Error processing {image_path.name}: {str(e)}")
        return False


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Batch process inspection images and generate reports"
    )
    parser.add_argument(
        '--input_dir',
        type=str,
        required=True,
        help='Directory containing input images (.jpg, .jpeg, .png)'
    )
    parser.add_argument(
        '--output_dir',
        type=str,
        required=True,
        help='Directory to write inspection reports'
    )
    
    args = parser.parse_args()
    
    # Create output directory if it doesn't exist
    output_path = Path(args.output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Get all image files
    image_files = get_image_files(args.input_dir)
    
    if not image_files:
        print(f"No image files found in '{args.input_dir}'")
        print("Supported formats: .jpg, .jpeg, .png")
        sys.exit(1)
    
    print(f"Found {len(image_files)} image(s) to process")
    print(f"Output directory: {args.output_dir}\n")
    
    # Process each image
    success_count = 0
    for image_path in image_files:
        if process_image(image_path, output_path):
            success_count += 1
    
    print(f"\n{'='*50}")
    print(f"Processing complete: {success_count}/{len(image_files)} images processed successfully")
    print(f"Reports saved to: {args.output_dir}")


if __name__ == '__main__':
    main()
