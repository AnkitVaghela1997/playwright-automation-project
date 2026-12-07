from pages.base_page import BasePage


class AlertsPage(BasePage):
    def __init__(self, page):
        super().__init__(page)

    def navigate(self):
        super().navigate("javascript_alerts")

    def trigger_alert(self):
        self.page.get_by_role("button", name="Click for JS Alert").click()

    def accept_alert(self):
        # Acceptance must be registered before the dialog opens.
        # Kept as a compatibility method for the POM demo.
        pass

    def trigger_confirm(self, accept=True):
        self.page.once("dialog", lambda dialog: dialog.accept() if accept else dialog.dismiss())
        self.page.get_by_role("button", name="Click for JS Confirm").click()

    def trigger_prompt(self, text, accept=True):
        self.page.once("dialog", lambda dialog: dialog.accept(text) if accept else dialog.dismiss())
        self.page.get_by_role("button", name="Click for JS Prompt").click()

    def get_result_text(self):
        return self.page.locator("#result").inner_text()

    def is_alert_accepted(self):
        return "You successfully clicked an alert" in self.get_result_text()