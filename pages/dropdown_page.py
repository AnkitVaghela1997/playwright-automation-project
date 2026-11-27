class DropdownPage:
    def __init__(self, page):
        self.page = page
        self.dropdown_selector = 'select#dropdown'

    async def select_option(self, option_value):
        await self.page.select_option(self.dropdown_selector, option_value)

    async def get_selected_option(self):
        selected_option = await self.page.locator(self.dropdown_selector).input_value()
        return selected_option

    async def get_all_options(self):
        options = await self.page.locator(self.dropdown_selector).query_selector_all('option')
        return [await option.inner_text() for option in options]