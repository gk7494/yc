"""
Report generation module for creating human-readable inspection summaries.
"""

from typing import Dict


def generate_summary_report(filename, ocr_results, defect_results):
    """
    Generate a short human-readable inspection summary.
    
    Args:
        filename: Name of the processed image file
        ocr_results: Dict from extract_text_and_labels containing:
            - 'raw_text': str
            - 'serial_numbers': list
            - 'labels': list
        defect_results: Dict from detect_defects containing:
            - 'crack_likelihood': float
            - 'corrosion_likelihood': float
            - 'severity': str
            - 'notes': str
    
    Returns:
        str: Human-readable summary paragraph
    """
    # Build summary paragraph
    summary_parts = []
    
    # Start with image identification
    summary_parts.append(f"Inspection of {filename}")
    
    # Add serial number information
    if ocr_results['serial_numbers']:
        serials = ', '.join(ocr_results['serial_numbers'][:3])  # Limit to first 3
        if len(ocr_results['serial_numbers']) > 3:
            serials += f" (and {len(ocr_results['serial_numbers']) - 3} more)"
        summary_parts.append(f"identified serial number(s): {serials}.")
    else:
        summary_parts.append("did not detect any serial numbers.")
    
    # Add defect information
    crack_likelihood = defect_results['crack_likelihood']
    corrosion_likelihood = defect_results['corrosion_likelihood']
    severity = defect_results['severity']
    
    if severity == "Critical":
        summary_parts.append(
            f"CRITICAL: Significant defects detected with crack likelihood of {crack_likelihood:.2f} "
            f"and corrosion likelihood of {corrosion_likelihood:.2f}. "
            f"Immediate attention and repair are strongly recommended."
        )
    elif severity == "Needs Attention":
        summary_parts.append(
            f"Minor defects were detected (cracks: {crack_likelihood:.2f}, corrosion: {corrosion_likelihood:.2f}). "
            f"Follow-up inspection and preventive maintenance are recommended."
        )
    else:
        summary_parts.append(
            f"No significant defects were detected (cracks: {crack_likelihood:.2f}, "
            f"corrosion: {corrosion_likelihood:.2f}). The equipment appears to be in good condition."
        )
    
    # Add label information if available
    if ocr_results['labels']:
        label_count = len(ocr_results['labels'])
        summary_parts.append(
            f"Extracted {label_count} label(s) with equipment information."
        )
    
    # Join into a paragraph
    summary = " ".join(summary_parts)
    
    return summary
