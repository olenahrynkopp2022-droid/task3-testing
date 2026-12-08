"""Сценарії 1-3 та 5 матриці: головна сторінка, Plotly-граф, SPARQL, час завантаження."""
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

LOAD_LIMIT_MS = 5000


def wait_graph(driver, timeout=15):
    WebDriverWait(driver, timeout).until(
        lambda d: d.execute_script(
            "return !!document.querySelector('#graph .main-svg')"))


class TestSmoke:
    # 1. Відкриття головної сторінки
    def test_homepage_loads(self, page, cfg):
        assert "RDF" in page.title
        assert page.find_element(By.TAG_NAME, "h1").text.strip() != ""

    # 2a. Елемент графа є на сторінці
    def test_graph_element_exists(self, page, cfg):
        graph = page.find_element(By.ID, "graph")
        assert graph.is_displayed()

    # 2b. Завантаження RDF-графа (Plotly реально намалював SVG)
    def test_plotly_graph_rendered(self, page, cfg):
        wait_graph(page)
        n_points = page.execute_script(
            "return document.querySelectorAll('#graph .main-svg').length")
        assert n_points >= 1

    # 3. SPARQL-запит SELECT ?s ?p ?o
    def test_sparql_query_returns_results(self, page, cfg, record):
        query = page.find_element(By.ID, "sparql-input")
        query.clear()
        query.send_keys("SELECT ?s ?p ?o WHERE { ?s ?p ?o } LIMIT 20")
        page.find_element(By.ID, "run-query").click()
        WebDriverWait(page, 10).until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, "#results tbody tr")) > 0)
        rows = page.find_elements(By.CSS_SELECTOR, "#results tbody tr")
        headers = [h.text for h in page.find_elements(By.CSS_SELECTOR, "#results th")]
        assert len(rows) == 20
        assert headers == ["s", "p", "o"]
        sparql_ms = float(page.find_element(By.ID, "status").get_attribute("data-time-ms"))
        record(cfg, sparql_ms=sparql_ms, sparql_rows=len(rows))

    # 3b. Некоректний запит дає повідомлення про помилку, а не падіння сторінки
    def test_invalid_sparql_shows_error(self, page, cfg):
        query = page.find_element(By.ID, "sparql-input")
        query.clear()
        query.send_keys("SELECT WHERE broken")
        page.find_element(By.ID, "run-query").click()
        WebDriverWait(page, 10).until(
            lambda d: "Помилка" in d.find_element(By.ID, "status").text)

    # 5. Час завантаження (Navigation Timing API)
    def test_page_load_time_under_5s(self, driver, base_url, cfg, record):
        driver.get(base_url + "/")
        WebDriverWait(driver, 15).until(
            lambda d: d.execute_script(
                "var t=performance.getEntriesByType('navigation')[0];"
                "return t && t.loadEventEnd > 0"))
        t = driver.execute_script(
            "var t=performance.getEntriesByType('navigation')[0];"
            "return {ttfb: t.responseStart, dcl: t.domContentLoadedEventEnd,"
            "        load: t.loadEventEnd};")
        record(cfg, load_ms=round(t["load"], 1), dcl_ms=round(t["dcl"], 1),
               ttfb_ms=round(t["ttfb"], 1))
        assert t["load"] < LOAD_LIMIT_MS
