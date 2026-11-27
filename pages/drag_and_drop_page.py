class DragAndDropPage:
    def __init__(self, page):
        self.page = page
        self.source_selector = '#column-a'
        self.target_selector = '#column-b'

    async def drag_and_drop(self):
        source = self.page.locator(self.source_selector)
        target = self.page.locator(self.target_selector)
        await self.page.mouse.move(await source.bounding_box()['x'], await source.bounding_box()['y'])
        await self.page.mouse.down()
        await self.page.mouse.move(await target.bounding_box()['x'], await target.bounding_box()['y'])
        await self.page.mouse.up()

    async def get_column_a_text(self):
        return await self.page.locator(self.source_selector).inner_text()

    async def get_column_b_text(self):
        return await self.page.locator(self.target_selector).inner_text()