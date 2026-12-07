from pages.base_page import BasePage


class DropdownPage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.dropdown = page.locator("#dropdown")

    def navigate(self):
        super().navigate("dropdown")

    def select_option(self, option_label):
        self.dropdown.select_option(label=option_label)

    def get_selected_option(self):
        return self.dropdown.locator("option:checked").inner_text()

    def is_option_selected(self, option_label):
        return self.get_selected_option() == option_label

    def get_all_options(self):
        return self.dropdown.locator("option").all_inner_texts()