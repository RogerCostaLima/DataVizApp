import pandas as pd
import streamlit as st
from pygwalker.api.streamlit import StreamlitRenderer

st.set_page_config(layout="wide")

st.title("📊 PyGWalker + Streamlit Data Explore")

df = pd.read_csv("data.csv")

renderer = StreamlitRenderer(df)
renderer.explorer()