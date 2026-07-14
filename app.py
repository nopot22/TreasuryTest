import streamlit as st
import pandas as pd
import easyocr as eo

#reader = eo.Reader(['en'])
df = None
app_count = 0
label_count = 0
# Title of the app
st.title("My Treasury Take Home Project")

# Text output
st.write("Welcome! This app runs entirely on Python.")

tab1, tab2 = st.tabs(["Single", "Batch"])

with tab1:
    st.header('Single Application Verification')

    uploaded_app = st.file_uploader("Choose application file", type=["json"], accept_multiple_files=False)
    uploaded_label = st.file_uploader("Choose application photo", type=["png", "jpg", "jpeg"], accept_multiple_files=False)

    if uploaded_app:
        df = pd.read_json(uploaded_app)
        app_count = len(df)
        if app_count > 1:
            st.error("Error! Multiple applications detected please select 'Batch'")

    if uploaded_label:
        pass


with tab2:
    st.header('Batch Application Verification')
    uploaded_app_batch = st.file_uploader("Choose application file(s)", type=["json"], accept_multiple_files="directory")
    uploaded_label_batch = st.file_uploader("Choose application photo(s)", type=["png", "jpg", "jpeg"], accept_multiple_files="directory")
    
    if uploaded_app_batch:
        for i in uploaded_app_batch:
            st.write(i)
        df = pd.read_json(uploaded_app)
        app_count = len(df)
        label_count = len(uploaded_label)
        if app_count != label_count:
            st.warning("Authentication failed: Must have same number of applications and labels.", icon="🚨")
            st.stop()
    if uploaded_label_batch:
        pass

    
#Verification on application data and label data
#df = file_verif(uploaded_app)
#label_verif(uploaded_label)

#Making sure counts are the same




# Interactive slider widget
#age = st.slider("Select your age", 0, 100, 25)
#st.write(f"Your selected age is {app_count}")