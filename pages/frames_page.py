from pages.base_page import BasePage


class FramesPage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.frame_locator = None

    def navigate(self):
        super().navigate("iframe")

    def switch_to_frame(self, frame_name=None):
        self.frame_locator = self.page.frame_locator("#mce_0_ifr")

    def get_frame_content(self):
        if self.frame_locator:
            return self.frame_locator.locator("#tinymce").inner_text()
        return None

    def interact_with_element_in_frame(self, selector):
        if self.frame_locator:
            return self.frame_locator.locator(selector)
        return None

    def get_text_from_element(self, selector):
        element = self.interact_with_element_in_frame(selector)
        return element.inner_text() if element else None

    def click_element_in_frame(self, selector):
        element = self.interact_with_element_in_frame(selector)
        if element:
            element.click()

    def is_text_present(self, text):
        content = self.get_frame_content()
        return content is not None and text in content