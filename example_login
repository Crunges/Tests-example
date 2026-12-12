@testcase(['13340'], 'Sign in successfully after an incorrect password')
    def test_login_recovers_after_invalid_password(self):
        self.login_form.username_input.locator.fill(ADMIN_USERNAME)
        self.login_form.password_input.locator.fill(f'invalid-{random_str()}')
        self.login_form.sign_in_button.click()

        self.assertion.check_presence(self.login_form.login_error_label.locator,
                                      'No error message after an incorrect password', 'Sign-in error')
        self.assertion.check_URL(f'{URL}{LoginPage.PATH}',
                                 'Incorrect password should leave the user on the sign-in page', 'Sign-in page')

        self._sign_in_as_admin()
        self.assertion.check_absence(self.login_form.login_error_label.locator,
                                     'Sign-in error is still visible after successful login', 'Stale sign-in error')

    @testcase(['13340'], 'Sign out ends the authenticated browser session')
    def test_sign_out_ends_session(self, page: Page):
        self._sign_in_as_admin()
        signed_in_account = self.header_form.account_menu.locator.filter(
            has_text=re.compile(rf'^\s*{re.escape(ADMIN_USERNAME)}\s*$')
        )
        self.header_form.account_menu.click()
        self.header_form.sign_out.click()
        self.assertion.check_absence(signed_in_account, 'Account menu is still visible after sign-out', 'Sign-out')

        # Check a fresh request in the same browser context without clearing cookies.
        page.goto(URL)
        self.assertion.check_absence(signed_in_account, 'Session is still active on the main page', 'Main page after sign-out')

        self.login_page.open()
        self.assertion.check_URL(f'{URL}{LoginPage.PATH}',
                                 'Sign-in page should be accessible after sign-out', 'Sign-in page')
        self.assertion.check_presence(self.login_form.username_input.locator,
                                      'Username input is not visible after sign-out', 'Username input')
        self.assertion.check_presence(self.login_form.sign_in_button.locator,
                                      'Sign-in button is not visible after sign-out', 'Sign-in button')
        self.assertion.check_absence(signed_in_account,
                                     'Account menu is still visible on the sign-in page', 'Sign-in page after sign-out')

    def _sign_in_as_admin(self):
        self.login_form.username_input.locator.fill(ADMIN_USERNAME)
        self.login_form.password_input.locator.fill(ADMIN_PASSWORD)
        self.login_form.sign_in_button.click()

        self.assertion.check_URL(URL, 'Successful sign-in should open the main page', 'Main page')
        self.assertion.have_text(self.header_form.account_menu.locator, ADMIN_USERNAME,
                                 'Wrong account name after sign-in', 'Account menu')
