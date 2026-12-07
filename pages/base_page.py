class BasePage:
    BASE_URL = "https://the-internet.herokuapp.com"

    def __init__(self, page):
        self.page = page

    def navigate(self, path):
        self.page.goto(f"{self.BASE_URL}/{path}")

    def navigate_to(self, url):
        self.page.goto(url)

    def wait_for_selector(self, selector):
        self.page.wait_for_selector(selector)

    def click(self, selector):
        self.page.locator(selector).click()

    def fill(self, selector, value):
        self.page.locator(selector).fill(value)

    def get_text(self, selector):
        return self.page.locator(selector).text_content()

    def is_visible(self, selector):
        return self.page.locator(selector).is_visible()