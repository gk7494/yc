"""
OCR extraction module using pytesseract for text and serial number detection.
"""

import re
import pytesseract
from typing import Dict, List


def extract_text_and_labels(image):
    """
    Extract text, serial numbers, and labels from a preprocessed image.
    
    Args:
        image: Preprocessed grayscale image (from preprocess_for_ocr)
    
    Returns:
        dict: Contains:
            - 'raw_text': All extracted text as a string
            - 'serial_numbers': List of detected serial number patterns
            - 'labels': List of other label text (non-serial patterns)
    """
    # Run OCR to extract raw text
    try:
        raw_text = pytesseract.image_to_string(image)
    except Exception as e:
        print(f"Warning: OCR extraction failed: {str(e)}")
        raw_text = ""
    
    # Extract serial number patterns
    # Looking for alphanumeric sequences with letters and digits, length 6-20
    serial_patterns = [
        # Pattern: SN-XXXX-XXXX-XXX or similar formats
        r'(?:SN|S/N|Serial|SERIAL)[\s:]*([A-Z0-9\-]{6,20})',
        # Pattern: Letters followed by numbers with dashes
        r'\b([A-Z]{2,4}[-][0-9]{4}[-][A-Z]{2,4}[-][0-9]{3,})\b',
        # Pattern: Simple alphanumeric with dashes (6-20 chars)
        r'\b([A-Z]{2,4}[-][0-9]{4,})\b',
        # Pattern: Long alphanumeric sequences (8-20 chars)
        r'\b([A-Z0-9]{8,20})\b',
    ]
    
    serial_numbers = []
    for pattern in serial_patterns:
        matches = re.findall(pattern, raw_text, re.IGNORECASE)
        serial_numbers.extend(matches)
    
    # Remove duplicates and filter
    seen = set()
    unique_serials = []
    false_positives = {'NUMBER', 'LOCATION', 'BUILDING', 'MODEL', 'DATE', 
                       'EQUIPMENT', 'INSPECTION', 'TAG', 'FLOOR', 'SERIAL'}
    
    for serial in serial_numbers:
        serial_clean = serial.strip().upper()
        # Remove leading dashes
        if serial_clean.startswith('-'):
            serial_clean = serial_clean[1:]
        
        # Filter out false positives and ensure valid length
        if (serial_clean and 
            serial_clean not in seen and 
            serial_clean not in false_positives and
            6 <= len(serial_clean) <= 20):
            # Must have at least one digit and one letter
            if re.search(r'[0-9]', serial_clean) and re.search(r'[A-Z]', serial_clean):
                seen.add(serial_clean)
                unique_serials.append(serial_clean)
    
    # Sort by length (longest first) to prioritize complete serials
    unique_serials.sort(key=len, reverse=True)
    
    # Extract labels (lines that don't match serial patterns)
    lines = raw_text.split('\n')
    labels = []
    false_positives_set = {'NUMBER', 'LOCATION', 'BUILDING', 'MODEL', 'DATE', 
                          'EQUIPMENT', 'INSPECTION', 'TAG', 'FLOOR', 'SERIAL'}
    
    for line in lines:
        line = line.strip()
        if not line or len(line) < 3:
            continue
        
        # Check if line contains a serial number pattern
        is_serial = False
        if re.search(r'(?:SN|S/N|Serial|SERIAL)[\s:]*[A-Z0-9\-]{6,}', line, re.IGNORECASE):
            is_serial = True
        elif re.search(r'\b[A-Z]{2,4}[-][0-9]{4}[-][A-Z]{2,4}[-][0-9]{3,}\b', line, re.IGNORECASE):
            is_serial = True
        elif re.search(r'\b[A-Z]{2,4}[-][0-9]{4,}\b', line, re.IGNORECASE):
            # Check if it's just a serial, not a label with context
            if not re.search(r'[:]', line):
                is_serial = True
        
        # Skip if it's just a serial number or a false positive word
        line_upper = line.upper()
        if is_serial and not any(word in line_upper for word in ['MODEL', 'DATE', 'LOCATION', 'SERIAL NUMBER']):
            continue
        
        # If it's not a serial and has meaningful content, it's a label
        if not is_serial or any(word in line_upper for word in ['MODEL', 'DATE', 'LOCATION', 'SERIAL NUMBER', ':']):
            # Filter out lines that are just false positives
            words = line_upper.split()
            if not all(word in false_positives_set for word in words):
                labels.append(line)
    
    return {
        'raw_text': raw_text.strip(),
        'serial_numbers': unique_serials,
        'labels': labels
    }
