from pages.base_page import BasePage


class DynamicControlsPage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.checkbox = page.locator("#checkbox-example #checkbox")
        self.checkbox_button = page.locator("#checkbox-example button")
        self.input_field = page.locator("#input-example input")
        self.enable_button = page.locator("#input-example button")
        self.message = page.locator("#message")

    def navigate(self):
        super().navigate("dynamic_controls")

    def toggle_checkbox(self):
        self.checkbox_button.click()
        self.checkbox.wait_for(state="detached")

    def is_checkbox_enabled(self):
        return not self.checkbox.is_visible()

    def enable_input(self):
        self.enable_button.click()
        self.input_field.wait_for(state="visible")

    def disable_input(self):
        self.input_field.fill("")

    def enter_text(self, text):
        self.input_field.fill(text)

    def get_message(self):
        return self.message.inner_text()