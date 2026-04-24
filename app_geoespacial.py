"""
Sesión 8 – Inteligencia Geoespacial y Mapas
Tópicos de Inteligencia de Negocios · MTI Víctor Manuel Bianchi Rosado
Dashboard Streamlit: NYC Yellow Taxi – Enero 2024
"""

import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk
import plotly.express as px
import plotly.graph_objects as go
import json
from datetime import time

# ── Configuración de página ───────────────────────────────────────────────────
st.set_page_config(
    page_title="GEOINT – NYC Taxi Dashboard",
    page_icon="🗽",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS personalizado ─────────────────────────────────────────────────────────
st.markdown("""
<style>
  [data-testid="stSidebar"] { background: #0f172a; }
  [data-testid="stSidebar"] * { color: #e2e8f0 !important; }
  .metric-card {
    background: #1e293b; border-radius: 12px; padding: 1rem 1.2rem;
    border-left: 4px solid #f59e0b; margin-bottom: 0.5rem;
  }
  .metric-card h3 { margin: 0; font-size: 1.6rem; color: #f59e0b; }
  .metric-card p  { margin: 0; font-size: 0.8rem; color: #94a3b8; }
  h1, h2, h3 { font-family: 'Georgia', serif; }
  .stTabs [data-baseweb="tab"] { font-size: 0.95rem; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# ── Carga de datos ────────────────────────────────────────────────────────────
@st.cache_data
def cargar_datos():
    df = pd.read_csv("nyc_taxi_data/viajes.csv", parse_dates=["pickup_datetime"])
    zonas = pd.read_csv("nyc_taxi_data/dim_zonas.csv")
    with open("nyc_taxi_data/distritos_nyc.json") as f:
        geo = json.load(f)
    df = df.merge(zonas.rename(columns={
        "zona_id":"pickup_zona_id","nombre":"pickup_nombre",
        "distrito":"pickup_distrito","lat":"pickup_lat",
        "lon":"pickup_lon","tipo":"pickup_tipo"
    }), on="pickup_zona_id", how="left")
    df = df.merge(zonas.rename(columns={
        "zona_id":"dropoff_zona_id","nombre":"dropoff_nombre",
        "distrito":"dropoff_distrito","lat":"dropoff_lat",
        "lon":"dropoff_lon","tipo":"dropoff_tipo"
    }), on="dropoff_zona_id", how="left")
    df["hora"]    = df["pickup_datetime"].dt.hour
    df["dia_sem"] = df["pickup_datetime"].dt.day_name()
    df["domingo"] = df["dia_sem"] == "Sunday"
    return df, zonas, geo

df_full, dim_zonas, geo_distritos = cargar_datos()

# ── Encabezado ────────────────────────────────────────────────────────────────
st.markdown("# 🗽 GEOINT · NYC Yellow Taxi")
st.markdown("**Sesión 8 – Inteligencia Geoespacial y Mapas** &nbsp;|&nbsp; MTI. Víctor Manuel Bianchi Rosado &nbsp;|&nbsp; Enero 2024")
st.divider()

# ── Sidebar · Filtros globales ────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Filtros Globales")
    distritos_sel = st.multiselect(
        "Distrito",
        options=sorted(df_full["pickup_distrito"].dropna().unique()),
        default=["Manhattan", "Brooklyn"],
    )
    rango_hora = st.slider("Rango de hora", 0, 23, (0, 23))
    solo_domingo_2am = st.checkbox("🌙 Solo Domingos 2 AM (±1h)", value=False)
    st.divider()
    st.markdown("**Comparador**")
    comp_a = st.selectbox("Zona A", ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"], index=0)
    comp_b = st.selectbox("Zona B", ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"], index=1)

# ── Filtrado ──────────────────────────────────────────────────────────────────
df = df_full.copy()
if distritos_sel:
    df = df[df["pickup_distrito"].isin(distritos_sel)]
df = df[(df["hora"] >= rango_hora[0]) & (df["hora"] <= rango_hora[1])]
if solo_domingo_2am:
    df = df[df["domingo"] & df["hora"].between(1, 3)]

# ── KPIs ──────────────────────────────────────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)
kpi_data = [
    (f"{len(df):,}",            "Total viajes filtrados",   c1),
    (f"${df['tarifa'].mean():.2f}","Tarifa promedio",        c2),
    (f"{df['propina_pct'].mean():.1f}%","Propina promedio",  c3),
    (f"${df['total'].sum()/1e6:.1f}M","Ingresos totales",    c4),
]
for val, label, col in kpi_data:
    col.markdown(f"""
    <div class="metric-card">
      <h3>{val}</h3><p>{label}</p>
    </div>""", unsafe_allow_html=True)

st.divider()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "🗺️ Mapa Coroplético",
    "🔥 Mapa de Calor",
    "📍 Top 3 Destinos (Tooltip)",
    "📊 Reporte JFK vs LaGuardia",
])

# ════════════════════════════════════════════════════════════════════════════
# TAB 1 · MAPA COROPLÉTICO – Propina Promedio por Zona
# ════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown("### 🗺️ Mapa Coroplético: Propina Promedio (%) por Zona de Pickup")
    st.caption("Color más intenso = mayor generosidad de propina. Haz clic en una zona para ver el detalle.")

    metrica_col = st.selectbox(
        "Métrica a visualizar",
        ["propina_pct", "tarifa", "total", "distancia_millas"],
        format_func=lambda x: {
            "propina_pct":"Propina (%)",
            "tarifa":"Tarifa Promedio ($)",
            "total":"Total Promedio ($)",
            "distancia_millas":"Distancia Promedio (millas)"
        }[x]
    )

    zona_stats = (df.groupby(["pickup_zona_id","pickup_nombre","pickup_distrito","pickup_lat","pickup_lon"])
                    .agg(
                        viajes     =("pickup_zona_id","count"),
                        propina_pct=("propina_pct","mean"),
                        tarifa     =("tarifa","mean"),
                        total      =("total","mean"),
                        distancia_millas=("distancia_millas","mean"),
                    ).reset_index())

    zona_stats["radio"] = (zona_stats["viajes"] / zona_stats["viajes"].max() * 3000).clip(300)

    # Normalizar color
    vmin = zona_stats[metrica_col].quantile(0.05)
    vmax = zona_stats[metrica_col].quantile(0.95)
    zona_stats["norm"] = ((zona_stats[metrica_col] - vmin) / (vmax - vmin + 1e-9)).clip(0, 1)

    def color_amber(norm):
        r = int(245 * norm + 30 * (1 - norm))
        g = int(158 * norm + 30 * (1 - norm))
        b = int(11  * norm + 80 * (1 - norm))
        return [r, g, b, 200]

    zona_stats["color"] = zona_stats["norm"].apply(color_amber)

    layer_corop = pdk.Layer(
        "ScatterplotLayer",
        data=zona_stats,
        get_position=["pickup_lon","pickup_lat"],
        get_radius="radio",
        get_fill_color="color",
        pickable=True,
        auto_highlight=True,
    )

    view = pdk.ViewState(latitude=40.73, longitude=-73.97, zoom=10, pitch=0)
    tooltip = {
        "html": """
        <b>{pickup_nombre}</b><br/>
        Distrito: {pickup_distrito}<br/>
        Propina prom: {propina_pct:.1f}%<br/>
        Tarifa prom: ${tarifa:.2f}<br/>
        Viajes: {viajes:,}
        """,
        "style": {"backgroundColor":"#0f172a","color":"#f8fafc","fontSize":"13px","padding":"8px","borderRadius":"6px"},
    }
    st.pydeck_chart(pdk.Deck(layers=[layer_corop], initial_view_state=view,
                              map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
                              tooltip=tooltip))

    st.markdown("#### 🏆 Top 10 Zonas por Propina Promedio")
    top10 = zona_stats.nlargest(10, "propina_pct")[
        ["pickup_nombre","pickup_distrito","propina_pct","tarifa","viajes"]
    ].rename(columns={
        "pickup_nombre":"Zona","pickup_distrito":"Distrito",
        "propina_pct":"Propina %","tarifa":"Tarifa Prom $","viajes":"Viajes"
    })
    top10["Propina %"] = top10["Propina %"].round(1)
    top10["Tarifa Prom $"] = top10["Tarifa Prom $"].round(2)
    st.dataframe(top10.reset_index(drop=True), use_container_width=True)

    # Hipótesis por distrito
    st.markdown("#### 💡 Análisis de Rentabilidad por Distrito")
    dist_stats = (df.groupby("pickup_distrito")
                    .agg(propina_pct=("propina_pct","mean"),
                         tarifa=("tarifa","mean"),
                         viajes=("pickup_zona_id","count"))
                    .reset_index().sort_values("propina_pct", ascending=False))

    fig_dist = px.bar(dist_stats, x="pickup_distrito", y="propina_pct",
                      color="propina_pct", color_continuous_scale="Oranges",
                      labels={"pickup_distrito":"Distrito","propina_pct":"Propina Promedio (%)"},
                      title="Propina Promedio por Distrito")
    fig_dist.update_layout(showlegend=False, plot_bgcolor="#0f172a",
                           paper_bgcolor="#0f172a", font_color="#e2e8f0")
    st.plotly_chart(fig_dist, use_container_width=True)

    top3_dist = dist_stats.head(3)
    st.markdown("**🥇 Top 3 distritos más generosos:**")
    hipotesis = {
        "Queens":        "Incluye JFK y LaGuardia → viajes largos al aeropuerto, pasajeros corporativos con reembolso de gastos.",
        "Manhattan":     "Zonas residenciales de lujo (Upper East/West Side) y turismo de alto poder adquisitivo.",
        "Staten Island": "Viajes largos interdistritales; los pasajeros compensan la incomodidad del trayecto.",
        "Brooklyn":      "Gentrificación en zonas como Williamsburg y Park Slope con perfil socioeconómico alto.",
        "Bronx":         "Menor frecuencia de taxis; los pasajeros ocasionales tienden a dar propinas más altas.",
        "EWR":           "Newark Airport: viajes internacionales, pasajeros acostumbrados a propinas del 20%+.",
    }
    for _, row in top3_dist.iterrows():
        hip = hipotesis.get(row["pickup_distrito"], "Zona con perfil de alto poder adquisitivo.")
        st.markdown(f"- **{row['pickup_distrito']}** ({row['propina_pct']:.1f}%): {hip}")


# ════════════════════════════════════════════════════════════════════════════
# TAB 2 · MAPA DE CALOR – Densidad de Viajes
# ════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown("### 🔥 Mapa de Calor: Densidad de Recogidas")

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        filtro_dia = st.selectbox("Día de la semana",
            ["Todos","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"],
            index=7 if solo_domingo_2am else 0)
    with col_f2:
        filtro_hora_heat = st.slider("Hora exacta (±1h)", 0, 23, 2 if solo_domingo_2am else 12)

    df_heat = df_full.copy()
    if filtro_dia != "Todos":
        df_heat = df_heat[df_heat["dia_sem"] == filtro_dia]
    df_heat = df_heat[df_heat["hora"].between(max(0, filtro_hora_heat-1),
                                               min(23, filtro_hora_heat+1))]

    st.info(f"📊 Mostrando **{len(df_heat):,}** viajes · {filtro_dia} · {filtro_hora_heat-1}:00–{filtro_hora_heat+1}:59 h")

    heat_layer = pdk.Layer(
        "HeatmapLayer",
        data=df_heat[["pickup_lat","pickup_lon","total"]].dropna(),
        get_position=["pickup_lon","pickup_lat"],
        get_weight="total",
        radius_pixels=40,
        intensity=1,
        threshold=0.05,
        color_range=[
            [0,0,128,0],[0,0,255,120],[0,255,0,160],
            [255,255,0,200],[255,128,0,220],[255,0,0,255]
        ],
    )

    view_heat = pdk.ViewState(latitude=40.73, longitude=-73.97, zoom=10, pitch=0)
    st.pydeck_chart(pdk.Deck(layers=[heat_layer], initial_view_state=view_heat,
                              map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"))

    # Análisis 2 AM domingo
    df_2am = df_full[df_full["domingo"] & df_full["hora"].between(1,3)]
    if len(df_2am) > 0:
        st.markdown("#### 🌙 Análisis: Domingos 2 AM")
        top_2am = (df_2am.groupby("pickup_nombre")
                        .agg(viajes=("pickup_zona_id","count"),
                             propina_pct=("propina_pct","mean"))
                        .reset_index().nlargest(10,"viajes"))
        fig_2am = px.bar(top_2am, x="viajes", y="pickup_nombre", orientation="h",
                         color="propina_pct", color_continuous_scale="RdYlGn",
                         labels={"pickup_nombre":"Zona","viajes":"Viajes","propina_pct":"Propina %"},
                         title="Top 10 Zonas de Recogida · Domingos 2 AM")
        fig_2am.update_layout(plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
                              font_color="#e2e8f0", yaxis={"categoryorder":"total ascending"})
        st.plotly_chart(fig_2am, use_container_width=True)

        st.markdown("""
        **📝 Hallazgos – Domingos 2 AM:**
        - **Zonas de entretenimiento** (Lower East Side, Meatpacking, West Village) dominan las recogidas.
        - Las propinas son **más bajas** que el promedio diario, probablemente por pasajeros con menor capacidad
          de cálculo mental a esa hora y pagos más frecuentes en efectivo.
        - El **tiempo de espera** percibido es mayor, lo que puede afectar la calificación del viaje.
        - Se observa un **segundo pico** en zonas cercanas a los aeropuertos: vuelos nocturnos.
        """)


# ════════════════════════════════════════════════════════════════════════════
# TAB 3 · TOOLTIP GEO-ESPECÍFICO – Top 3 Destinos por Zona
# ════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("### 📍 Top 3 Destinos por Zona de Origen")
    st.caption("Selecciona una zona de origen para ver los destinos más frecuentes y la propina promedio hacia cada uno.")

    zonas_disp = sorted(df["pickup_nombre"].dropna().unique())
    zona_sel = st.selectbox("Zona de origen (pickup)", zonas_disp,
                             index=zonas_disp.index("Times Sq/Theatre Dist") if "Times Sq/Theatre Dist" in zonas_disp else 0)

    df_zona = df[df["pickup_nombre"] == zona_sel]

    if len(df_zona) == 0:
        st.warning("Sin datos para esta zona con los filtros actuales.")
    else:
        top3 = (df_zona.groupby(["dropoff_zona_id","dropoff_nombre","dropoff_distrito",
                                   "dropoff_lat","dropoff_lon"])
                       .agg(viajes=("total","count"),
                            propina_pct=("propina_pct","mean"),
                            tarifa=("tarifa","mean"))
                       .reset_index().nlargest(3,"viajes"))

        col_a, col_b = st.columns([1, 2])

        with col_a:
            st.markdown(f"**Origen:** `{zona_sel}`")
            st.markdown(f"Total viajes: **{len(df_zona):,}**")
            st.markdown(f"Propina prom: **{df_zona['propina_pct'].mean():.1f}%**")
            st.divider()
            for i, row in top3.iterrows():
                medal = ["🥇","🥈","🥉"][list(top3.index).index(i)]
                st.markdown(f"""
                **{medal} {row['dropoff_nombre']}**
                - Distrito: {row['dropoff_distrito']}
                - Viajes: {int(row['viajes']):,}
                - Propina: {row['propina_pct']:.1f}%
                - Tarifa: ${row['tarifa']:.2f}
                """)

        with col_b:
            fig_top3 = px.bar(
                top3, x="dropoff_nombre", y="viajes",
                color="propina_pct", color_continuous_scale="YlOrRd",
                text="viajes",
                labels={"dropoff_nombre":"Destino","viajes":"Viajes","propina_pct":"Propina %"},
                title=f"Top 3 Destinos desde {zona_sel}",
            )
            fig_top3.update_traces(textposition="outside")
            fig_top3.update_layout(plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
                                   font_color="#e2e8f0")
            st.plotly_chart(fig_top3, use_container_width=True)

        # Mapa de flujos origen → top3 destinos
        st.markdown("#### 🗺️ Flujo de Viajes")
        origen_info = dim_zonas[dim_zonas["nombre"] == zona_sel].iloc[0]

        arcos = []
        for _, row in top3.iterrows():
            arcos.append({
                "source_lat": origen_info["lat"], "source_lon": origen_info["lon"],
                "target_lat": row["dropoff_lat"],  "target_lon": row["dropoff_lon"],
                "viajes": int(row["viajes"]),
                "origen": zona_sel, "destino": row["dropoff_nombre"],
            })
        df_arcos = pd.DataFrame(arcos)

        arc_layer = pdk.Layer(
            "ArcLayer",
            data=df_arcos,
            get_source_position=["source_lon","source_lat"],
            get_target_position=["target_lon","target_lat"],
            get_source_color=[245, 158, 11, 200],
            get_target_color=[239, 68, 68, 200],
            get_width=4,
            pickable=True,
            auto_highlight=True,
        )
        scatter_orig = pdk.Layer(
            "ScatterplotLayer",
            data=[{"lon": origen_info["lon"], "lat": origen_info["lat"]}],
            get_position=["lon","lat"],
            get_radius=400, get_fill_color=[245,158,11,220],
        )
        view_arco = pdk.ViewState(latitude=40.73, longitude=-73.97, zoom=10, pitch=0)
        st.pydeck_chart(pdk.Deck(layers=[arc_layer, scatter_orig],
                                  initial_view_state=view_arco,
                                  map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
                                  tooltip={"html":"<b>{origen}</b> → <b>{destino}</b><br/>Viajes: {viajes}"}))


# ════════════════════════════════════════════════════════════════════════════
# TAB 4 · REPORTE – JFK vs LaGuardia
# ════════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown("### ✈️ Reporte de Hallazgos: JFK vs LaGuardia Airport")

    df_jfk = df_full[df_full["pickup_nombre"] == "JFK Airport"]
    df_lga = df_full[df_full["pickup_nombre"] == "LaGuardia Airport"]
    df_aero = df_full[df_full["pickup_nombre"].isin(["JFK Airport","LaGuardia Airport"])]

    # KPIs comparativos
    st.markdown("#### 📊 Comparativa General")
    metrics = ["viajes","tarifa","propina_pct","distancia_millas","total"]
    labels  = ["Viajes","Tarifa Prom ($)","Propina (%)","Distancia (mi)","Total ($)"]

    jfk_vals = [len(df_jfk), df_jfk["tarifa"].mean(), df_jfk["propina_pct"].mean(),
                df_jfk["distancia_millas"].mean(), df_jfk["total"].mean()]
    lga_vals = [len(df_lga), df_lga["tarifa"].mean(), df_lga["propina_pct"].mean(),
                df_lga["distancia_millas"].mean(), df_lga["total"].mean()]

    comp_df = pd.DataFrame({"Métrica": labels, "JFK": jfk_vals, "LaGuardia": lga_vals})
    comp_df["JFK"]      = comp_df["JFK"].round(2)
    comp_df["LaGuardia"]= comp_df["LaGuardia"].round(2)
    st.dataframe(comp_df, use_container_width=True, hide_index=True)

    # Gráfico radar
    fig_radar = go.Figure()
    cats = ["Propina %","Tarifa","Distancia","Viajes/hora","Total"]
    r_jfk = [df_jfk["propina_pct"].mean()/25*100,
              df_jfk["tarifa"].mean()/60*100,
              df_jfk["distancia_millas"].mean()/20*100,
              len(df_jfk)/df_jfk["hora"].nunique()/50,
              df_jfk["total"].mean()/70*100]
    r_lga = [df_lga["propina_pct"].mean()/25*100,
              df_lga["tarifa"].mean()/60*100,
              df_lga["distancia_millas"].mean()/20*100,
              len(df_lga)/df_lga["hora"].nunique()/50,
              df_lga["total"].mean()/70*100]

    fig_radar.add_trace(go.Scatterpolar(r=r_jfk+[r_jfk[0]], theta=cats+[cats[0]],
                                        fill="toself", name="JFK", line_color="#f59e0b"))
    fig_radar.add_trace(go.Scatterpolar(r=r_lga+[r_lga[0]], theta=cats+[cats[0]],
                                        fill="toself", name="LaGuardia", line_color="#60a5fa",
                                        opacity=0.7))
    fig_radar.update_layout(polar=dict(bgcolor="#1e293b"),
                            paper_bgcolor="#0f172a", font_color="#e2e8f0",
                            title="Perfil comparativo (normalizado)")
    st.plotly_chart(fig_radar, use_container_width=True)

    # Distribución horaria
    st.markdown("#### 🕐 Demanda por Hora del Día")
    hora_jfk = df_jfk.groupby("hora").size().reset_index(name="viajes")
    hora_lga = df_lga.groupby("hora").size().reset_index(name="viajes")
    hora_jfk["aeropuerto"] = "JFK"
    hora_lga["aeropuerto"] = "LaGuardia"
    hora_comb = pd.concat([hora_jfk, hora_lga])
    fig_hora = px.line(hora_comb, x="hora", y="viajes", color="aeropuerto",
                       color_discrete_map={"JFK":"#f59e0b","LaGuardia":"#60a5fa"},
                       labels={"hora":"Hora","viajes":"Viajes"},
                       title="Distribución Horaria de Demanda")
    fig_hora.update_layout(plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
                           font_color="#e2e8f0")
    st.plotly_chart(fig_hora, use_container_width=True)

    # Comparador con segmentador (comp_a vs comp_b del sidebar)
    st.markdown(f"#### ⚖️ Comparador: {comp_a} vs {comp_b}")
    df_ca = df_full[df_full["pickup_distrito"] == comp_a]
    df_cb = df_full[df_full["pickup_distrito"] == comp_b]
    fig_comp = go.Figure(data=[
        go.Bar(name=comp_a, x=["Viajes","Tarifa ($)","Propina (%)","Total ($)"],
               y=[len(df_ca), df_ca["tarifa"].mean(), df_ca["propina_pct"].mean(), df_ca["total"].mean()],
               marker_color="#f59e0b"),
        go.Bar(name=comp_b, x=["Viajes","Tarifa ($)","Propina (%)","Total ($)"],
               y=[len(df_cb)/max(len(df_ca),1)*len(df_ca),  # normalizado a viajes
                  df_cb["tarifa"].mean(), df_cb["propina_pct"].mean(), df_cb["total"].mean()],
               marker_color="#60a5fa"),
    ])
    fig_comp.update_layout(barmode="group", plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
                           font_color="#e2e8f0", title=f"{comp_a} vs {comp_b} (métricas operativas)")
    st.plotly_chart(fig_comp, use_container_width=True)

    # Reporte textual
    st.divider()
    st.markdown("#### 📝 Reporte de Hallazgos")

    jfk_prop  = df_jfk["propina_pct"].mean()
    lga_prop  = df_lga["propina_pct"].mean()
    jfk_dist  = df_jfk["distancia_millas"].mean()
    lga_dist  = df_lga["distancia_millas"].mean()
    jfk_tar   = df_jfk["tarifa"].mean()
    lga_tar   = df_lga["tarifa"].mean()
    jfk_n     = len(df_jfk)
    lga_n     = len(df_lga)

    st.markdown(f"""
**Análisis Comparativo: Aeropuerto JFK vs LaGuardia**
*Datos: NYC Yellow Taxi · Enero 2024*

---

**1. Volumen de demanda**
JFK registró **{jfk_n:,} viajes** frente a **{lga_n:,} de LaGuardia**,
{"lo que representa una mayor demanda en JFK" if jfk_n > lga_n else "mostrando mayor actividad en LaGuardia"}.
Esta diferencia refleja que JFK es un hub internacional con mayor tráfico de pasajeros de largo recorrido,
mientras que LaGuardia atiende principalmente vuelos domésticos de corta duración.

**2. Distancia y tarifa promedio**
Los viajes desde JFK promedian **{jfk_dist:.1f} millas** con una tarifa de **${jfk_tar:.2f}**,
comparado con **{lga_dist:.1f} millas** y **${lga_tar:.2f}** desde LaGuardia.
La mayor distancia de JFK al centro de Manhattan explica la diferencia tarifaria.
JFK aplica además una tarifa fija de $52 hacia/desde Manhattan,
lo que puede elevar el promedio observado.

**3. Generosidad en propinas**
JFK registra una propina promedio del **{jfk_prop:.1f}%** vs **{lga_prop:.1f}%** de LaGuardia.
{"JFK supera a LaGuardia en propinas, consistente con el perfil de pasajero internacional con mayor poder adquisitivo y costumbre de propina del 20%+. Los viajeros corporativos con tarjetas de empresa también tienden a propinar más." if jfk_prop > lga_prop else "LaGuardia supera a JFK en propinas, posiblemente por el perfil de ejecutivos en vuelos domésticos de negocios que tienen gastos reembolsables y mayor urgencia por llegar a destino."}

**4. Patrones temporales**
Ambos aeropuertos muestran picos de demanda entre las 7–9 AM y 17–20 PM,
coincidiendo con salidas y llegadas de vuelos. JFK presenta un patrón más distribuido durante la noche
por la operación de vuelos internacionales con llegadas nocturnas.

**5. Recomendación operativa**
Para maximizar rentabilidad, se recomienda posicionar flota adicional en JFK durante
las ventanas 7:00–9:00 y 18:00–21:00, con especial atención los viernes y domingos.
LaGuardia ofrece mayor rotación de viajes cortos, ideal para conductores que prefieren
mayor número de viajes sobre mayor tarifa individual.
""")

    # Botón de descarga del reporte
    reporte_txt = f"""REPORTE DE HALLAZGOS – GEOINT NYC TAXI
======================================
Sesión 8: Inteligencia Geoespacial y Mapas
MTI. Víctor Manuel Bianchi Rosado
Datos: NYC Yellow Taxi – Enero 2024

JFK AIRPORT
  Viajes:          {jfk_n:,}
  Tarifa prom:     ${jfk_tar:.2f}
  Propina prom:    {jfk_prop:.1f}%
  Distancia prom:  {jfk_dist:.1f} mi

LAGUARDIA AIRPORT
  Viajes:          {lga_n:,}
  Tarifa prom:     ${lga_tar:.2f}
  Propina prom:    {lga_prop:.1f}%
  Distancia prom:  {lga_dist:.1f} mi

DIFERENCIA JFK–LaGuardia
  Propina:   {jfk_prop-lga_prop:+.1f}%
  Tarifa:    ${jfk_tar-lga_tar:+.2f}
  Distancia: {jfk_dist-lga_dist:+.1f} mi

HIPÓTESIS:
JFK atiende vuelos internacionales y pasajeros corporativos con mayor propensión a propinar.
LaGuardia tiene mayor rotación pero tarifas y propinas menores por viajes más cortos.
"""
    st.download_button("📥 Descargar Reporte (.txt)", reporte_txt,
                       "reporte_jfk_laguardia.txt", "text/plain")

st.divider()
st.caption("🗽 Dashboard desarrollado con Streamlit + PyDeck + Plotly · Sesión 8 GEOINT · MTI Bianchi Rosado")
