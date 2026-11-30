import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="Airbnb Value Score", page_icon="🏡", layout="wide")

COLORS = {"Hidden gem": "#10b981", "Fair": "#9ca3af", "Overpriced": "#ef4444"}

st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem; max-width: 1200px;}
    h1 {font-weight: 800; letter-spacing: -0.5px;}
    div[data-testid="stMetric"] {
        background: rgba(128,128,128,0.08);
        border-radius: 14px;
        padding: 14px 18px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data():
    path = Path(__file__).parent / "data" / "processed" / "listings_labeled.csv"
    cols = [
        "id", "name", "price", "room_type", "accommodates", "bedrooms",
        "neighbourhood_cleansed", "review_scores_rating", "avg_sentiment",
        "expected_price", "label", "latitude", "longitude",
    ]
    df = pd.read_csv(path, usecols=cols)
    df = df.dropna(subset=["price", "expected_price", "label", "latitude", "longitude"])
    df["vs_expected_pct"] = (df["price"] / df["expected_price"] - 1) * 100
    df["color"] = df["label"].map(COLORS)
    return df


df = load_data()

st.title("🏡 Airbnb Value Score")
st.caption("San Diego listings labeled as Hidden gem, Fair or Overpriced by comparing the real price with the expected price and review quality.")

with st.sidebar:
    st.header("Filters")
    labels = st.multiselect("Label", list(COLORS), default=["Hidden gem"])
    rooms = st.multiselect("Room type", sorted(df["room_type"].unique()), default=list(df["room_type"].unique()))
    max_price = int(df["price"].quantile(0.99))
    price = st.slider("Price per night ($)", 0, max_price, (0, max_price))
    guests = st.slider("Guests (at least)", 1, int(df["accommodates"].max()), 1)
    hoods = st.multiselect("Neighborhood", sorted(df["neighbourhood_cleansed"].unique()))

mask = (
    df["label"].isin(labels)
    & df["room_type"].isin(rooms)
    & df["price"].between(*price)
    & (df["accommodates"] >= guests)
)
if hoods:
    mask &= df["neighbourhood_cleansed"].isin(hoods)
view = df[mask]

counts = df["label"].value_counts()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Listings", f"{len(df):,}")
c2.metric("Hidden gems", f"{counts.get('Hidden gem', 0):,}")
c3.metric("Overpriced", f"{counts.get('Overpriced', 0):,}")
c4.metric("Match your filters", f"{len(view):,}")

if view.empty:
    st.info("No listings match these filters. Try widening them.")
else:
    st.subheader("Map")
    st.map(view, latitude="latitude", longitude="longitude", color="color", size=40)
    st.caption("Green = Hidden gem, Gray = Fair, Red = Overpriced")

    st.subheader("Best deals first")
    table = (
        view.sort_values("vs_expected_pct")
        .head(50)[
            ["name", "neighbourhood_cleansed", "room_type", "accommodates",
             "price", "expected_price", "vs_expected_pct",
             "review_scores_rating", "label"]
        ]
        .rename(columns={
            "name": "Listing",
            "neighbourhood_cleansed": "Neighborhood",
            "room_type": "Room type",
            "accommodates": "Guests",
            "price": "Price",
            "expected_price": "Expected price",
            "vs_expected_pct": "vs expected",
            "review_scores_rating": "Rating",
            "label": "Label",
        })
    )
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        column_config={
            "Price": st.column_config.NumberColumn(format="$%d"),
            "Expected price": st.column_config.NumberColumn(format="$%d"),
            "vs expected": st.column_config.NumberColumn(format="%+.0f%%"),
            "Rating": st.column_config.NumberColumn(format="%.2f"),
        },
    )

with st.expander("How the labels work"):
    st.write(
        "A Random Forest predicts what each listing should cost from its size, room type, "
        "amenities and location. The gap between the real and expected price is combined with "
        "review quality (star rating and review sentiment). A Hidden gem is clearly cheaper than "
        "expected and well reviewed. An Overpriced listing costs clearly more than expected and "
        "has weak or no review support."
    )
