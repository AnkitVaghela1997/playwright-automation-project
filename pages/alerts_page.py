class AlertsPage:
    def __init__(self, page):
        self.page = page

    async def trigger_alert(self):
        await self.page.click("button[onclick='jsAlert()']")

    async def accept_alert(self):
        await self.page.on("dialog", lambda dialog: dialog.accept())

    async def trigger_confirm(self):
        await self.page.click("button[onclick='jsConfirm()']")

    async def dismiss_confirm(self):
        await self.page.on("dialog", lambda dialog: dialog.dismiss())

    async def trigger_prompt(self, text):
        await self.page.click("button[onclick='jsPrompt()']")
        await self.page.on("dialog", lambda dialog: dialog.accept(text))

    async def get_result_text(self):
        return await self.page.text_content("#result")