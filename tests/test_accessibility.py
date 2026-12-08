"""Доступність: частково покриває вимоги WCAG 2.1 AA."""
from selenium.webdriver.common.by import By


class TestAccessibility:
    def test_html_has_lang(self, page, cfg):
        assert page.find_element(By.TAG_NAME, "html").get_attribute("lang") == "uk"

    def test_form_control_has_label(self, page, cfg):
        label = page.find_elements(By.CSS_SELECTOR, "label[for='sparql-input']")
        assert len(label) == 1

    def test_viewport_meta_present(self, page, cfg):
        content = page.find_element(By.CSS_SELECTOR, "meta[name='viewport']").get_attribute("content")
        assert "width=device-width" in content

    def test_touch_targets_at_least_44px(self, page, cfg):
        heights = page.execute_script(
            "return Array.from(document.querySelectorAll('button')).map(function(b){"
            "return b.getBoundingClientRect().height;});")
        assert heights and min(heights) >= 44, heights

    def test_graph_has_text_alternative(self, page, cfg):
        assert page.find_element(By.ID, "graph").get_attribute("aria-label")
