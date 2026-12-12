    @mark.smoke
    @mark.parametrize('role', ['ADMIN', 'GUEST', 'ENGINEER', 'OPERATOR', 'VISITOR', 'VIEWER'])
    @testcase(['13368'], 'Stop of probe tasks')# TODO testcase
    def test_stop_tasks_access(self, setup_env, role):
        try:
            log_message('Checking stop of probe tasks...')
            self.task_page.PATH = actual_task_page(project_id, app_id, task_id)
            if role in ('ADMIN', 'ENGINEER', 'OPERATOR'):
                match role:
                    case 'ADMIN':
                        self.full_form, self.task_form = self.task_page.open_as_admin()
                    case 'ENGINEER':
                        self.full_form, self.task_form = self.task_page.open_as_engineer()
                    case 'OPERATOR':
                        self.full_form, self.task_form = self.task_page.open_as_operator()
                self.assertion.check_presence(self.task_form.stop_task.locator, 'There is no task stop button',
                                              'Task stop button')
                self.task_form.stop_task.click()
                self.task_form.confirm_stop.click()
                check_task_stopped(project_id, task_id, app_id)
                attach_screenshot(self.task_page.screenshot(), 'Stoppped task')
                self.assertion.have_text(self.task_form.task_status.locator, 'finished',
                                         'Error in UI! Task status wrong', 'Task_status')
                self.assertion.check_presence(self.task_form.task_end_time.locator,
                                              'Error in UI! No end time element for task', 'End_time')
                self.assertion.check_presence(self.task_form.task_resume.locator, 'Error in UI! No resume task button',
                                              'Resume_task')
            elif role in ('GUEST', 'VISITOR', 'VIEWER'):
                match role:
                    case 'GUEST':
                        self.full_form, self.task_form = self.task_page.open_as_guest()
                    case 'VISITOR':
                        self.full_form, self.task_form = self.task_page.open_as_visitor()
                    case 'VIEWER':
                        self.full_form, self.task_form = self.task_page.open_as_viewer()
                self.assertion.check_absence(self.task_form.stop_task.locator,'There is task stop button',
                                             'Task stop button')
        except PlaywrightTimeoutError as e:
            attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
            log_message('Unknown UI error!')
            log_message(e)
            raise e
        finally:
            if role in ('ADMIN', 'ENGINEER', 'OPERATOR'):
                task_resume(project_id, ADMIN_ID, task_id)
                check_task_alive(project_id, task_id, app_id)
