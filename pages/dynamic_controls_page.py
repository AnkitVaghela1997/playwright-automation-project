class DynamicControlsPage:
    def __init__(self, page):
        self.page = page
        self.input_field = self.page.locator('#input-example > input')
        self.enable_button = self.page.locator('#btn-enable')
        self.disable_button = self.page.locator('#btn-disable')
        self.message = self.page.locator('#message')

    async def enable_input(self):
        await self.enable_button.click()

    async def disable_input(self):
        await self.disable_button.click()

    async def enter_text(self, text):
        await self.input_field.fill(text)

    async def get_message(self):
        return await self.message.inner_text()