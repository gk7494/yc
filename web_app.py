#!/usr/bin/env python3
"""
Web interface for the local-only AI inspection assistant.
Allows uploading images and viewing inspection reports in a browser.
"""

from flask import Flask, render_template, request, jsonify, send_file
import os
import tempfile
from pathlib import Path
import uuid

from image_processing import load_image, preprocess_for_ocr, preprocess_for_defect_detection
from ocr_extraction import extract_text_and_labels
from defect_detection import detect_defects
from report_generator import generate_report

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


@app.route('/')
def index():
    """Main page with upload form."""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle image upload and processing."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    # Check file extension
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG'}
    file_ext = Path(file.filename).suffix
    if file_ext not in allowed_extensions:
        return jsonify({'error': f'Invalid file type. Allowed: {", ".join(allowed_extensions)}'}), 400
    
    try:
        # Save uploaded file
        file_id = str(uuid.uuid4())
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{file_id}{file_ext}")
        file.save(file_path)
        
        # Process the image
        image = load_image(file_path)
        if image is None:
            return jsonify({'error': 'Could not load image'}), 400
        
        # Preprocess
        ocr_image = preprocess_for_ocr(image)
        defect_image = preprocess_for_defect_detection(image)
        
        # Extract OCR
        ocr_results = extract_text_and_labels(ocr_image)
        
        # Detect defects
        defect_results = detect_defects(defect_image, image)
        
        # Generate report
        report_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{file_id}_report.txt")
        generate_report(
            image_name=file.filename,
            ocr_results=ocr_results,
            defect_results=defect_results,
            output_path=report_path
        )
        
        # Read report content
        with open(report_path, 'r') as f:
            report_content = f.read()
        
        # Prepare response
        result = {
            'success': True,
            'filename': file.filename,
            'ocr': ocr_results,
            'defects': defect_results,
            'report': report_content,
            'image_id': file_id
        }
        
        return jsonify(result)
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"Error processing image: {error_details}")
        return jsonify({'error': f'Processing failed: {str(e)}'}), 500


@app.route('/image/<image_id>')
def get_image(image_id):
    """Serve uploaded image."""
    # Find the image file
    for ext in ['.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG']:
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{image_id}{ext}")
        if os.path.exists(image_path):
            return send_file(image_path)
    return jsonify({'error': 'Image not found'}), 404


if __name__ == '__main__':
    print("=" * 60)
    print("Starting Inspection Assistant Web Interface")
    print("=" * 60)
    print(f"Open your browser and go to: http://localhost:8080")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=8080)

