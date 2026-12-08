"""Семантичний веб-сервіс (Flask + RDFLib + python-igraph + Plotly),
який тестується в ЛР: RDF-граф САПР МЕМС, форма SPARQL-запиту, адаптивна верстка.

Запуск окремо:  python app/app.py   ->  http://127.0.0.1:5000
"""
import os
import random
import time

import igraph as ig
from flask import Flask, jsonify, render_template, request
from rdflib import Graph, Literal, Namespace, RDF, RDFS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)

MEMS = Namespace("http://example.org/mems#")
DEFAULT_QUERY = "SELECT ?s ?p ?o WHERE { ?s ?p ?o } LIMIT 20"


def build_rdf_graph():
    """RDF-граф каталогу МЕМС-пристроїв (невеликий, щоб тести були швидкі)."""
    g = Graph()
    g.bind("mems", MEMS)
    devices = [
        ("Accelerometer_A1", "Прискорення", "Bosch", "Sensor"),
        ("Gyroscope_G2", "Кутова швидкість", "STMicroelectronics", "Sensor"),
        ("Pressure_P3", "Тиск", "Bosch", "Sensor"),
        ("Micromirror_M4", "Відхилення променя", "Texas Instruments", "Actuator"),
        ("Microvalve_V5", "Потік рідини", "Analog Devices", "Actuator"),
    ]
    for name, measures, vendor, kind in devices:
        s = MEMS[name]
        g.add((s, RDF.type, MEMS[kind]))
        g.add((s, RDFS.label, Literal(name.replace("_", " "))))
        g.add((s, MEMS.measures, Literal(measures)))
        g.add((s, MEMS.manufacturer, MEMS[vendor.replace(" ", "_")]))
    return g


GRAPH = build_rdf_graph()


def short(term):
    s = str(term)
    return s.split("#")[-1].split("/")[-1] if s.startswith("http") else s


def graph_traces():
    """Розкладка вузлів через python-igraph (Fruchterman-Reingold) з
    фіксованим seed — щоб скріншоти для visual regression були стабільними."""
    nodes, edges = [], []
    index = {}

    def idx(name):
        if name not in index:
            index[name] = len(nodes)
            nodes.append(name)
        return index[name]

    for s, p, o in sorted(GRAPH, key=lambda triple: tuple(str(term) for term in triple)):
        edges.append((idx(short(s)), idx(short(o)), short(p)))

    ig.set_random_number_generator(random.Random(42))
    g = ig.Graph(directed=True)
    g.add_vertices(len(nodes))
    g.add_edges([(a, b) for a, b, _ in edges])
    layout = g.layout("fr")

    ex, ey = [], []
    for a, b, _ in edges:
        ex += [layout[a][0], layout[b][0], None]
        ey += [layout[a][1], layout[b][1], None]
    edge_trace = {"x": ex, "y": ey, "mode": "lines", "hoverinfo": "none",
                  "line": {"width": 1, "color": "#888"}}
    node_trace = {"x": [layout[i][0] for i in range(len(nodes))],
                  "y": [layout[i][1] for i in range(len(nodes))],
                  "mode": "markers+text", "text": nodes, "hoverinfo": "text",
                  "textposition": "top center",
                  "marker": {"size": 14, "color": "#4c9be8"}}
    return edge_trace, node_trace


def plotly_src():
    """Локальний мінімізований бандл (швидше за CDN, див. опис проблеми №3);
    якщо файлу немає — підключається CDN."""
    local = os.path.join(BASE_DIR, "static", "vendor", "plotly.min.js")
    if os.path.exists(local):
        return "/static/vendor/plotly.min.js"
    return "https://cdn.plot.ly/plotly-2.32.0.min.js"


@app.route("/")
def index():
    return render_template("index.html", default_query=DEFAULT_QUERY,
                           plotly_src=plotly_src(), triples=len(GRAPH))


@app.route("/api/graph")
def api_graph():
    edge_trace, node_trace = graph_traces()
    return jsonify({"edge_trace": edge_trace, "node_trace": node_trace})


@app.route("/api/sparql", methods=["POST"])
def api_sparql():
    query = (request.get_json(silent=True) or {}).get("query", "")
    started = time.perf_counter()
    try:
        result = GRAPH.query(query)
        variables = [str(v) for v in result.vars]
        rows = [[short(v) for v in row] for row in list(result)[:200]]
    except Exception as exc:  # некоректний запит
        return jsonify({"error": str(exc)}), 400
    elapsed = (time.perf_counter() - started) * 1000
    return jsonify({"vars": variables, "rows": rows, "count": len(rows),
                    "time_ms": round(elapsed, 2)})


if __name__ == "__main__":
    app.run(debug=True)
