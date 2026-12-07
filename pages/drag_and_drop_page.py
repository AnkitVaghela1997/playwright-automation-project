from pages.base_page import BasePage


class DragAndDropPage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.source = page.locator("#column-a")
        self.target = page.locator("#column-b")

    def navigate(self):
        super().navigate("drag_and_drop")

    def perform_drag_and_drop(self, source_id=None, target_id=None):
        self.source.drag_to(self.target)

    def get_column_a_text(self):
        return self.source.inner_text()

    def get_column_b_text(self):
        return self.target.inner_text()

    def is_dropped_successfully(self):
        return self.get_column_a_text() == "B" and self.get_column_b_text() == "A"