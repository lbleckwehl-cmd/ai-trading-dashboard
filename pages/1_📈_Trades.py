import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="Trades — Streamlit", layout="wide")
st.title("Trades")

DATA = Path(__file__).parent.parent / "data"
trades_p = DATA / "trades.csv"

if trades_p.exists():
    df = pd.read_csv(trades_p)
    st.dataframe(df, use_container_width=True, height=600)
else:
    st.warning("Keine trades.csv gefunden.")
