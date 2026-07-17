# TTB Label Verification Portal

This project is a Streamlit application for verifying whether a product label image matches the expected application data stored in a JSON file. It uses OCR to extract text from uploaded label images and compares that text against the expected values using fuzzy matching.

## What the app does

The app supports two workflows:

1. Single verification
   - Upload one JSON application file and one label image.
   - The app reads the JSON record, extracts the expected values, runs OCR on the label, and compares the OCR result against the data.
   - A pass/fail result is shown with similarity scores for each field.

2. Batch verification
   - Upload multiple JSON files and multiple label images.
   - The app matches each JSON record to a label image using the naming convention:
     - `brandname_classtype.json` matches `brandname_classtype.jpg` or `brandname_classtype.png`
   - OCR is applied to each matched label and each record is evaluated.
   - A batch summary is displayed with results for each application.

## How it works

The main flow in the app is:

1. Load a JSON file containing application data.
2. Extract key fields such as `brand_name` and `class_type`.
3. Upload a label image.
4. Run OCR with EasyOCR.
5. Normalize the OCR output to reduce noise.
6. Compare extracted text against expected values using RapidFuzz.
7. Show a pass/fail report and similarity scores.

## Input format

### JSON application file
The JSON file should contain one or more records with fields such as:

- `brand_name`
- `class_type`
- other application fields to compare against OCR output

### Label image
The uploaded image should be a photo of the product label in one of these formats:

- `.png`
- `.jpg`
- `.jpeg`

## Requirements

Install the following Python packages:

- streamlit
- pandas
- easyocr
- rapidfuzz
- opencv-python
- numpy

## Setup

From the project folder, install the dependencies:

```bash
pip install streamlit pandas easyocr rapidfuzz opencv-python numpy
```

## Run the app

Start the Streamlit app with:

```bash
streamlit run app.py
```

## Notes

- The OCR step is tuned for label-style images and uses a more aggressive OCR configuration to improve recognition.
- The matching logic uses a fuzzy similarity threshold of 90.0 by default.
- The app normalizes whitespace and removes some punctuation before comparison to reduce OCR noise.
- Batch matching depends on the uploaded file names following the expected naming convention.

## Project files

- [app.py](app.py) - Main Streamlit app implementing the full single and batch verification workflow.
