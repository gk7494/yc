"""
OCR extraction module using pytesseract for text and serial number detection.
"""

import re
import pytesseract
import numpy as np
from typing import Dict, List, Any


def extract_text_and_fields(image: np.ndarray, try_multiple_preprocessing: bool = True) -> Dict[str, Any]:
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
    # Run OCR to extract raw text with improved configuration
    try:
        # Try multiple PSM modes and pick the best result
        results = []
        
        # Try block text mode (best for nameplates) - multiple attempts
        for psm in [6, 7, 11]:
            try:
                text = pytesseract.image_to_string(image, config=f'--psm {psm} --oem 3')
                if text.strip():
                    results.append((f'psm{psm}', text))
            except:
                pass
        
        # Choose the best result based on quality metrics
        if results:
            scored_results = []
            for mode, text in results:
                score = 0
                text_upper = text.upper()
                
                # Strong indicators of good OCR
                common_words = ['MODEL', 'SERIAL', 'DATE', 'LOCATION', 'PRESSURE', 'MAX', 
                               'PSI', 'HT', 'SN', 'EQ', 'LOREX', 'PRESSURE']
                for word in common_words:
                    if word in text_upper:
                        score += 3  # Strong indicator
                
                # Check for valid patterns
                if re.search(r'\b\d{8,}\b', text):  # Long numeric ID
                    score += 2
                if re.search(r'[A-Z]{2,4}[-]?[0-9]{2,4}', text_upper):  # Model numbers
                    score += 2
                if re.search(r'\d+\s*PSI', text_upper):  # Pressure
                    score += 2
                
                # Penalize garbled text patterns
                # Too many single characters
                words = text.split()
                if len(words) > 2:
                    single_chars = sum(1 for w in words if len(w) == 1 and w.isalpha())
                    if single_chars > len(words) * 0.2:
                        score -= 5  # Heavy penalty
                
                # Too many random case changes
                if len(text) > 10:
                    case_changes = sum(1 for i in range(len(text)-1) 
                                     if text[i].isupper() != text[i+1].isupper() and
                                     text[i].isalpha() and text[i+1].isalpha())
                    if case_changes > len(text) * 0.3:
                        score -= 3
                
                # Prefer block mode for nameplates
                if mode == 'block':
                    score += 1
                
                scored_results.append((score, mode, text))
            
            # Sort by score and take the best
            scored_results.sort(reverse=True)
            if scored_results and scored_results[0][0] > 0:  # Only use if positive score
                raw_text = scored_results[0][2]
            else:
                # All results are poor, try default
                raw_text = pytesseract.image_to_string(image, config='--psm 6')
        else:
            # Fallback: try without config
            raw_text = pytesseract.image_to_string(image)
        
        # Clean up the raw text - remove excessive whitespace and garbage
        lines = raw_text.split('\n')
        cleaned_lines = []
        for line in lines:
            line = line.strip()
            if line and len(line) > 1:
                # Remove lines that are mostly non-alphanumeric
                alnum_count = sum(1 for c in line if c.isalnum())
                if alnum_count >= len(line) * 0.5:  # At least 50% alphanumeric
                    cleaned_lines.append(line)
        raw_text = '\n'.join(cleaned_lines)
        
    except Exception as e:
        print(f"Warning: OCR extraction failed: {str(e)}")
        # Fallback: try without config
        try:
            raw_text = pytesseract.image_to_string(image)
        except:
            raw_text = ""
    
    # Extract serial numbers
    # PRIORITY: Long numeric sequences (8+ digits) are PRIMARY serial numbers
    # Model numbers (HT-200) should NOT be serial numbers
    serial_numbers = []
    
    # Pattern 1: Long numeric sequences (8+ digits) - HIGHEST PRIORITY
    # These are the most common industrial serial numbers (e.g., "1304544273")
    pattern1 = r'\b([0-9]{8,20})\b'
    matches1 = re.findall(pattern1, raw_text)
    serial_numbers.extend(matches1)
    
    # Pattern 1b: Try to find numeric sequences even if they have some OCR errors
    # Common OCR errors: 3->9, 0->8/O, 1->7/I, 5->S
    pattern1b = r'\b([0-9OIlS]{8,20})\b'  # Include common OCR error chars
    matches1b = re.findall(pattern1b, raw_text)
    for match in matches1b:
        # Replace common OCR errors
        corrected = (match.replace('O', '0').replace('o', '0')
                    .replace('I', '1').replace('l', '1')
                    .replace('S', '5').replace('s', '5'))
        # Check if it's now all digits
        if corrected.isdigit() and len(corrected) >= 8:
            if corrected not in serial_numbers:
                serial_numbers.append(corrected)
    
    # Pattern 2: SN-XXXX-XXXX format (structured serials)
    pattern2 = r'\b([A-Z]{2,4}[-][0-9]{4}[-][A-Z0-9]{2,4}[-][0-9]{2,4})\b'
    matches2 = re.findall(pattern2, raw_text, re.IGNORECASE)
    serial_numbers.extend(matches2)
    
    # Pattern 3: Alphanumeric with dashes (6-20 chars, has both letters and digits)
    # BUT EXCLUDE model numbers like HT-200, EQ-2024 (these go to labels, not serials)
    pattern3 = r'\b([A-Z0-9]{6,20})\b'
    matches3 = re.findall(pattern3, raw_text, re.IGNORECASE)
    for match in matches3:
        # Check it has both letters and digits
        if re.search(r'[A-Z]', match, re.IGNORECASE) and re.search(r'[0-9]', match):
            # EXCLUDE model number patterns (2-4 letters, dash, 2-4 digits)
            # These are model numbers, NOT serial numbers
            if re.match(r'^[A-Z]{2,4}[-]?[0-9]{2,4}$', match, re.IGNORECASE):
                continue  # Skip model numbers - they belong in labels
            # Filter out common false positives
            false_positives = {'NUMBER', 'LOCATION', 'BUILDING', 'MODEL', 'DATE', 
                             'EQUIPMENT', 'INSPECTION', 'TAG', 'FLOOR', 'SERIAL', 'PRESSURE', 'MAX'}
            if match.upper() not in false_positives:
                serial_numbers.append(match)
    
    # Remove duplicates while preserving order
    # PRIORITIZE: Long numeric sequences first, then structured formats
    seen = set()
    unique_serials = []
    false_positives = {'NUMBER', 'LOCATION', 'BUILDING', 'MODEL', 'DATE', 
                      'EQUIPMENT', 'INSPECTION', 'TAG', 'FLOOR', 'SERIAL', 
                      'PRESSURE', 'MAX', 'PSI', 'LOREX'}
    
    # Separate numeric serials (highest priority) from alphanumeric
    numeric_serials = []
    alphanumeric_serials = []
    
    for serial in serial_numbers:
        serial_clean = serial.strip().upper()
        # Filter out false positives
        if serial_clean and serial_clean not in seen and serial_clean not in false_positives:
            # For numeric-only serials, ensure they're long enough (8+ digits)
            if serial_clean.isdigit():
                if len(serial_clean) >= 8:
                    if serial_clean not in seen:
                        seen.add(serial_clean)
                        numeric_serials.append(serial_clean)
            else:
                # Alphanumeric serials (like SN-XXXX-XXXX)
                if serial_clean not in seen:
                    seen.add(serial_clean)
                    alphanumeric_serials.append(serial_clean)
    
    # Prioritize numeric serials (most common industrial format)
    unique_serials = numeric_serials + alphanumeric_serials
    
    # Extract labels - use smart extraction to get only clean, meaningful text
    lines = raw_text.split('\n')
    labels = []
    serial_set = set(s.upper() for s in unique_serials)
    
    def extract_clean_segments(text: str) -> List[str]:
        """
        Extract only clean, meaningful segments from potentially garbled OCR text.
        Returns list of clean text segments.
        """
        clean_segments = []
        text_upper = text.upper()
        text_original = text  # Keep original for case-sensitive patterns
        
        # Pattern 1: Extract structured fields like "MODEL: HT-200" or "MODEL HT-200" or just "HT-200"
        # Try multiple patterns
        model_patterns = [
            r'MODEL\s*:?\s*([A-Z]{2,4}[-]?[0-9]{2,4})',  # MODEL HT-200
            r'\b([A-Z]{2,4}[-][0-9]{2,4})\b',  # Just HT-200
        ]
        for pattern in model_patterns:
            model_match = re.search(pattern, text_upper)
            if model_match:
                model_val = model_match.group(1) if model_match.lastindex else model_match.group(0)
                # Check it's not part of a serial number
                if not re.search(r'[A-Z]{6,}', text_upper[:model_match.start()]):
                    label = f"MODEL {model_val}"
                    if label not in [s.upper() for s in clean_segments]:
                        clean_segments.append(label)
                break
        
        # Pattern 2: Extract "MAX PRESSURE" (standalone)
        if re.search(r'\bMAX\s*PRESSURE\b', text_upper):
            clean_segments.append("MAX PRESSURE")
        
        # Pattern 2b: Extract pressure value "285 PSI" or "PRESSURE: 285 PSI"
        pressure_patterns = [
            r'(\d{2,4}\s*PSI)',  # 285 PSI
            r'PRESSURE\s*:?\s*(\d{2,4}\s*PSI)',  # PRESSURE: 285 PSI
        ]
        for pattern in pressure_patterns:
            pressure_match = re.search(pattern, text_upper)
            if pressure_match:
                val = pressure_match.group(1).strip()
                if val not in [s.upper() for s in clean_segments]:
                    clean_segments.append(val)
                break
        
        # Pattern 3: Extract brand names - be very specific
        # First try known brands
        known_brands = ['LOREX', 'GENERAL', 'ELECTRIC', 'SIEMENS', 'ABB', 'SCHNEIDER', 
                       'HONEYWELL', 'EMERSON', 'YOKOGAWA', 'ROCKWELL', 'ALLEN-BRADLEY']
        for brand in known_brands:
            if re.search(rf'\b{brand}\b', text_upper):
                if brand not in clean_segments:
                    clean_segments.append(brand)
                break
        else:
            # Try to find standalone all-caps words (4-8 letters) that could be brands
            # Look for words that are NOT common keywords
            excluded = {'MAX', 'MODEL', 'SERIAL', 'DATE', 'PSI', 'PRESSURE', 'NUMBER', 
                       'TAG', 'ID', 'LOCATION', 'BUILDING', 'FLOOR', 'EQUIPMENT'}
            # Find all standalone uppercase words
            words = re.findall(r'\b([A-Z]{4,8})\b', text_upper)
            for word in words:
                if word not in excluded and word not in clean_segments:
                    # Check if it looks like a brand (not a number, not too many repeated chars)
                    if not re.search(r'\d', word) and not re.search(r'(.)\1{2,}', word):
                        clean_segments.append(word)
                        break
        
        # Pattern 4: Extract date patterns - but be careful not to match specifications
        # Only match if it looks like a real date (not part of a model spec like "L200 8-16-150")
        # Dates should be standalone or preceded by "DATE" keyword
        date_patterns = [
            r'\bDATE\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b',  # DATE: 11/29/2024
            r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{4})\b',  # 11/29/2024 (4-digit year = more likely a date)
        ]
        for pattern in date_patterns:
            date_match = re.search(pattern, text_original, re.IGNORECASE)
            if date_match:
                date_val = date_match.group(1) if date_match.lastindex else date_match.group(0)
                # Don't extract if it's part of a specification pattern like "L200 8-16-150"
                # Check if preceded by letter+number pattern (model spec)
                if not re.search(r'[A-Z]\d{2,4}\s+\d{1,2}[/-]\d{1,2}[/-]\d', text_original, re.IGNORECASE):
                    clean_segments.append(f"DATE: {date_val}")
                    break
        
        # Pattern 5: Extract model specifications like "L200 8-16-150" or "L200 8 16 150"
        # Make sure we don't extract this as a date
        spec_patterns = [
            r'([A-Z]\d{2,4}\s+\d{1,3}[-]\d{1,3}[-]\d{1,3})',  # L200 8-16-150
            r'([A-Z]\d{2,4}\s+\d{1,3}\s+\d{1,3}\s+\d{1,3})',  # L200 8 16 150
        ]
        for pattern in spec_patterns:
            spec_match = re.search(pattern, text_upper)
            if spec_match:
                spec = spec_match.group(1).strip()
                # Make sure it's not already extracted as a date
                spec_upper = spec.upper()
                if spec_upper not in clean_segments and not any('DATE' in s and spec_upper.split()[-1] in s for s in clean_segments):
                    clean_segments.append(spec)
                break
        
        # Pattern 5: Extract very clean short labels (2-3 words, all clean)
        # ONLY if they match known patterns or are clearly valid
        words = text.split()
        if 2 <= len(words) <= 3:
            # All words must be clean
            clean_words = []
            for word in words:
                # Word must be mostly alphanumeric, reasonable length
                alnum_ratio = sum(1 for c in word if c.isalnum()) / len(word) if word else 0
                if alnum_ratio > 0.85 and 2 <= len(word) <= 15:
                    # Check for repeated chars (garbled)
                    if not re.search(r'(.)\1{2,}', word):
                        clean_words.append(word)
            
            if len(clean_words) == len(words):  # All words clean
                clean_label = ' '.join(clean_words)
                # Final check: should be mostly letters
                letters = sum(1 for c in clean_label if c.isalpha())
                if letters >= len(clean_label) * 0.6:  # 60% letters
                    # ADDITIONAL: Must contain at least one recognizable word or pattern
                    label_upper = clean_label.upper()
                    has_recognizable = (
                        any(word in label_upper for word in ['MODEL', 'SERIAL', 'DATE', 'PRESSURE', 'MAX', 'PSI', 'LOREX', 'HT', 'EQ']) or
                        re.search(r'[A-Z]{3,}', label_upper)  # At least one 3+ letter word
                    )
                    if has_recognizable:
                        clean_segments.append(clean_label)
        
        return clean_segments
    
    def is_valid_text(text: str) -> bool:
        """Check if text looks like valid, meaningful content."""
        if not text or len(text.strip()) < 2:
            return False
        
        text_upper = text.upper().strip()
        
        # Very short text - only allow if it's clearly valid
        if len(text_upper) <= 5:
            # Allow short valid patterns
            if re.match(r'^[A-Z]{2,4}[-]?[0-9]{2,4}$', text_upper):  # HT-200, EQ2024
                return True
            if text_upper in ['PSI', 'MAX', 'SN', 'ID']:
                return True
            return False
        
        # Check for excessive random character patterns (garbled OCR)
        # Count alternating case changes
        if len(text) > 6:
            case_changes = 0
            for i in range(len(text)-1):
                if (text[i].isupper() != text[i+1].isupper() and 
                    text[i].isalpha() and text[i+1].isalpha()):
                    case_changes += 1
            if case_changes > len(text) * 0.35:  # Too many case changes = garbled
                return False
        
        # Check for recognizable words or patterns
        # Must contain at least one of these:
        # 1. Common inspection words
        common_words = ['MODEL', 'SERIAL', 'DATE', 'LOCATION', 'PRESSURE', 'MAX', 
                       'INSPECTION', 'EQUIPMENT', 'TAG', 'ID', 'NUMBER', 'PSI',
                       'HT', 'SN', 'EQ', 'BLDG', 'FLOOR', 'BUILDING', 'INSPECTOR',
                       'LOREX', 'PRESSURE']
        has_common_word = any(word in text_upper for word in common_words)
        
        # 2. Model number pattern (e.g., "MODEL HT-200", "HT-200")
        has_model_pattern = bool(re.search(r'(MODEL\s*)?[A-Z]{2,4}[-]?[0-9]{2,4}', text_upper))
        
        # 3. Date pattern
        has_date_pattern = bool(re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', text))
        
        # 4. Pressure pattern (e.g., "285 PSI", "MAX PRESSURE")
        has_pressure_pattern = bool(re.search(r'\d+\s*PSI|MAX\s*PRESSURE', text_upper))
        
        # 5. Long numeric ID (8+ digits)
        has_long_id = bool(re.search(r'\b\d{8,}\b', text))
        
        # 6. Reasonable word-like pattern (3+ consecutive letters, not too many random chars)
        letters = sum(1 for c in text if c.isalpha())
        total_chars = len([c for c in text if c.isalnum() or c in ' -:/.'])
        if total_chars > 0:
            letter_ratio = letters / total_chars
            # Must have reasonable letter ratio
            if letter_ratio < 0.3:
                return False
            # Check for word patterns
            has_word_pattern = bool(re.search(r'[A-Z]{3,}', text_upper)) and letter_ratio > 0.4
        else:
            has_word_pattern = False
        
        # Must have at least one strong indicator AND pass quality checks
        strong_indicators = [
            has_common_word,
            has_model_pattern,
            has_date_pattern,
            has_pressure_pattern,
            has_long_id,
            (has_word_pattern and len(text) < 30)  # Short text with clear words
        ]
        
        if not any(strong_indicators):
            return False
        
        # STRICT quality checks - filter out garbled text
        words = text.split()
        
        # Check 1: Too many single-letter words
        if len(words) > 2:
            single_char_words = sum(1 for w in words if len(w) == 1 and w.isalpha())
            if single_char_words > len(words) * 0.15:  # More than 15% = garbled
                return False
        
        # Check 2: Excessive repeated characters
        if len(text) > 5:
            for char in set(text):
                if char.isalnum() and text.count(char) > len(text) * 0.25:
                    return False
        
        # Check 3: Too many random character sequences (like "aaa", "eee", "SSS")
        if len(text) > 8:
            repeated_chars = re.findall(r'(.)\1{2,}', text)  # 3+ same char in a row
            if len(repeated_chars) > 2:
                return False
        
        # Check 4: Ratio of vowels to consonants (garbled text often has wrong ratios)
        if len(text) > 10:
            vowels = sum(1 for c in text_upper if c in 'AEIOU')
            consonants = sum(1 for c in text_upper if c.isalpha() and c not in 'AEIOU')
            if consonants > 0:
                vowel_ratio = vowels / consonants
                # Very low or very high vowel ratio = likely garbled
                if vowel_ratio < 0.15 or vowel_ratio > 2.0:
                    return False
        
        # Check 5: Must have at least one complete word (3+ consecutive letters)
        if not re.search(r'[A-Z]{3,}', text_upper):
            # Unless it's a short label with numbers
            if not (len(text) < 15 and re.search(r'\d', text)):
                return False
        
        return True
    
    # Extract ONLY clean segments - no full line processing
    seen_labels = set()
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Skip if line is just a serial number
        line_upper = line.upper()
        is_serial = False
        for serial in serial_set:
            if serial in line_upper and len(line_upper) < len(serial) + 10:
                is_serial = True
                break
        
        if is_serial:
            continue
        
        # Extract clean segments from this line
        clean_segments = extract_clean_segments(line)
        for segment in clean_segments:
            segment_upper = segment.upper().strip()
            # Final validation: segment must be clean
            if segment_upper and segment_upper not in seen_labels:
                # Check it's not garbled
                alnum_count = sum(1 for c in segment if c.isalnum() or c in ' -:/.')
                if alnum_count >= len(segment) * 0.9:  # 90% clean
                    # Check for excessive repeated chars
                    has_repeats = bool(re.search(r'(.)\1{3,}', segment))  # 4+ same char
                    if not has_repeats:
                        seen_labels.add(segment_upper)
                        labels.append(segment)
    
    return {
        'raw_text': raw_text.strip(),
        'serial_numbers': unique_serials,
        'labels': labels
    }

