import streamlit as st
import pandas as pd
import pydeck as pdk
import html as htmllib
from pathlib import Path

st.set_page_config(page_title="Airbnb Value Score", layout="wide", initial_sidebar_state="collapsed")

COLORS = {"Hidden gem": "#10b981", "Fair": "#9ca3af", "Overpriced": "#ef4444"}

head_left, head_right = st.columns([6, 1.3])
with head_right:
    with st.container(key="theme_toggle"):
        is_dark = st.toggle("Dark mode", value=False, key="dark_mode")
accent = "#f97316"

DARK_CSS = """
.stApp, [data-testid="stAppViewContainer"] {background: #1f1f1f !important;}
[data-testid="stHeader"] {background: transparent !important;}
.stApp, .stApp p, .stApp label, .stApp span, .stApp h1, .stApp h2, .stApp h3, .stApp li,
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"] {color: #f2f2f2 !important;}
[data-testid="stSlider"] [data-testid="stSliderThumbValue"], [data-testid="stSlider"] [data-testid="stTickBarMin"],
[data-testid="stSlider"] [data-testid="stTickBarMax"] {color: #f97316 !important;}
div[data-baseweb="select"] input, div[data-baseweb="select"] div, .react-aria-ComboBox input, .react-aria-ComboBox button {color: #f2f2f2 !important;}
div[data-baseweb="popover"] *, ul[role="listbox"], ul[role="listbox"] li {background-color: #2b2b2b !important; color: #f2f2f2 !important;}
ul[role="listbox"] li:hover {background-color: #3a3a3a !important;}
[data-testid="stExpander"], [data-testid="stExpander"] details {background: transparent !important; border-color: rgba(128,128,128,0.35) !important;}
[data-testid="stAlert"] {background: rgba(255,255,255,0.06) !important;}
[data-testid="stMultiSelectDropdown"], [data-testid="stSelectboxVirtualDropdown"] {background: #2b2b2b !important;}
[role="option"], [role="option"] * {color: #f2f2f2 !important;}
[role="option"]:hover {background: #3a3a3a !important;}
input::placeholder {color: #9a9a9a !important; opacity: 1 !important;}
"""

st.markdown(
    f"""
    <style>
    .block-container {{padding-top: 4.5rem; max-width: 1200px;}}
    .st-key-theme_toggle {{display: flex; justify-content: flex-end; padding-top: 1.2rem;}}
    h1 {{font-weight: 800; letter-spacing: -0.5px;}}

    .cards {{display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 8px 0 20px 0;}}
    @media (max-width: 800px) {{.cards {{grid-template-columns: repeat(2, 1fr);}}}}
    .card {{
        position: relative;
        background: rgba(128,128,128,0.08);
        border: 1px solid rgba(128,128,128,0.15);
        border-radius: 14px;
        padding: 14px 18px;
        transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease;
    }}
    .card:hover {{
        transform: translateY(-4px);
        border-color: {accent};
        box-shadow: 0 10px 28px rgba(0,0,0,0.18);
    }}
    .card .lbl {{font-size: 0.85rem; opacity: 0.7;}}
    .card .val {{font-size: 2.1rem; font-weight: 500; line-height: 1.3;}}
    .card::after {{
        content: attr(data-tip);
        position: absolute; left: 0; right: 0; bottom: calc(100% + 8px);
        background: #111; color: #fff; font-size: 0.8rem; line-height: 1.35;
        padding: 8px 12px; border-radius: 10px;
        opacity: 0; pointer-events: none; transition: opacity .15s ease; z-index: 50;
    }}
    .card:hover::after {{opacity: 1;}}

    .tbl {{max-height: 440px; overflow: auto; border: 1px solid rgba(128,128,128,0.25); border-radius: 14px;}}
    .tbl table {{width: 100%; border-collapse: collapse; font-size: 0.88rem;}}
    .tbl th {{position: sticky; top: 0; text-align: left; padding: 10px 12px; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.06em; background: rgba(128,128,128,0.18); backdrop-filter: blur(10px);}}
    .tbl td {{padding: 9px 12px; border-top: 1px solid rgba(128,128,128,0.15);}}
    .tbl tr:hover td {{background: rgba(249,115,22,0.10);}}
    .tbl .dot {{display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 8px;}}
    .st-key-filters {{
        background: rgba(255,255,255,0.06);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(128,128,128,0.25);
        border-radius: 18px;
        padding: 18px 18px 20px 18px;
    }}
    .st-key-filters label p {{font-size: 0.78rem; opacity: 0.7; text-transform: uppercase; letter-spacing: 0.06em;}}
    .st-key-filters .react-aria-ComboBox > div,
    .st-key-filters div[data-baseweb="select"] > div,
    .st-key-filters div[data-baseweb="input"] > div {{
        background: transparent !important;
        border: 1px solid rgba(128,128,128,0.3) !important;
        border-radius: 10px;
    }}
    .st-key-filters span[data-baseweb="tag"] {{
        background: rgba(128,128,128,0.22) !important;
        color: inherit !important;
        border-radius: 8px;
    }}
    {DARK_CSS if is_dark else ''}
    </style>
    """,
    unsafe_allow_html=True,
)


def to_rgb(hex_color):
    h = hex_color.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)] + [225]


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
    df["name"] = df["name"].fillna("Listing")
    df["vs_expected_pct"] = (df["price"] / df["expected_price"] - 1) * 100
    df["rgb"] = df["label"].map(lambda x: to_rgb(COLORS[x]))
    df["price_txt"] = df["price"].round().astype(int).map("${:,}".format)
    df["expected_txt"] = df["expected_price"].round().astype(int).map("${:,}".format)
    df["rating_txt"] = df["review_scores_rating"].map(lambda x: f"{x:.2f}" if pd.notna(x) else "no rating")
    df["gap_txt"] = df["vs_expected_pct"].map("{:+.0f}%".format)
    return df


df = load_data()

with head_left:
    st.title("Airbnb Value Score")
    st.caption("San Diego listings labeled as Hidden gem, Fair or Overpriced by comparing the real price with the expected price and review quality.")

cards = st.container()

left, right = st.columns([1, 2.6], gap="large")

with left:
    with st.container(key="filters"):
        labels = st.multiselect("Label", list(COLORS), default=["Hidden gem"])
        rooms = st.multiselect("Room type", sorted(df["room_type"].unique()), placeholder="All room types")
        max_price = int(df["price"].quantile(0.99))
        price = st.slider("Price per night ($)", 0, max_price, (0, max_price))
        guests = st.slider("Guests (at least)", 1, int(df["accommodates"].max()), 1)
        hoods = st.multiselect("Neighborhood", sorted(df["neighbourhood_cleansed"].unique()), placeholder="All neighborhoods")
        legend = "".join(
            f'<div style="display:flex;align-items:center;margin-bottom:6px;">'
            f'<span style="width:12px;height:12px;border-radius:3px;background:{c};display:inline-block;margin-right:8px;"></span>{name}</div>'
            for name, c in COLORS.items()
        )
        st.markdown(legend, unsafe_allow_html=True)

mask = (
    df["label"].isin(labels)
    & df["price"].between(*price)
    & (df["accommodates"] >= guests)
)
if rooms:
    mask &= df["room_type"].isin(rooms)
if hoods:
    mask &= df["neighbourhood_cleansed"].isin(hoods)
view = df[mask]

counts = df["label"].value_counts()
card_data = [
    ("Listings", f"{len(df):,}", "All San Diego listings in the data."),
    ("Hidden gems", f"{counts.get('Hidden gem', 0):,}", "Priced well below the expected price and well reviewed."),
    ("Overpriced", f"{counts.get('Overpriced', 0):,}", "Priced clearly above the expected price, with weak or no review support."),
    ("Match your filters", f"{len(view):,}", "Listings that match the filters on the left."),
]
with cards:
    html = "".join(
        f'<div class="card" data-tip="{tip}"><div class="lbl">{lbl}</div><div class="val">{val}</div></div>'
        for lbl, val, tip in card_data
    )
    st.markdown(f'<div class="cards">{html}</div>', unsafe_allow_html=True)

with right:
    if view.empty:
        st.info("No listings match these filters. Try widening them.")
    else:
        layer = pdk.Layer(
            "ScatterplotLayer",
            data=view[["longitude", "latitude", "rgb", "name", "label", "neighbourhood_cleansed",
                       "price_txt", "expected_txt", "gap_txt", "rating_txt", "accommodates"]],
            get_position="[longitude, latitude]",
            get_fill_color="rgb",
            get_radius=60,
            radius_min_pixels=4,
            radius_max_pixels=12,
            pickable=True,
            auto_highlight=True,
        )
        deck = pdk.Deck(
            layers=[layer],
            initial_view_state=pdk.ViewState(
                latitude=float(df["latitude"].median()),
                longitude=float(df["longitude"].median()),
                zoom=10,
            ),
            map_style="dark" if is_dark else "light",
            tooltip={
                "html": "<b>{name}</b><br/>{label} · {neighbourhood_cleansed}<br/>"
                        "Price: {price_txt} (expected {expected_txt}, {gap_txt})<br/>"
                        "Rating: {rating_txt} · {accommodates} guests",
                "style": {"backgroundColor": "#111111", "color": "white", "fontSize": "12px", "borderRadius": "8px"},
            },
        )
        st.pydeck_chart(deck, height=560)

if not view.empty:
    st.subheader("Best deals first")
    top = view.sort_values("vs_expected_pct").head(50)
    rows = ""
    for r in top.itertuples():
        rating = f"{r.review_scores_rating:.2f}" if pd.notna(r.review_scores_rating) else "-"
        dot = f'<span class="dot" style="background:{COLORS[r.label]}"></span>'
        rows += (
            f"<tr><td>{htmllib.escape(str(r.name))}</td><td>{htmllib.escape(str(r.neighbourhood_cleansed))}</td>"
            f"<td>{htmllib.escape(str(r.room_type))}</td><td>{r.accommodates}</td>"
            f"<td>{r.price_txt}</td><td>{r.expected_txt}</td><td>{r.gap_txt}</td>"
            f"<td>{rating}</td><td>{dot}{r.label}</td></tr>"
        )
    heads = ["Listing", "Neighborhood", "Room type", "Guests", "Price", "Expected", "vs expected", "Rating", "Label"]
    head_html = "".join(f"<th>{h}</th>" for h in heads)
    st.markdown(
        f'<div class="tbl"><table><thead><tr>{head_html}</tr></thead><tbody>{rows}</tbody></table></div>',
        unsafe_allow_html=True,
    )

with st.expander("How the labels work"):
    st.write(
        "A Random Forest predicts what each listing should cost from its size, room type, "
        "amenities and location. The gap between the real and expected price is combined with "
        "review quality (star rating and review sentiment). A Hidden gem is clearly cheaper than "
        "expected and well reviewed. An Overpriced listing costs clearly more than expected and "
        "has weak or no review support."
    )
