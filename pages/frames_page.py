class FramesPage:
    def __init__(self, page):
        self.page = page
        self.frame_locator = None

    async def switch_to_frame(self, frame_name):
        self.frame_locator = self.page.frame(name=frame_name)

    async def get_frame_content(self):
        if self.frame_locator:
            return await self.frame_locator.content()
        return None

    async def interact_with_element_in_frame(self, selector):
        if self.frame_locator:
            element = await self.frame_locator.query_selector(selector)
            return element
        return None

    async def get_text_from_element(self, selector):
        element = await self.interact_with_element_in_frame(selector)
        if element:
            return await element.inner_text()
        return None

    async def click_element_in_frame(self, selector):
        element = await self.interact_with_element_in_frame(selector)
        if element:
            await element.click()