#!/usr/bin/env python3
"""
Streamlit demo app for on-device AI inspection assistant.
"""

import streamlit as st
from PIL import Image
import io
from datetime import datetime

from inspection_pipeline import (
    load_image_from_bytes,
    preprocess_for_ocr,
    preprocess_for_defect_detection,
    extract_text_and_fields,
    analyze_defects,
    generate_report
)


# Page configuration
st.set_page_config(
    page_title="Inspection Assistant",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Professional form styling
st.markdown("""
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Form styling */
    .stForm {
        border: 2px solid #e0e0e0;
        border-radius: 8px;
        padding: 20px;
        background-color: #fafafa;
    }
    
    .inspection-section {
        background-color: white;
        border: 1px solid #ddd;
        border-radius: 4px;
        padding: 15px;
        margin: 10px 0;
    }
    
    .form-field {
        margin-bottom: 15px;
    }
    
    h2 {
        color: #1f4e79;
        border-bottom: 2px solid #1f4e79;
        padding-bottom: 5px;
    }
    
    h3 {
        color: #2c5f8d;
        margin-top: 20px;
    }
    </style>
""", unsafe_allow_html=True)


def process_image(image_bytes: bytes, filename: str) -> dict:
    """
    Process a single image through the full inspection pipeline.
    
    Args:
        image_bytes: Bytes of the uploaded image
        filename: Original filename
    
    Returns:
        dict: Results containing OCR, defects, and report
    """
    try:
        # Load image
        image = load_image_from_bytes(image_bytes)
        if image is None:
            return {'success': False, 'error': 'Could not load image'}
        
        # Preprocess
        ocr_image = preprocess_for_ocr(image)
        defect_preprocessed = preprocess_for_defect_detection(image)
        
        # Extract OCR
        ocr_results = extract_text_and_fields(ocr_image)
        
        # Analyze defects
        # defect_preprocessed is a dict with 'edges' and 'original'
        defect_results = analyze_defects(
            defect_preprocessed['edges'],
            defect_preprocessed['original']
        )
        
        # Generate report
        report_data = {
            'image_label': filename,
            'ocr': ocr_results,
            'defects': defect_results
        }
        report_text = generate_report(report_data)
        
        return {
            'success': True,
            'ocr': ocr_results,
            'defects': defect_results,
            'report': report_text
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


def main():
    """Main Streamlit application."""
    
    # Header
    st.markdown("""
    <div style="text-align: center; padding: 20px; background-color: #1f4e79; color: white; border-radius: 8px; margin-bottom: 20px;">
        <h1 style="color: white; margin: 0;">EQUIPMENT INSPECTION REPORT</h1>
        <p style="color: #b3d9ff; margin: 5px 0 0 0;">Field Inspection Form</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Inspector Information Section
    with st.form("inspection_form"):
        st.markdown("### 📋 Inspector Information")
        col1, col2, col3 = st.columns(3)
        with col1:
            inspector_name = st.text_input("Inspector Name *", placeholder="Enter your name")
        with col2:
            inspection_date = st.date_input("Inspection Date *")
        with col3:
            inspection_time = st.time_input("Inspection Time *")
        
        location = st.text_input("Location/Site *", placeholder="Building, Floor, Room, etc.")
        
        st.divider()
        
        # File uploader
        st.markdown("### 📸 Inspection Photos")
        uploaded_files = st.file_uploader(
            "Upload inspection photos",
            type=['jpg', 'jpeg', 'png'],
            accept_multiple_files=True,
            help="Upload photos - the form will auto-fill based on image analysis"
        )
        
        submitted = st.form_submit_button("🔍 Analyze & Auto-Fill Form", type="primary")
    
    if submitted and uploaded_files:
        # Process all images first
        all_results = []
        for uploaded_file in uploaded_files:
            file_bytes = uploaded_file.read()
            if len(file_bytes) == 0:
                st.error(f"❌ {uploaded_file.name} is empty or could not be read")
                continue
                
            with st.spinner(f"🔍 Analyzing {uploaded_file.name}..."):
                try:
                    results = process_image(file_bytes, uploaded_file.name)
                    if results.get('success'):
                        results['filename'] = uploaded_file.name
                        results['image_bytes'] = file_bytes
                        all_results.append(results)
                        
                        # Show quick success message
                        ocr = results.get('ocr', {})
                        defects = results.get('defects', {})
                        st.success(f"✅ {uploaded_file.name}: Found {len(ocr.get('serial_numbers', []))} serials, {len(ocr.get('labels', []))} labels, Severity: {defects.get('severity', 'Unknown')}")
                    else:
                        error_msg = results.get('error', 'Unknown error')
                        st.error(f"❌ Failed to process {uploaded_file.name}: {error_msg}")
                        st.exception(Exception(error_msg))  # Show full error
                except Exception as e:
                    st.error(f"❌ Exception processing {uploaded_file.name}: {str(e)}")
                    st.exception(e)  # Show full traceback
        
        if not all_results:
            st.error("❌ No images were successfully processed. Please check the errors above.")
            return
        
        # Use first image for main form
        main_result = all_results[0]
        
        st.success("✅ **Image analyzed successfully!** Form auto-filled below based on image analysis.")
        st.divider()
        
        # EQUIPMENT IDENTIFICATION SECTION
        st.markdown("---")
        st.markdown("### 🔍 Equipment Identification")
        
        col_img, col_info = st.columns([1, 1.5], gap="large")
        
        with col_img:
            st.markdown("**Inspection Photo**")
            image = Image.open(io.BytesIO(main_result['image_bytes']))
            st.image(image, width=None)
        
        with col_info:
            ocr = main_result['ocr']
            
            # Equipment ID / Serial Number (AUTO-FILLED)
            st.markdown("**Equipment Serial Number / ID:** *(Auto-filled from image)*")
            serial_numbers = ocr.get('serial_numbers', [])
            if serial_numbers:
                serial_display = " | ".join(serial_numbers)
                st.markdown(f'<div style="background-color: #e8f4f8; padding: 10px; border-radius: 4px; border-left: 4px solid #1f4e79; font-size: 16px; font-weight: bold;">{serial_display}</div>', unsafe_allow_html=True)
            else:
                st.warning("⚠️ No serial numbers detected in image. Check image quality or enter manually.")
                st.text_input("Serial Number", value="", key="serial_manual", help="Enter serial number manually if not detected")
            
            # Equipment Details (AUTO-FILLED)
            st.markdown("**Equipment Details:** *(Auto-filled from image)*")
            equipment_info = {}
            model_found = False
            mfg_found = False
            pressure_found = False
            
            labels = ocr.get('labels', [])
            if labels:
                for label in ocr['labels']:
                    if 'MODEL' in label.upper():
                        model_val = label.replace('MODEL', '').strip()
                        if model_val:
                            equipment_info['Model'] = model_val
                            model_found = True
                    elif any(brand in label.upper() for brand in ['LOREX', 'SIEMENS', 'ABB', 'GENERAL', 'ELECTRIC', 'HONEYWELL', 'EMERSON']):
                        equipment_info['Manufacturer'] = label
                        mfg_found = True
                    elif 'PSI' in label.upper() or 'PRESSURE' in label.upper():
                        equipment_info['Pressure Rating'] = label
                        pressure_found = True
                    elif not model_found and not mfg_found and not pressure_found:
                        # Store other info
                        if 'Other Info' not in equipment_info:
                            equipment_info['Other Info'] = label
                        else:
                            equipment_info['Other Info'] += f", {label}"
            
            # Display auto-filled fields
            for key, value in equipment_info.items():
                st.text_input(key, value=value, key=f"eq_{key}", disabled=True)
            
            if not model_found:
                st.text_input("Model/Type", value="", key="model_manual", help="Enter model if not detected")
            if not mfg_found:
                st.text_input("Manufacturer", value="", key="mfg_manual", help="Enter manufacturer if not detected")
            
            # Show raw OCR text for debugging (collapsible)
            with st.expander("🔍 Debug: Raw OCR Text"):
                raw_text = ocr.get('raw_text', 'No text extracted')
                st.text_area("Raw OCR Output", value=raw_text[:1000] if len(raw_text) > 1000 else raw_text, height=150, disabled=True)
                st.caption(f"Total characters: {len(raw_text)}")
        
        # VISUAL CONDITION ASSESSMENT (AUTO-FILLED)
        st.markdown("---")
        st.markdown("### ✅ Visual Condition Assessment *(Auto-filled from image analysis)*")
        
        defects = main_result['defects']
        
        # Condition Ratings
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**Crack Assessment**")
            crack_score = defects['crack_likelihood']
            if crack_score < 0.3:
                condition = "✅ Good"
                color = "green"
            elif crack_score < 0.7:
                condition = "⚠️ Fair"
                color = "orange"
            else:
                condition = "❌ Poor"
                color = "red"
            
            st.markdown(f'<div style="text-align: center; padding: 15px; background-color: #f0f0f0; border-radius: 4px;"><h3 style="color: {color}; margin: 0;">{condition}</h3><p style="margin: 5px 0 0 0;">Score: {crack_score:.2f}</p></div>', unsafe_allow_html=True)
            st.progress(crack_score)
        
        with col2:
            st.markdown("**Corrosion Assessment**")
            corr_score = defects['corrosion_likelihood']
            if corr_score < 0.3:
                condition = "✅ Good"
                color = "green"
            elif corr_score < 0.7:
                condition = "⚠️ Fair"
                color = "orange"
            else:
                condition = "❌ Poor"
                color = "red"
            
            st.markdown(f'<div style="text-align: center; padding: 15px; background-color: #f0f0f0; border-radius: 4px;"><h3 style="color: {color}; margin: 0;">{condition}</h3><p style="margin: 5px 0 0 0;">Score: {corr_score:.2f}</p></div>', unsafe_allow_html=True)
            st.progress(corr_score)
        
        with col3:
            st.markdown("**Overall Condition**")
            severity = defects['severity']
            if severity == "OK":
                condition = "✅ Pass"
                color = "green"
            elif severity == "Needs Attention":
                condition = "⚠️ Review"
                color = "orange"
            else:
                condition = "❌ Fail"
                color = "red"
            
            st.markdown(f'<div style="text-align: center; padding: 15px; background-color: #f0f0f0; border-radius: 4px;"><h3 style="color: {color}; margin: 0;">{condition}</h3><p style="margin: 5px 0 0 0;">{severity}</p></div>', unsafe_allow_html=True)
        
        # DEFECT CHECKLIST (AUTO-FILLED)
        st.markdown("---")
        st.markdown("### ☑️ Defect Checklist *(Auto-checked based on image analysis)*")
        
        # Auto-determine which defects are present
        cracks_detected = crack_score > 0.3
        corrosion_detected = corr_score > 0.3
        cracks_found = cracks_detected  # For report generation
        corrosion_found = corrosion_detected  # For report generation
        
        # Professional defect categories
        st.markdown("**Structural Defects:**")
        col_struct1, col_struct2 = st.columns(2)
        with col_struct1:
            st.checkbox("✓ Cracks or Fractures", value=cracks_detected, disabled=True, 
                       help=f"AI Detection: {'DETECTED' if cracks_detected else 'NOT DETECTED'} (Confidence: {crack_score:.1%})")
            st.checkbox("✓ Surface Cracking", value=cracks_detected and crack_score > 0.5, 
                       help="Visible surface cracks or hairline fractures")
            st.checkbox("✓ Structural Deformation", value=False, 
                       help="Bending, warping, or distortion of structural components")
        with col_struct2:
            st.checkbox("✓ Corrosion/Rust", value=corrosion_detected, disabled=True,
                       help=f"AI Detection: {'DETECTED' if corrosion_detected else 'NOT DETECTED'} (Confidence: {corr_score:.1%})")
            st.checkbox("✓ Pitting Corrosion", value=corrosion_detected and corr_score > 0.6,
                       help="Localized pitting or deep rust penetration")
            st.checkbox("✓ Material Degradation", value=corrosion_detected or cracks_detected,
                       help="General material wear, thinning, or deterioration")
        
        st.markdown("**Operational Defects:**")
        col_oper1, col_oper2 = st.columns(2)
        with col_oper1:
            leaks = st.checkbox("✓ Fluid Leaks", value=False,
                               help="Visible leaks, drips, or seepage of fluids")
            improper_installation = st.checkbox("✓ Improper Installation", value=False,
                                               help="Misalignment, incorrect mounting, or installation errors")
            missing_parts = st.checkbox("✓ Missing Components", value=False,
                                       help="Missing bolts, fasteners, covers, or other components")
        with col_oper2:
            loose_components = st.checkbox("✓ Loose Fasteners", value=False,
                                          help="Loose bolts, screws, or other fastening elements")
            surface_damage = st.checkbox("✓ Surface Damage", value=cracks_detected or corrosion_detected,
                                        help="Scratches, dents, gouges, or other surface imperfections")
            other_issues = st.checkbox("✓ Other Defects", value=False,
                                      help="Any other defects not covered above")
        
        # NOTES AND RECOMMENDATIONS (AUTO-FILLED)
        st.markdown("---")
        st.markdown("### 📝 Inspection Notes & Recommendations")
        
        auto_notes = defects.get('notes', '')
        st.text_area("AI-Generated Notes *(Auto-filled from image analysis)*", value=auto_notes, height=100, disabled=True)
        
        inspector_notes = st.text_area("Inspector Notes", placeholder="Add your own observations, recommendations, or action items...", height=120, 
                                      help="Optional: Add your own notes to supplement the AI analysis")
        
        # RECOMMENDED ACTION (AUTO-SELECTED)
        st.markdown("**Recommended Action:** *(Auto-selected based on severity)*")
        action_options = ["No Action Required", "Schedule Follow-up", "Immediate Repair", "Replace Equipment", "Further Investigation Needed"]
        # Auto-select based on severity
        if severity == "Critical":
            default_action = "Immediate Repair"
        elif severity == "Needs Attention":
            default_action = "Schedule Follow-up"
        else:
            default_action = "No Action Required"
        
        recommended_action = st.selectbox("Select recommended action", action_options, 
                                         index=action_options.index(default_action) if default_action in action_options else 0,
                                         help=f"Auto-selected: {default_action} based on {severity} severity")
        
        # SIGNATURE SECTION
        st.markdown("---")
        st.markdown("### ✍️ Inspector Signature")
        
        col_sig1, col_sig2 = st.columns(2)
        with col_sig1:
            inspector_signature = st.text_input("Inspector Signature", value=inspector_name, disabled=True)
        with col_sig2:
            signature_date = st.text_input("Date", value=f"{inspection_date.strftime('%Y-%m-%d')} {inspection_time.strftime('%H:%M')}", disabled=True)
        
        # DOWNLOAD REPORT
        st.markdown("---")
        
        # Generate formatted report
        formatted_report = f"""
EQUIPMENT INSPECTION REPORT
{'='*80}

INSPECTOR INFORMATION
{'-'*80}
Inspector Name: {inspector_name}
Inspection Date: {inspection_date.strftime('%Y-%m-%d')}
Inspection Time: {inspection_time.strftime('%H:%M')}
Location: {location}

EQUIPMENT IDENTIFICATION
{'-'*80}
Serial Number/ID: {', '.join(ocr['serial_numbers']) if ocr['serial_numbers'] else 'Not detected'}
Equipment Details:
{chr(10).join(f'  • {label}' for label in ocr['labels']) if ocr['labels'] else '  • Not detected'}

VISUAL CONDITION ASSESSMENT
{'-'*80}
Crack Assessment: {condition if crack_score < 0.3 else ('Fair' if crack_score < 0.7 else 'Poor')} (Score: {crack_score:.2f})
Corrosion Assessment: {condition if corr_score < 0.3 else ('Fair' if corr_score < 0.7 else 'Poor')} (Score: {corr_score:.2f})
Overall Condition: {severity}

DEFECT CHECKLIST
{'-'*80}
STRUCTURAL DEFECTS:
  {'✓' if cracks_found else '☐'} Cracks or Fractures: {'DETECTED' if cracks_found else 'NOT DETECTED'} (AI Confidence: {crack_score:.1%})
  {'✓' if (cracks_detected and crack_score > 0.5) else '☐'} Surface Cracking: {'Yes' if (cracks_detected and crack_score > 0.5) else 'No'}
  {'✓' if False else '☐'} Structural Deformation: No
  {'✓' if corrosion_found else '☐'} Corrosion/Rust: {'DETECTED' if corrosion_found else 'NOT DETECTED'} (AI Confidence: {corr_score:.1%})
  {'✓' if (corrosion_detected and corr_score > 0.6) else '☐'} Pitting Corrosion: {'Yes' if (corrosion_detected and corr_score > 0.6) else 'No'}
  {'✓' if (corrosion_detected or cracks_detected) else '☐'} Material Degradation: {'Yes' if (corrosion_detected or cracks_detected) else 'No'}

OPERATIONAL DEFECTS:
  {'✓' if leaks else '☐'} Fluid Leaks: {'Yes' if leaks else 'No'}
  {'✓' if improper_installation else '☐'} Improper Installation: {'Yes' if improper_installation else 'No'}
  {'✓' if missing_parts else '☐'} Missing Components: {'Yes' if missing_parts else 'No'}
  {'✓' if loose_components else '☐'} Loose Fasteners: {'Yes' if loose_components else 'No'}
  {'✓' if surface_damage else '☐'} Surface Damage: {'Yes' if surface_damage else 'No'}
  {'✓' if other_issues else '☐'} Other Defects: {'Yes' if other_issues else 'No'}

NOTES & RECOMMENDATIONS
{'-'*80}
AI-Generated Notes:
{auto_notes}

Inspector Notes:
{inspector_notes if inspector_notes else 'None'}

Recommended Action: {recommended_action}

INSPECTOR SIGNATURE
{'-'*80}
Inspector: {inspector_signature}
Date: {signature_date}

{'='*80}
Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        col_dl1, col_dl2 = st.columns([3, 1])
        with col_dl1:
            st.info("📄 Inspection report ready for download")
        with col_dl2:
            st.download_button(
                label="📥 Download Report",
                data=formatted_report,
                file_name=f"Inspection_Report_{inspection_date.strftime('%Y%m%d')}_{inspector_name.replace(' ', '_')}.txt",
                mime="text/plain",
            )
        
        # Show additional images if multiple uploaded
        if len(all_results) > 1:
            st.markdown("---")
            st.markdown("### 📷 Additional Photos")
            cols = st.columns(min(3, len(all_results) - 1))
            for idx, result in enumerate(all_results[1:], 1):
                with cols[(idx - 1) % len(cols)]:
                    st.image(Image.open(io.BytesIO(result['image_bytes'])), caption=result['filename'], width=None)
    
    elif submitted and not uploaded_files:
        st.error("⚠️ Please upload at least one inspection photo")
    else:
        st.info("👆 Fill in the form above and upload inspection photos to begin.")


if __name__ == "__main__":
    main()
