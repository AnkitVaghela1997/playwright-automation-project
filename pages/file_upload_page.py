class FileUploadPage:
    def __init__(self, page):
        self.page = page
        self.file_input_selector = 'input[type="file"]'
        self.upload_button_selector = 'input[type="submit"]'
        self.upload_success_message_selector = '#uploaded-files'

    async def upload_file(self, file_path):
        await self.page.locator(self.file_input_selector).set_input_files(file_path)
        await self.page.locator(self.upload_button_selector).click()

    async def get_upload_success_message(self):
        return await self.page.locator(self.upload_success_message_selector).inner_text()