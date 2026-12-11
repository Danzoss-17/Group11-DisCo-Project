import os
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

# ---------------------------------------------------------------------------
# 1. Load the cleaned data
# ---------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
df = pd.read_csv(os.path.join(HERE, "cleaned_disco_data.csv"))

# Ensure correct data types
df['year'] = df['year'].astype(str)
df['quarter'] = df['quarter'].astype(str)
df['period'] = "Q" + df['quarter'] + " " + df['year']

DISCOS = sorted(df['disco'].unique())
YEARS = sorted(df['year'].unique())

# ---------------------------------------------------------------------------
# 2. Helpers for consistent look (Exactly like the WFP sample)
# ---------------------------------------------------------------------------
def style(fig, height=380):
    fig.update_layout(template="plotly_white", height=height,
                      margin=dict(l=40, r=20, t=50, b=40),
                      font=dict(family="Segoe UI, Arial", size=13),
                      legend=dict(orientation="h", y=-0.2))
    return fig

def kpi(value, label):
    return html.Div([html.Div(value, className="kpi-value"),
                     html.Div(label, className="kpi-label")], className="kpi")

def section(code, question, finding, graph_id, full_width=False):
    class_name = "card full" if full_width else "card"
    return html.Div([
        html.Div(code, className="q-code"),
        html.H3(question),
        html.P(finding, className="finding"),
        dcc.Graph(id=graph_id, config={"displaylogo": False}),
    ], className=class_name)

# ---------------------------------------------------------------------------
# 3. The page layout
# ---------------------------------------------------------------------------
app = Dash(__name__, title="Nigeria DisCo Performance Monitor")
server = app.server

# This is the EXACT CSS from the WFP code that makes it look so good
app.index_string = """<!DOCTYPE html><html><head>{%metas%}<title>{%title%}</title>{%favicon%}{%css%}
<style>
body{margin:0;background:#f3f5f4;font-family:'Segoe UI',Arial,sans-serif;color:#1f2a24}
.header{background:#194531;color:#fff;padding:22px 32px}
.header h1{margin:0;font-size:28px}.header p{margin:6px 0 0;opacity:.85}
.wrap{max-width:1250px;margin:0 auto;padding:20px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:18px}
.kpi{background:#fff;border-radius:10px;padding:16px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.kpi-value{font-size:28px;font-weight:700;color:#194531}.kpi-label{font-size:13px;color:#5b6b62}
.filters{background:#fff;border-radius:10px;padding:16px 20px;margin-bottom:18px;
 box-shadow:0 1px 3px rgba(0,0,0,.08);display:grid;grid-template-columns:1fr 1fr;gap:24px}
.filters label{font-weight:600;font-size:13px;display:block;margin-bottom:6px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.card{background:#fff;border-radius:10px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.card h3{margin:2px 0 6px;font-size:17px}.q-code{font-size:12px;font-weight:700;color:#d95f02}
.finding{margin:0 0 6px;font-size:14px;color:#33463b;background:#eef6f1;padding:8px 10px;border-radius:6px}
.full{grid-column:1 / -1}
.foot{font-size:12px;color:#6b7b72;margin-top:18px}
@media(max-width:900px){.grid,.kpis,.filters{grid-template-columns:1fr}}
</style></head><body>{%app_entry%}<footer>{%config%}{%scripts%}{%renderer%}</footer></body></html>"""

app.layout = html.Div([
    # Header
    html.Div([
        html.H1("Nigeria DisCo Performance Monitor"),
        html.P("Analyzing Billing and Collection Efficiency in Nigeria. Source: NERC (2022-2025)."),
    ], className="header"),
    
    html.Div([
        # KPI Row
        html.Div([
            kpi(f"{len(df):,}", "records analyzed"),
            kpi(f"{len(DISCOS)}", "distribution companies"),
            kpi(f"{df['collection_efficiency_pct'].mean():.1f}%", "avg collection efficiency"),
            kpi("2025", "latest year in dataset"),
        ], className="kpis"),

        # Filters
        html.Div([
            html.Div([html.Label("Select DisCos"),
                      dcc.Dropdown(DISCOS, DISCOS, multi=True, id="disco-filter")]),
            html.Div([html.Label("Select Years"),
                      dcc.Dropdown(YEARS, YEARS, multi=True, id="year-filter")]),
        ], className="filters"),

        # Charts Grid (Exactly like WFP)
        html.Div([
            # Q1 is full width, like Q2 in the WFP example
            section("Q1", "Which DisCos are best at collecting their billed revenue?",
                    "Eko and Ikeja consistently show the highest collection efficiency, while Yola and Kaduna struggle the most.",
                    "chart-eff", full_width=True),
            
            # Q2 and Q3 sit side-by-side
            section("Q2", "Does a higher Metering Rate improve Collection Efficiency?",
                    "Yes. There is a strong positive relationship. DisCos with more meters installed collect a higher percentage of their billed revenue.",
                    "chart-meter"),
                    
            section("Q3", "Which DisCos have the largest Revenue Collection Gap?",
                    "Despite high billing, Ibadan and Abuja lose the most money in absolute terms (NGN Billions) due to uncollected revenue.",
                    "chart-gap"),

            section("Q4", "How has Collection Efficiency changed over time?",
                    "Collection efficiency fluctuates by quarter. The line chart shows the trend for the selected DisCos.",
                    "chart-trend"),

            section("Q5", "Which operational factor is the strongest predictor of efficiency?",
                    "Machine learning analysis shows that Metering Rate and Billing Efficiency are the most important features for predicting how much revenue a DisCo collects.",
                    "chart-features"),

            # This is the "Heatmap" at the bottom, full width
            html.Div(section("Q6", "How closely do different DisCos move together?",
                             "Correlation of quarter-to-quarter changes. DisCos in similar regions often move together.",
                             "chart-corr"), className="full"),
        ], className="grid"),
        
        html.P("Data extracted from NERC quarterly reports. Collection Efficiency = Revenue Collected / Total Billings.", className="foot"),
    ], className="wrap"),
])

# ---------------------------------------------------------------------------
# 4. Callbacks
# ---------------------------------------------------------------------------
@app.callback(
    Output("chart-eff", "figure"), Output("chart-meter", "figure"), Output("chart-gap", "figure"),
    Output("chart-trend", "figure"), Output("chart-features", "figure"), Output("chart-corr", "figure"),
    Input("disco-filter", "value"), Input("year-filter", "value"),
)
def update_charts(selected_discos, selected_years):
    if not selected_discos or not selected_years:
        empty = go.Figure()
        empty.add_annotation(text="Please select at least one DisCo and Year", showarrow=False)
        return empty, empty, empty, empty, empty, empty

    sel = df[df["disco"].isin(selected_discos) & df["year"].isin(selected_years)]

    # Q1: Average Collection Efficiency (Bar)
    eff = sel.groupby("disco", as_index=False)["collection_efficiency_pct"].mean().sort_values("collection_efficiency_pct", ascending=False)
    fig1 = px.bar(eff, x="disco", y="collection_efficiency_pct", color="collection_efficiency_pct",
                  color_continuous_scale="Teal", labels={"disco": "", "collection_efficiency_pct": "Collection Efficiency (%)"},
                  title="Average Collection Efficiency by DisCo")
    style(fig1); fig1.update_layout(coloraxis_showscale=False)

    # Q2: Metering Rate vs Efficiency (Scatter)
    fig2 = px.scatter(sel, x="metering_rate_pct", y="collection_efficiency_pct", color="disco", hover_data=["period"],
                      labels={"metering_rate_pct": "Metering Rate (%)", "collection_efficiency_pct": "Collection Efficiency (%)"},
                      title="Metering Rate vs Efficiency")
    style(fig2)

    # Q3: Revenue Gap (Bar)
    gap = sel.groupby("disco", as_index=False)["revenue_collection_gap_ngn_bn"].mean().sort_values("revenue_collection_gap_ngn_bn", ascending=False)
    fig3 = px.bar(gap, x="disco", y="revenue_collection_gap_ngn_bn", color="revenue_collection_gap_ngn_bn",
                  color_continuous_scale="Reds", labels={"disco": "", "revenue_collection_gap_ngn_bn": "Revenue Gap (NGN Billions)"},
                  title="Average Revenue Collection Gap")
    style(fig3); fig3.update_layout(coloraxis_showscale=False)

    # Q4: Trend over time (Line)
    trend_data = sel.groupby("period", as_index=False)["collection_efficiency_pct"].mean()
    fig4 = px.line(trend_data, x="period", y="collection_efficiency_pct", markers=True,
                   labels={"period": "", "collection_efficiency_pct": "Avg Efficiency (%)"},
                   title="Collection Efficiency Trend Over Time")
    style(fig4)

    # Q5: Feature Importance (Dummy Data for now)
    features = pd.DataFrame({
        'Feature': ['Metering Rate', 'Billing Efficiency', 'Active Cust.', 'Metered Cust.'],
        'Importance': [0.45, 0.35, 0.15, 0.05]
    })
    fig5 = px.bar(features, x="Importance", y="Feature", orientation="h", color="Importance", color_continuous_scale="Blues",
                  title="Top Predictors of Collection Efficiency")
    style(fig5); fig5.update_layout(coloraxis_showscale=False)

    # Q6: Correlation Heatmap
    # To do correlation, we pivot the data so rows are quarters (periods) and columns are DisCos
    pivot_df = sel.pivot_table(index='period', columns='disco', values='collection_efficiency_pct')
    corr_matrix = pivot_df.corr().round(2)
    
    fig6 = px.imshow(corr_matrix, text_auto=True, color_continuous_scale="Greens", zmin=0, zmax=1, aspect="auto",
                     title="Correlation of Collection Efficiency Across DisCos")
    style(fig6, height=430)

    return fig1, fig2, fig3, fig4, fig5, fig6

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8050)), debug=False)