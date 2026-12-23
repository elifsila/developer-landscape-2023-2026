"""
Shared colours, category orders and Plotly template for the whole project.

Used by the analysis notebook and the Streamlit dashboard, so every chart
speaks the same colour language:
    blue   = positive / the group we highlight
    cherry = negative
    orange = a neutral second group (no good/bad meaning)
    grey   = neutral, unsure or "everything else"
Blue and cherry were checked with a colour-vision-deficiency simulation
(deuteranopia and protanopia) and stay clearly distinguishable.
"""
import plotly.graph_objects as go
import plotly.io as pio

# --- Base colours -----------------------------------------------------------
BLUE = "#2166AC"          # positive / highlighted group
BLUE_LIGHT = "#92C5DE"    # mildly positive
CHERRY = "#A50F3E"        # negative
CHERRY_LIGHT = "#E7A3B5"  # mildly negative
ORANGE = "#E07B39"        # neutral second group
GREY = "#BBBBBB"          # neutral / unsure
GREY_LIGHT = "#DDDDDD"    # context, "all other" groups
GREY_DARK = "#555555"     # text and annotations
WHITE_MID = "#F7F7F7"     # midpoint of diverging scales

# --- Continuous scales -------------------------------------------------------
DIVERGING = [[0.0, CHERRY], [0.5, WHITE_MID], [1.0, BLUE]]   # negative <-> positive
SEQUENTIAL = [[0.0, "#EAF1F8"], [1.0, BLUE]]                 # magnitude (e.g. salary)

# --- Category orders (always the same order in every chart) ------------------
YEARS = [2023, 2024, 2025, 2026]
EXP_ORDER = ["0-2 yrs", "3-5 yrs", "6-10 yrs", "11-20 yrs", "20+ yrs"]
AGE_ORDER = ["Under 18", "18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
AI_USE_ORDER = ["Uses AI", "Plans to", "Does not use"]
SENTIMENT_ORDER = ["Very favorable", "Favorable", "Neutral", "Unsure",
                   "Unfavorable", "Very unfavorable"]
TRUST_ORDER = ["Highly trust", "Somewhat trust", "Neither trust nor distrust",
               "Somewhat distrust", "Highly distrust"]
THREAT_ORDER = ["No", "I'm not sure", "Yes"]
WORK_MODE_ORDER = ["Remote", "Hybrid", "In-person"]

# --- Category colours --------------------------------------------------------
AI_USE_COLORS = {"Uses AI": BLUE, "Plans to": BLUE_LIGHT, "Does not use": GREY}
SENTIMENT_COLORS = {"Very favorable": BLUE, "Favorable": BLUE_LIGHT,
                    "Neutral": GREY_LIGHT, "Unsure": GREY,
                    "Unfavorable": CHERRY_LIGHT, "Very unfavorable": CHERRY}
TRUST_COLORS = {"Highly trust": BLUE, "Somewhat trust": BLUE_LIGHT,
                "Neither trust nor distrust": GREY_LIGHT,
                "Somewhat distrust": CHERRY_LIGHT, "Highly distrust": CHERRY}
THREAT_COLORS = {"No": BLUE, "I'm not sure": GREY_LIGHT, "Yes": CHERRY}
WORK_MODE_COLORS = {"Remote": BLUE, "Hybrid": GREY, "In-person": ORANGE}


def highlight(categories, focus, color=BLUE, others=GREY_LIGHT):
    """Colour map that highlights one or more categories and greys out the rest."""
    focus = [focus] if isinstance(focus, str) else list(focus)
    return {c: (color if c in focus else others) for c in categories}


def colored(text, color):
    """Wrap a word in a coloured <span> for insight titles."""
    return f"<span style='color:{color}'><b>{text}</b></span>"


# --- Plotly template ----------------------------------------------------------
pio.templates["landscape"] = go.layout.Template(
    layout=dict(
        font=dict(family="Arial, sans-serif", size=13, color=GREY_DARK),
        title=dict(font=dict(size=18, color="#222222"), x=0, xanchor="left"),
        paper_bgcolor="white",
        plot_bgcolor="white",
        colorway=[BLUE, ORANGE, CHERRY, GREY],
        xaxis=dict(showgrid=False, linecolor=GREY, ticks="outside", tickcolor=GREY,
                   automargin=True),
        yaxis=dict(showgrid=True, gridcolor="#EEEEEE", zeroline=False, linecolor=GREY,
                   automargin=True),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    title_text=""),
        hoverlabel=dict(bgcolor="white", font_size=12),
        margin=dict(l=60, r=30, t=90, b=50),
    )
)
pio.templates.default = "landscape"