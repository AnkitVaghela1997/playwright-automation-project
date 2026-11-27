class LoginPage:
    def __init__(self, page):
        self.page = page
        self.username_input = page.locator("input#username")
        self.password_input = page.locator("input#password")
        self.login_button = page.locator("button[type='submit']")
        self.error_message = page.locator("#flash")

    async def enter_username(self, username):
        await self.username_input.fill(username)

    async def enter_password(self, password):
        await self.password_input.fill(password)

    async def click_login(self):
        await self.login_button.click()

    async def get_error_message(self):
        return await self.error_message.inner_text()