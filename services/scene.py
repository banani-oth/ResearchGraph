from pathlib import Path
import streamlit as st

scene = st.components.v2.component(
    "reseau_spatial",
    html="""
    <div class="scene">
      <div class="legend"><span>● Chercheur</span> &nbsp; <b>● Article</b> &nbsp; → A écrit &nbsp; <b>→ Cite</b></div>
      <div class="time" hidden><button class="play">▶ Lire</button> 2016
        <input aria-label="Année" type="range" value="0" min="0" max="9" step="1"> 2025
        <output>2016</output></div>
      <canvas tabindex="0" aria-label="Graphe 3D. Tourner avec les flèches ou en faisant glisser."></canvas>
      <div class="zoom"><button class="in" title="Zoom avant">+</button>
        <button class="out" title="Zoom arrière">−</button><button class="reset" title="Réinitialiser">↺</button></div>
      <div class="info"></div>
    </div>""",
    css="""
    .scene{font:13px system-ui;color:#eff6ff;position:relative;display:flex;flex-direction:column;
      border-radius:19px;height:480px;background:radial-gradient(ellipse,#203f50,#0d1e28 80%);overflow:hidden}
    .legend,.time,.info {padding:14px 17px;background:#0a192470}
    .legend span {color:#70dcff} b {color:#ffad86;font-weight:500}
    .time:not([hidden]){display:flex;align-items:center;gap:9px;flex-wrap:wrap}
    .info{font-weight:500;min-height:20px} output{color:#dcff42;font-weight:bold}
    input{flex:1;accent-color:#dcff42;min-width:50px}
    canvas{display:block;flex:1;width:100%;min-height:0;cursor:grab;touch-action:none}
    canvas:active{cursor:grabbing} .zoom{position:absolute;right:12px;top:85px;display:grid;gap:7px}
    button{background:#ffffff15;border:1px solid #ffffff44;color:white;border-radius:10px;
        font-size:18px;min-width:34px;height:34px;cursor:pointer}
    button:hover,.play{background:#dcff42;color:#172321}.play{font-size:13px;padding-inline:12px}
    """, js=(Path(__file__).resolve().parents[1] / "assets/graphe3d.js").read_text(encoding="utf-8"))
