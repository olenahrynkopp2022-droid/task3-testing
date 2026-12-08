"""Сценарій 4: адаптивність — елементи не виходять за межі viewport."""
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait


def _ready(page):
    WebDriverWait(page, 15).until(
        lambda d: d.execute_script("return !!document.querySelector('#graph .main-svg')"))


def _width(cfg):
    return cfg[0].width


class TestResponsive:
    def test_no_horizontal_scroll(self, page, cfg, record):
        _ready(page)
        sizes = page.execute_script(
            "return {scroll: document.documentElement.scrollWidth,"
            "        client: document.documentElement.clientWidth};")
        record(cfg, horizontal_scroll=sizes["scroll"] > sizes["client"])
        assert sizes["scroll"] <= sizes["client"], sizes

    def test_graph_fits_viewport(self, page, cfg):
        _ready(page)
        rect = page.execute_script(
            "var r=document.getElementById('graph').getBoundingClientRect();"
            "return {left:r.left, right:r.right, width:r.width,"
            "        vw: document.documentElement.clientWidth};")
        assert rect["left"] >= 0
        assert rect["right"] <= rect["vw"] + 1, rect

    def test_all_blocks_inside_viewport(self, page, cfg):
        _ready(page)
        outside = page.execute_script("""
            var vw = document.documentElement.clientWidth, bad = [];
            document.querySelectorAll('h1, form, button, textarea, #graph, .table-wrap').forEach(function (el) {
              var r = el.getBoundingClientRect();
              if (r.right > vw + 1 || r.left < -1) bad.push(el.id || el.tagName);
            });
            return bad;""")
        assert outside == []

    def test_buttons_full_width_on_mobile(self, page, cfg):
        _ready(page)
        info = page.execute_script("""
            var b = document.getElementById('run-query').getBoundingClientRect();
            var f = document.getElementById('query-form').getBoundingClientRect();
            return {button: b.width, form: f.width};""")
        if _width(cfg) < 480:
            assert info["button"] >= info["form"] - 2, info      # на всю ширину форми
        else:
            assert info["button"] < info["form"] - 2, info       # на великих екранах — компактні

    def test_grid_single_column_on_mobile(self, page, cfg):
        _ready(page)
        info = page.execute_script("""
            var q = document.getElementById('query-panel').getBoundingClientRect();
            var g = document.getElementById('graph').getBoundingClientRect();
            return {queryBottom: q.bottom, graphTop: g.top, queryLeft: q.left, graphLeft: g.left};""")
        if _width(cfg) < 768:
            assert info["graphTop"] >= info["queryBottom"] - 1, info   # форма над графом
        else:
            assert info["graphLeft"] > info["queryLeft"], info        # дві колонки

    def test_graph_height_scales_with_breakpoint(self, page, cfg):
        _ready(page)
        height = page.execute_script("return document.getElementById('graph').offsetHeight;")
        expected = 300 if _width(cfg) < 480 else 420 if _width(cfg) < 768 \
            else 520 if _width(cfg) <= 1024 else 600
        assert height == expected, (height, expected)
