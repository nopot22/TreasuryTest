# Documentation: TTB Label Verification Portal

## 1. Approach & System Architecture
The portal is designed as a lightweight, locally run compliance engine aimed at reducing manual review bottlenecks. The technical pipeline executes in four stages:
```mermaid
flowchart TD
    A[User Input: JSON & Image] --> B[Dynamic Filename Matching]
    B -->|Verifies Alignment & Builds Batch Pool| C[Advanced Local OCR]
    C -->|High-Accuracy EasyOCR Parameter Extraction| D[Text Normalization]
    D -->|Regex Cleaning & Whitespace Stripping| E[Fuzzy Substring Search]
    E -->|RapidFuzz Partial Matching Against Keys| F[Scannable Agent UI]
    F -->|Transposed Vertical Layout for Quick Review| G([End Audit])
```
### Key Methodologies
*   **Flattened Character Pipeline:** Rather than attempting to map text fragments to structural bounding boxes—which breaks when label layouts shift—the architecture flattens all extracted OCR tokens into a singular string.
*   **Fuzzy Substring Localization:** Evaluation relies on localized substring matching. This allows the portal to find short target sequences (e.g., brand names) or long blocks (e.g., government warnings) inside a dense OCR dump without penalizing scores for unrelated text.
*   **Dynamic Batch Association:** In batch mode, the system constructs an in-memory dictionary pool of images keyed by a normalized string (`brandname_classtype`). It then processes the uploaded JSON files sequentially, matching records against the pool automatically. This eliminates errors caused by out-of-order multi-file uploads.

---

## 2. Tools & Technologies Used
The solution relies completely on open-source Python libraries to keep data processing local, secure, and free from external API costs:

*   **Streamlit (v1.x):** Powers the responsive, tabbed frontend dashboard. It utilizes `st.session_state` and dynamic element keys to handle state management and widget resets cleanly.
*   **EasyOCR:** Leverages a deep learning-based OCR engine. It is wrapped in Streamlit's `@st.cache_resource` decorator to load the model weights into memory exactly once, preventing significant performance degradation during app reruns.
*   **RapidFuzz:** Utilizes Levenshtein-distance calculations optimized in C++. The system specifically leverages `fuzz.partial_ratio` to run substring inspections.
*   **Pandas:** Manages incoming unstructured JSON datasets, isolates records, and performs matrix transposition (`.T`) to reorient horizontal rows into scannable vertical data tables.
*   **Regex (`re`):** Provides precise character filtering to strip non-standard punctuation and collapse erratic line breaks introduced by the OCR engine.

---

## 3. Configuration & Optimization Settings

### OCR Engine Parameter Tuning
To capture curved text, stylized fonts, and varying contrasts on physical alcohol labels, the `image_reader` bypasses greedy decoding in favor of an optimized configuration:

| Parameter | Value | Purpose |
| :--- | :--- | :--- |
| `decoder` | `'beamsearch'` | Evaluates multiple character paths over a width of 10 for higher accuracy. |
| `text_threshold` | `0.6` | Lowers the confidence barrier slightly to accept faint or stylized text. |
| `mag_ratio` | `1.5` | Automatically scales images up to catch fine print (e.g., net contents or ABV). |
| `canvas_size` | `3000` | Avoids downsampling large label uploads, preserving fine font features. |
| `contrast_ths` & `adjust_contrast` | `0.1` & `0.5` | Automatically balances low-contrast or shadows on glossy labels. |

### Text Normalization Pipeline
Before text is compared, the `normalize_for_search` function runs the following clean-up sequence:
1. Converted entirely to lowercase.
2. Multiple spaces and newlines collapsed via `re.sub(r'\s+', ' ', text)`.
3. Noise characters removed, retaining only alphanumeric values and crucial label notation characters: `%`, `/`, `.`, `(`, `)`, `-`.

---

## 4. Engineering Assumptions Made

*   **Naming Conventions:** It is assumed that compliance agents or importers name their files systematically using a `brandname_classtype.ext` convention. The single verification system triggers a warning if filenames do not match, while the batch tab relies strictly on this convention to link records.
*   **JSON Shape Stability:** The application assumes incoming JSON files will consistently feature standard metadata fields (e.g., `brand_name`, `class_type`). To maintain resilience against structural deviations, the backend dynamically maps any row-level dictionary payload directly to the validation engine.
*   **Unified Evaluation Threshold:** A baseline fuzzy threshold of `90.0` is enforced across all fields. This assumes a strict standard where slight OCR typos are tolerated, but omitted words or incorrect data points will trigger a review status.
*   **Local Hardware Availability:** It is assumed the server environment has adequate RAM to run localized PyTorch models (EasyOCR). For headless server deployments (like Streamlit Cloud), the environment configuration assumes the deployment uses `opencv-python-headless` to bypass graphical desktop driver dependencies.