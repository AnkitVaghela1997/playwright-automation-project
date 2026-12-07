from pathlib import Path

from pages.base_page import BasePage


class FileUploadPage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.file_input = page.locator("#file-upload")
        self.upload_button = page.locator("#file-submit")
        self.uploaded_files = page.locator("#uploaded-files")

    def navigate(self):
        super().navigate("upload")

    def upload_file(self, file_path):
        path = Path(file_path).resolve()
        self.file_input.set_input_files(str(path))
        self.upload_button.click()

    def is_upload_successful(self):
        return self.page.locator("h3").inner_text() == "File Uploaded!"

    def get_upload_success_message(self):
        return self.uploaded_files.inner_text()