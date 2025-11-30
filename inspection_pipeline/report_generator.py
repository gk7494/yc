"""
Report generation module for creating professional inspection reports.
"""

from typing import Dict, Any
from datetime import datetime


def generate_report(data: Dict[str, Any]) -> str:
    """
    Generate a comprehensive plain-text inspection report.
    
    Args:
        data: Dictionary containing:
            - 'image_label': str (filename or short label)
            - 'ocr': dict with 'raw_text', 'serial_numbers', 'labels'
            - 'defects': dict with 'crack_likelihood', 'corrosion_likelihood', 'severity', 'notes'
    
    Returns:
        str: Professional plain-text report
    """
    image_label = data.get('image_label', 'Unknown')
    ocr = data.get('ocr', {})
    defects = data.get('defects', {})
    
    report_lines = []
    
    # Header
    report_lines.append("=" * 80)
    report_lines.append("INSPECTION REPORT")
    report_lines.append("=" * 80)
    report_lines.append("")
    report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"Image: {image_label}")
    report_lines.append("")
    
    # Executive Summary
    report_lines.append("-" * 80)
    report_lines.append("EXECUTIVE SUMMARY")
    report_lines.append("-" * 80)
    summary = _generate_executive_summary(defects, ocr)
    report_lines.append(summary)
    report_lines.append("")
    
    # Equipment Identification
    report_lines.append("-" * 80)
    report_lines.append("EQUIPMENT IDENTIFICATION")
    report_lines.append("-" * 80)
    
    serial_numbers = ocr.get('serial_numbers', [])
    if serial_numbers:
        report_lines.append("Serial Numbers/IDs Detected:")
        for i, sn in enumerate(serial_numbers, 1):
            report_lines.append(f"  {i}. {sn}")
    else:
        report_lines.append("Serial Numbers/IDs: None detected")
    report_lines.append("")
    
    labels = ocr.get('labels', [])
    if labels:
        report_lines.append("Equipment Information:")
        for label in labels:
            report_lines.append(f"  • {label}")
    else:
        report_lines.append("Equipment Information: None detected")
    report_lines.append("")
    
    # OCR Raw Text
    raw_text = ocr.get('raw_text', '').strip()
    if raw_text:
        report_lines.append("Extracted Text (Raw OCR Output):")
        report_lines.append("-" * 40)
        # Format raw text with proper line breaks
        for line in raw_text.split('\n'):
            if line.strip():
                report_lines.append(f"  {line.strip()}")
        report_lines.append("")
    
    # Defect Analysis
    report_lines.append("-" * 80)
    report_lines.append("DEFECT ANALYSIS")
    report_lines.append("-" * 80)
    
    crack_likelihood = defects.get('crack_likelihood', 0.0)
    corrosion_likelihood = defects.get('corrosion_likelihood', 0.0)
    severity = defects.get('severity', 'Unknown')
    
    report_lines.append("Crack Assessment:")
    report_lines.append(f"  Likelihood Score: {crack_likelihood:.3f} (0.0 = none, 1.0 = high)")
    crack_status = _interpret_likelihood(crack_likelihood)
    report_lines.append(f"  Status: {crack_status}")
    report_lines.append("")
    
    report_lines.append("Corrosion Assessment:")
    report_lines.append(f"  Likelihood Score: {corrosion_likelihood:.3f} (0.0 = none, 1.0 = high)")
    corrosion_status = _interpret_likelihood(corrosion_likelihood)
    report_lines.append(f"  Status: {corrosion_status}")
    report_lines.append("")
    
    report_lines.append("Overall Severity Assessment:")
    severity_desc = _get_severity_description(severity)
    report_lines.append(f"  Severity Level: {severity}")
    report_lines.append(f"  Description: {severity_desc}")
    report_lines.append("")
    
    # Detailed Notes
    notes = defects.get('notes', '')
    if notes:
        report_lines.append("Detailed Assessment Notes:")
        report_lines.append(f"  {notes}")
        report_lines.append("")
    
    # Recommendations
    report_lines.append("-" * 80)
    report_lines.append("RECOMMENDATIONS")
    report_lines.append("-" * 80)
    recommendations = _generate_recommendations(defects)
    for rec in recommendations:
        report_lines.append(f"  • {rec}")
    report_lines.append("")
    
    # Footer
    report_lines.append("=" * 80)
    report_lines.append("End of Report")
    report_lines.append("=" * 80)
    
    return "\n".join(report_lines)


def _generate_executive_summary(defects: Dict[str, Any], ocr: Dict[str, Any]) -> str:
    """Generate executive summary paragraph."""
    severity = defects.get('severity', 'OK')
    crack_likelihood = defects.get('crack_likelihood', 0.0)
    corrosion_likelihood = defects.get('corrosion_likelihood', 0.0)
    serial_numbers = ocr.get('serial_numbers', [])
    
    summary_parts = []
    
    # Equipment identification
    if serial_numbers:
        serials_str = ', '.join(serial_numbers[:3])
        if len(serial_numbers) > 3:
            serials_str += f" (and {len(serial_numbers) - 3} more)"
        summary_parts.append(f"This inspection identified equipment with serial number(s): {serials_str}.")
    else:
        summary_parts.append("Equipment identification information was not clearly detected in this image.")
    
    # Defect summary
    if severity == "Critical":
        summary_parts.append(
            f"CRITICAL FINDINGS: Significant defects were detected requiring immediate attention. "
            f"Crack likelihood is {crack_likelihood:.2f} and corrosion likelihood is {corrosion_likelihood:.2f}. "
            f"Immediate inspection and remediation are strongly recommended."
        )
    elif severity == "Needs Attention":
        summary_parts.append(
            f"MINOR DEFECTS DETECTED: The equipment shows signs of wear with crack likelihood of {crack_likelihood:.2f} "
            f"and corrosion likelihood of {corrosion_likelihood:.2f}. "
            f"Follow-up inspection and preventive maintenance are recommended."
        )
    else:
        summary_parts.append(
            f"NO SIGNIFICANT DEFECTS: The equipment appears to be in good condition. "
            f"Crack likelihood is {crack_likelihood:.2f} and corrosion likelihood is {corrosion_likelihood:.2f}. "
            f"Continue with regular maintenance schedule."
        )
    
    return " ".join(summary_parts)


def _interpret_likelihood(likelihood: float) -> str:
    """Interpret likelihood score into human-readable status."""
    if likelihood > 0.7:
        return "High - Significant defects likely present"
    elif likelihood > 0.3:
        return "Moderate - Some defects may be present"
    elif likelihood > 0.1:
        return "Low - Minor defects possible"
    else:
        return "None - No significant defects detected"


def _get_severity_description(severity: str) -> str:
    """Get description for severity level."""
    descriptions = {
        "Critical": "Immediate action required. Equipment may be unsafe or at risk of failure.",
        "Needs Attention": "Maintenance recommended. Equipment shows signs of wear that should be addressed.",
        "OK": "Equipment appears to be in acceptable condition. Continue regular maintenance."
    }
    return descriptions.get(severity, "Status unknown.")


def _generate_recommendations(defects: Dict[str, Any]) -> list:
    """Generate actionable recommendations based on defects."""
    recommendations = []
    severity = defects.get('severity', 'OK')
    crack_likelihood = defects.get('crack_likelihood', 0.0)
    corrosion_likelihood = defects.get('corrosion_likelihood', 0.0)
    
    if severity == "Critical":
        recommendations.append("Schedule immediate on-site inspection by qualified personnel")
        if crack_likelihood > 0.7:
            recommendations.append("Conduct detailed crack inspection and structural assessment")
        if corrosion_likelihood > 0.7:
            recommendations.append("Perform corrosion assessment and determine remediation requirements")
        recommendations.append("Document all findings and create remediation plan")
        recommendations.append("Consider temporary shutdown if safety concerns exist")
    elif severity == "Needs Attention":
        recommendations.append("Schedule follow-up inspection within 30 days")
        if crack_likelihood > 0.3:
            recommendations.append("Monitor crack development and document progression")
        if corrosion_likelihood > 0.3:
            recommendations.append("Apply protective coating or treatment to prevent further corrosion")
        recommendations.append("Update maintenance records with current condition")
    else:
        recommendations.append("Continue with regular maintenance schedule")
        recommendations.append("Re-inspect during next scheduled maintenance cycle")
        recommendations.append("Maintain current preventive maintenance practices")
    
    return recommendations
