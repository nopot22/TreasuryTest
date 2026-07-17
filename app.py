import streamlit as st
import pandas as pd
import easyocr as eo
from rapidfuzz import fuzz
import re
import cv2
import numpy as np

# Initialize and cache the EasyOCR reader
@st.cache_resource
def load_ocr_reader():
    return eo.Reader(['en'])

reader = load_ocr_reader()
threshold = 90.0

def image_reader(uploaded_label):
    image_bytes = uploaded_label.read()
    
    result = reader.readtext(
    image_bytes,
    decoder='beamsearch',      # More accurate than greedy (default)
    beamWidth=10,
    text_threshold=0.6,        # Lower to catch fainter text
    low_text=0.3,
    link_threshold=0.4,
    mag_ratio=1.5,             # Helps with smaller text on labels
    canvas_size=3000,          # Larger for detailed labels
    contrast_ths=0.1,          # Auto-adjust low contrast areas
    adjust_contrast=0.5
)
    
    result_text = "".join([text for (_, text, _) in result])
    return result_text

def normalize_for_search(text):
    """Strip OCR noise to make matches more consistent."""
    text = re.sub(r'\s+', ' ', text)  # Collapse multiple spaces/newlines
    text = re.sub(r"[^\w\s%/\.\(\)-]", "", text)  # Keep letters, numbers, and basic symbols
    return text.strip()

def verify_app_fields(df, result_text, threshold=90.0):
    normalized_result_text = normalize_for_search(result_text)

    app_data_dict = df.iloc[0].to_dict()

    results = {}

    for field_name, expected_value in app_data_dict.items():
        expected_value = str(expected_value)
        score = fuzz.partial_ratio(expected_value, normalized_result_text)

        results[field_name] = {
            "expected": expected_value,
            "similarity_score": round(score, 1),
            "passed": score >= threshold
        }
    return results

# ==================================================================


st.title("🛡️ TTB Label Verification Portal")

if "uploader_version" not in st.session_state:
    st.session_state.uploader_version = 0

single_app_key = f"single_app_{st.session_state.uploader_version}"
single_label_key = f"single_label_{st.session_state.uploader_version}"
batch_app_key = f"batch_app_{st.session_state.uploader_version}"
batch_label_key = f"batch_label_{st.session_state.uploader_version}"

tab1, tab2 = st.tabs(["Single", "Batch"])

# ==================== TAB 1: SINGLE VERIFICATION ====================
with tab1:
    st.header('Single Application Verification')

    # Place the two uploaders side-by-side
    col_upload1, col_upload2 = st.columns(2)
    with col_upload1:
        uploaded_app = st.file_uploader("Choose application file", type=["json"], key=single_app_key, accept_multiple_files=False)
    with col_upload2:
        uploaded_label = st.file_uploader("Choose application photo", type=["png", "jpg", "jpeg"], key=single_label_key, accept_multiple_files=False)

    if uploaded_app and uploaded_label:
        df = pd.read_json(uploaded_app)
        app_count = len(df)

        if app_count > 1:
            st.error("Error! Multiple applications detected please select 'Batch'")
        else:
            brand_name = df['brand_name'].item().casefold().strip().replace(" ", "")
            class_type = df['class_type'].item().casefold().strip().replace(" ", "")

            app_name = brand_name + "_" + class_type

            label_name = uploaded_label.name.split(".")

            if app_name != label_name[0]:
                st.warning(f"⚠️ Filename mismatch: Expected '{app_name}', got '{label_name[0]}'")

            else:

                with st.spinner("Processing label text locally..."):
                    result_text = image_reader(uploaded_label)
                    results = verify_app_fields(df, result_text, threshold)
                    
                average_score = sum(item["similarity_score"] for item in results.values()) / len(results)
                
                if average_score > threshold:
                    st.success("🎉 Success! Application passed inspection.")
                    col1, col2 = st.columns(2)
                    with col1:
                        vertical_df = df.T
                        vertical_df.columns = ["Expected Value"]
                        st.table(vertical_df)
                    with col2:
                        st.image(uploaded_label)
                else:
                    st.error("❌ Error! Application did not pass inspection.")
                    col1, col2 = st.columns(2)
                    with col1:
                        verif_rows = []
                        for k, v in results.items():
                            verif_rows.append({
                                "Field": k,
                                "Expected": v["expected"],
                                "Similarity": f"{v['similarity_score']}%",
                                "Status": "✅ PASS" if v["passed"] else "🚨 FAIL"
                            })
                        st.table(pd.DataFrame(verif_rows).set_index("Field"))
                    with col2:
                        st.image(uploaded_label)
                        
            if st.button("Clear and Start Next Application", key="btn_clear_single"):
                    st.session_state.uploader_version += 1
                    st.rerun()

# ==================== TAB 2: BATCH VERIFICATION ====================
with tab2:
    st.header('Batch Application Verification')
    st.info("💡 Drop multiple JSON applications and label images. The system matches them by naming convention (e.g., 'brandname_classtype.json' matches 'brandname_classtype.jpg').")

    col_files1, col_files2 = st.columns(2)
    with col_files1:
        uploaded_app_batch = st.file_uploader(
            "Choose application file(s)", 
            type=["json"], 
            key=batch_app_key, 
            accept_multiple_files=True
        )
    with col_files2:
        uploaded_label_batch = st.file_uploader(
            "Choose application photo(s)", 
            type=["png", "jpg", "jpeg"], 
            key=batch_label_key, 
            accept_multiple_files=True
        )
    
    if uploaded_app_batch and uploaded_label_batch:
        # 1. Store images in a dictionary keyed by their lowercase base filename
        image_pool = {}
        for img_file in uploaded_label_batch:
            base_name = img_file.name.rsplit(".", 1)[0].lower().strip()
            image_pool[base_name] = img_file

        # 2. Extract and match records from uploaded JSON files
        matched_records = {}
        
        for app_file in uploaded_app_batch:
            try:
                # Read individual JSON into a DataFrame
                batch_df = pd.read_json(app_file)
                
                # Check rows
                for idx, row in batch_df.iterrows():
                    # Create a temporary single-row DataFrame to match verify_app_fields' signature
                    single_row_df = pd.DataFrame([row])
                    row_dict = row.to_dict()
                    
                    # Naming matching logic
                    brand_clean = str(row_dict.get('brand_name', '')).casefold().strip().replace(" ", "")
                    class_clean = str(row_dict.get('class_type', '')).casefold().strip().replace(" ", "")
                    target_key = f"{brand_clean}_{class_clean}"
                    
                    if target_key in image_pool:
                        matched_records[target_key] = {
                            "df": single_row_df,
                            "image_file": image_pool[target_key],
                            "brand_name": row_dict.get('brand_name', 'Unknown')
                        }
                    else:
                        st.warning(f"⚠️ Found application data for '{row_dict.get('brand_name')}' ({target_key}), but no matching image was uploaded.")
            except Exception as e:
                st.error(f"Could not parse JSON file {app_file.name}: {e}")

        # 3. Process matches if found
        if matched_records:
            st.success(f"Successfully matched **{len(matched_records)}** application pairs!")
            
            if st.button("⚡ Run Batch Compliance Verification", key="run_batch"):
                batch_results = []
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                for index, (key, item) in enumerate(matched_records.items()):
                    status_text.text(f"Processing {index + 1}/{len(matched_records)}: {item['brand_name']}...")
                    
                    # Reset pointer to start of file so we can read it safely
                    item["image_file"].seek(0)
                    
                    # Read image and run OCR
                    ocr_text = image_reader(item["image_file"])
                    
                    # Validate using your cached/exact verify_app_fields function
                    field_results = verify_app_fields(item["df"], ocr_text, threshold)
                    
                    # Compute average score
                    avg_score = sum(val["similarity_score"] for val in field_results.values()) / len(field_results)
                    passed = avg_score > threshold
                    
                    batch_results.append({
                        "Application Key": key,
                        "Brand Name": item["brand_name"],
                        "Average Match Score": f"{avg_score:.1f}%",
                        "Status": "✅ PASS" if passed else "🚨 FAIL",
                        "detailed_results": field_results,
                        "image": item["image_file"],
                        "df": item["df"]
                    })
                    
                    progress_bar.progress((index + 1) / len(matched_records))
                
                status_text.text("Batch verification complete!")
                st.session_state.batch_audit_results = batch_results

            # 4. Display results summary and details selection
            if "batch_audit_results" in st.session_state:
                st.write("### Batch Audit Summary")
                summary_df = pd.DataFrame(st.session_state.batch_audit_results)[[
                    "Brand Name", "Average Match Score", "Status"
                ]]
                st.dataframe(summary_df)
                
                st.write("### 🔍 Detailed Inspection")
                inspect_app = st.selectbox(
                    "Select an application to inspect closer:",
                    options=[res["Brand Name"] for res in st.session_state.batch_audit_results]
                )
                
                # Grab selected record
                selected_record = next(res for res in st.session_state.batch_audit_results if res["Brand Name"] == inspect_app)
                
                col_det1, col_det2 = st.columns(2)
                with col_det1:
                    st.write(f"#### Field Comparison ({selected_record['Status']})")
                    details_table = []
                    for field, metrics in selected_record["detailed_results"].items():
                        details_table.append({
                            "Field": field,
                            "Expected": metrics["expected"],
                            "Similarity": f"{metrics['similarity_score']}%",
                            "Status": "✅ PASS" if metrics["passed"] else "🚨 FAIL"
                        })
                    st.table(pd.DataFrame(details_table).set_index("Field"))
                with col_det2:
                    # Reset pointer again so the image displays correctly on screen
                    selected_record["image"].seek(0)
                    st.image(selected_record["image"], caption="Label Artwork")

        if st.button("Clear Batch and Reset", key="btn_clear_batch"):
                if "batch_audit_results" in st.session_state:
                    del st.session_state.batch_audit_results
                st.session_state.uploader_version += 1
                st.rerun()