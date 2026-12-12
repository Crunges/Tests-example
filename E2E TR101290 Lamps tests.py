import time

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError
from pytest import fixture, mark

from Frontend_Core.pages.task import TaskPage
from Frontend_Core.service.attributes import Styles
from Frontend_Core.service.assertions import Assertions
from Frontend_Core.pages.probe import ProbePage
from Backend_Core.Web_Api.methods import download_probe, create_project, delete_project
from Backend_Core.Control_Api.methods import (get_app_id, clear_env, check_task_stopped, check_task_alive,
                                              custom_task_start_tr)
from Backend_Core.Control_Api.requests import task_stop

from common import testcase, attach_screenshot, attach_log
from constants import (actual_probe_page, IFACE, PROBE_E2E, ADMIN_ID, DUMP_PORT, SYNC_BYTE_DUMP, CC_DUMP,
                       SYNC_BYTE_DUMP_URI, SYNC_LOSS_INSERT_TRASH, SYNC_LOSS_REPLACE47, PAT_DUMP, PAT_DUMP_URI,
                       PMT_DUMP, PMT_DUMP_URI, CC_DUMP_URI,
                       PID_ERROR_DUMP_URI, PID_DUMP, AV_PID_DUMP_URI, AV_PID_DUMP, OK_DUMP, OK_DUMP_URI,
                       SYNC_LOSS_DUMP_URI, actual_task_page)
from system import probe_teardown, start_probe, custom_ts_start, log_message


@fixture(scope='class', autouse=True)
def setup_probe():
    try:
        clear_env(ADMIN_ID)
        global project_id
        project_id = create_project()
        download_probe(project_id, PROBE_E2E)
        process = start_probe(PROBE_E2E, 'frontend_probe')[0]
        global app_id
        app_id = get_app_id(project_id, 'frontend_probe')
        global probe
        probe = 1
        yield
        probe_teardown(process, PROBE_E2E)
        delete_project(project_id)
    except (ValueError, TypeError, KeyError, OSError) as e:
        log_message('Error during setup')
        raise e

def color_check(c_list):
    in_red_group = False
    red_groups = 0
    for color in c_list:
        if color == Styles.Red:
            if not in_red_group:
                red_groups += 1
                in_red_group = True
        else:
            in_red_group = False
    return red_groups

@mark.smoke
@mark.frontend
@mark.tr101
class TestTR101290:
    @fixture(autouse=True)
    @classmethod
    def setup_browser(cls, page: Page):
            cls.probe_page = ProbePage(page)
            cls.probe_page.PATH = actual_probe_page(project_id, app_id)
            cls.task_page = TaskPage(page)
            cls.assertion = Assertions(page)
            cls.iface = IFACE


    @testcase(['13358'], 'No error detection')
    def test_no_error(self):
        stream = None
        task_id = None
        try:
            stream = custom_ts_start(str(OK_DUMP), OK_DUMP_URI, DUMP_PORT, IFACE)
            task_id = custom_task_start_tr(project_id, app_id, 'no_error', OK_DUMP_URI, DUMP_PORT, IFACE)[0]
            check_task_alive(project_id, task_id, app_id)
            self.task_page.PATH = actual_task_page(project_id, app_id, task_id)
            self.full_form, self.task_form = self.task_page.open()

            next(stream)
            time.sleep(3)

            self.assertion.have_colour(self.task_form.badsource_square.locator, 'badsource', Styles.Green)

            start = time.time()
            while True:
                self.assertion.have_style_static(self.task_form.sync_byte_error.locator, 'Sync_byte error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.ts_sync_loss.locator, 'Sync_loss error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pat_square.locator, 'Pat error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pmt_square.locator, 'Pmt error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pid_error.locator, 'Pid_error error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.av_pid_error.locator, 'AV_pid_error error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.continuity_count_square.locator, 'CC error', Styles.Green, 'False alarm')

                if time.time() - start > 90:
                    break
                time.sleep(1)

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.task_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

        finally:
            if stream:
                stream.close()
            if task_id:
                task_stop(project_id, ADMIN_ID, task_id)
                check_task_stopped(project_id, task_id, app_id)

    @testcase(['13358'], 'Sync byte error detection')
    def test_sync_byte_error(self):
        stream = None
        task_id = None
        color_list = []
        try:
            stream = custom_ts_start(str(SYNC_BYTE_DUMP), SYNC_BYTE_DUMP_URI, DUMP_PORT, IFACE)
            task_id = custom_task_start_tr(project_id, app_id, 'sync_byte', SYNC_BYTE_DUMP_URI, DUMP_PORT, IFACE)[0]
            check_task_alive(project_id, task_id, app_id)
            self.task_page.PATH = actual_task_page(project_id, app_id, task_id)
            self.full_form, self.task_form = self.task_page.open()

            next(stream)
            time.sleep(3)

            self.assertion.have_colour(self.task_form.badsource_square.locator, 'badsource', Styles.Green)

            start = time.time()
            while True:
                #check 6 lamp
                self.assertion.have_style_static(self.task_form.ts_sync_loss.locator, 'Sync_loss error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pat_square.locator, 'Pat error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pmt_square.locator, 'Pmt error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pid_error.locator, 'Pid_error error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.av_pid_error.locator, 'AV_pid_error error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.continuity_count_square.locator, 'CC error', Styles.Green, 'False alarm')

                color_list.append(self.task_form.sync_byte_error.locator.get_attribute('style'))
                work = time.time() - start
                if work > 90:
                    break
                time.sleep(1)

            red_groups = color_check(color_list)

            try:
                assert red_groups == 3, f"Red groups count mismatch: expected 3, got {red_groups}"
            except AssertionError as e:
                attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
                raise e

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.task_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

        finally:
            if stream:
                stream.close()
            if task_id:
                task_stop(project_id, ADMIN_ID, task_id)
                check_task_stopped(project_id, task_id, app_id)

    @mark.parametrize('sync_loss_dump', [SYNC_LOSS_INSERT_TRASH, SYNC_LOSS_REPLACE47])
    @testcase(['13358', '13359'], 'Sync loss error detection')
    def test_ts_sync_loss(self, sync_loss_dump):
        stream = None
        task_id = None
        color_list = []
        color_list_cc = []

        try:
            # version = self.probe_form.app_version.text_content
            # match = re.match(r"^(\d+)\.(\d+)", version)
            # log_message(f'Probe version = {version}')
            # if match:
            #     current_version = (int(match.group(1)), int(match.group(2)))
            # else:
            #     raise Exception('Probe version is unknown')
            # if current_version < (2, 3):
            #     pytest.skip(f"Test skipped: version {version} is older then 2.3")

            stream = custom_ts_start(str(sync_loss_dump), SYNC_LOSS_DUMP_URI, DUMP_PORT, IFACE)
            task_id = custom_task_start_tr(project_id, app_id, 'sync_loss_error', SYNC_LOSS_DUMP_URI, DUMP_PORT, IFACE)[0]
            check_task_alive(project_id, task_id, app_id)
            self.task_page.PATH = actual_task_page(project_id, app_id, task_id)
            self.full_form, self.task_form = self.task_page.open()

            next(stream)
            time.sleep(3)

            self.assertion.have_colour(self.task_form.badsource_square.locator, 'badsource', Styles.Green)

            start = time.time()
            while True:
                self.assertion.have_style_static(self.task_form.pat_square.locator, 'Pat error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pmt_square.locator, 'Pmt error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pid_error.locator, 'Pid_error error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.av_pid_error.locator, 'AV_pid_error error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.sync_byte_error.locator, 'Sync_byte error', Styles.Green, 'False alarm')

                color_list.append(self.task_form.ts_sync_loss.locator.get_attribute('style'))
                color_list_cc.append(self.task_form.continuity_count_square.locator.get_attribute('style'))

                if time.time() - start > 60:
                    break
                time.sleep(1)

            red_groups = color_check(color_list)
            red_groups_cc = color_check(color_list_cc)
            try:
                assert red_groups == 2, f"Sync loss red lamp count mismatch: expected 2, got {red_groups}"
                assert red_groups_cc == 2, f"CC red lamp count mismatch: expected 2, got {red_groups_cc}"
            except AssertionError as e:
                attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
                attach_screenshot(self.task_form.cc_graph.screenshot(), 'CC graph')
                raise e

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.task_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

        finally:
            if stream:
                stream.close()
            if task_id:
                task_stop(project_id, ADMIN_ID, task_id)
                check_task_stopped(project_id, task_id, app_id)

    @testcase(['13358'], 'PAT error detection')
    def test_pat_error(self):
        stream = None
        task_id = None
        color_list = []
        try:
            stream = custom_ts_start(str(PAT_DUMP), PAT_DUMP_URI, DUMP_PORT, IFACE)
            task_id = custom_task_start_tr(project_id, app_id, 'pat_error', PAT_DUMP_URI, DUMP_PORT, IFACE)[0]
            check_task_alive(project_id, task_id, app_id)
            self.task_page.PATH = actual_task_page(project_id, app_id, task_id)
            self.full_form, self.task_form = self.task_page.open()

            next(stream)
            time.sleep(3)

            self.assertion.have_colour(self.task_form.badsource_square.locator, 'badsource', Styles.Green)

            start = time.time()
            while True:
                #check 6 lamp
                self.assertion.have_style_static(self.task_form.sync_byte_error.locator, 'Sync_byte clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.ts_sync_loss.locator, 'Sync_loss clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pmt_square.locator, 'Pmt clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pid_error.locator, 'Pid_error clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.av_pid_error.locator, 'AV_pid_error clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.continuity_count_square.locator, 'CC clear', Styles.Green, 'False alarm')

                color_list.append(self.task_form.pat_square.locator.get_attribute('style'))

                work = time.time() - start
                if work > 70:
                    break
                time.sleep(1)

            red_groups = color_check(color_list)
            try:
                assert red_groups == 3, f"Red groups count mismatch: expected 3, got {red_groups}"
            except AssertionError as e:
                attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
                raise e

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.task_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

        finally:
            if stream:
                stream.close()
            if task_id:
                task_stop(project_id, ADMIN_ID, task_id)
                check_task_stopped(project_id, task_id, app_id)

    @testcase(['13358'], 'PMT error detection')
    def test_pmt_error(self):
        stream = None
        task_id = None
        color_list = []
        try:
            stream = custom_ts_start(str(PMT_DUMP), PMT_DUMP_URI, DUMP_PORT, IFACE)
            task_id = custom_task_start_tr(project_id, app_id, 'pmt_error', PMT_DUMP_URI, DUMP_PORT, IFACE)[0]
            check_task_alive(project_id, task_id, app_id)
            self.task_page.PATH = actual_task_page(project_id, app_id, task_id)
            self.full_form, self.task_form = self.task_page.open()

            next(stream)
            time.sleep(3)

            self.assertion.have_colour(self.task_form.badsource_square.locator, 'badsource', Styles.Green)

            start = time.time()
            while True:
                #check 6 lamp
                self.assertion.have_style_static(self.task_form.sync_byte_error.locator, 'Sync_byte error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.ts_sync_loss.locator, 'Sync_loss error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pat_square.locator, 'Pat error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pid_error.locator, 'Pid_error error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.av_pid_error.locator, 'AV_pid_error error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.continuity_count_square.locator, 'CC error', Styles.Green, 'False alarm')

                #checking PMT lamp
                color_list.append(self.task_form.pmt_square.locator.get_attribute('style'))

                work = time.time() - start
                if work > 70:
                    break
                time.sleep(1)

            red_groups = color_check(color_list)
            log_message(f'list = {color_list}')

            try:
                assert red_groups == 3, f"Red groups count mismatch: expected 3, got {red_groups}"
            except AssertionError as e:
                attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
                raise e

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.task_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

        finally:
            if stream:
                stream.close()
            if task_id:
                task_stop(project_id, ADMIN_ID, task_id)
                check_task_stopped(project_id, task_id, app_id)

    @testcase(['13358'], 'Pid error detection')
    def test_pid_error(self):
        stream = None
        task_id = None
        color_list = []
        try:
            stream = custom_ts_start(str(PID_DUMP), PID_ERROR_DUMP_URI, DUMP_PORT, IFACE)
            task_id = custom_task_start_tr(project_id, app_id, 'pid_error', PID_ERROR_DUMP_URI, DUMP_PORT, IFACE)[0]
            check_task_alive(project_id, task_id, app_id)
            self.task_page.PATH = actual_task_page(project_id, app_id, task_id)
            self.full_form, self.task_form = self.task_page.open()

            next(stream)
            time.sleep(3)

            start = time.time()
            while True:
                #check 6 lamp
                self.assertion.have_style_static(self.task_form.sync_byte_error.locator, 'Sync_byte error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.ts_sync_loss.locator, 'Sync_loss error', Styles.Green, 'False alarm')
                #self.assertion.have_style_static(self.task_form.pat_square.locator, 'Pat error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pmt_square.locator, 'Pmt error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.av_pid_error.locator, 'AV_Pid_error error', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.continuity_count_square.locator, 'CC error', Styles.Green, 'False alarm')

                color_list.append(self.task_form.pid_error.locator.get_attribute('style'))

                work = time.time() - start
                if work > 50:
                    break
                time.sleep(1)

            red_groups = color_check(color_list)

            try:
                assert red_groups == 1, f"Red groups count mismatch: expected 1, got {red_groups}"
            except AssertionError as e:
                attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
                raise e

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.task_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

        finally:
            if stream:
                stream.close()
            if task_id:
                task_stop(project_id, ADMIN_ID, task_id)

    @testcase(['13358'], 'AV Pid error detection')
    def test_av_pid_error(self):
        stream = None
        task_id = None
        color_list = []
        try:
            stream = custom_ts_start(str(AV_PID_DUMP), AV_PID_DUMP_URI, DUMP_PORT, IFACE)
            task_id = custom_task_start_tr(project_id, app_id, 'av_pid_error', AV_PID_DUMP_URI, DUMP_PORT, IFACE)[0]
            check_task_alive(project_id, task_id, app_id)
            self.task_page.PATH = actual_task_page(project_id, app_id, task_id)
            self.full_form, self.task_form = self.task_page.open()

            next(stream)
            time.sleep(3)

            self.assertion.have_colour(self.task_form.badsource_square.locator, 'badsource', Styles.Green)
            # if '2.3.0' in self.probe_form.app_version.text_content:
            #     pass
            # else:
            #     pytest.skip('Old probe version')

            start = time.time()
            while True:
                #check 6 lamp
                self.assertion.have_style_static(self.task_form.sync_byte_error.locator, 'Sync_byte clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.ts_sync_loss.locator, 'Sync_loss clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pat_square.locator, 'Pat clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pmt_square.locator, 'Pmt clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pid_error.locator, 'Pid_error clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.continuity_count_square.locator, 'CC clear', Styles.Green, 'False alarm')

                color_list.append(self.task_form.av_pid_error.locator.get_attribute('style'))

                work = time.time() - start
                if work > 60:
                    break
                time.sleep(1)

            red_groups = color_check(color_list)

            try:
                assert red_groups == 2, f"Red groups count mismatch: expected 2, got {red_groups}"
            except AssertionError as e:
                attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
                raise e

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.task_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

        finally:
            if stream:
                stream.close()
            if task_id:
                task_stop(project_id, ADMIN_ID, task_id)
                check_task_stopped(project_id, task_id, app_id)

    @testcase(['13358'], 'Continuity count square error detection')
    def test_continuity_count_square_error(self):
        stream = None
        task_id = None
        color_list = []
        try:
            stream = custom_ts_start(str(CC_DUMP), CC_DUMP_URI, DUMP_PORT, IFACE)
            task_id = custom_task_start_tr(project_id, app_id, 'cc_error', CC_DUMP_URI, DUMP_PORT, IFACE)[0]
            check_task_alive(project_id, task_id, app_id)
            self.task_page.PATH = actual_task_page(project_id, app_id, task_id)
            self.full_form, self.task_form = self.task_page.open()

            next(stream)
            time.sleep(3)

            self.assertion.have_colour(self.task_form.badsource_square.locator, 'badsource', Styles.Green)

            start = time.time()
            while True:
                #check 6 lamp
                self.assertion.have_style_static(self.task_form.sync_byte_error.locator, 'Sync_byte clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.ts_sync_loss.locator, 'Sync_loss clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pat_square.locator, 'Pat clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pmt_square.locator, 'Pmt clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.pid_error.locator, 'Pid_error clear', Styles.Green, 'False alarm')
                self.assertion.have_style_static(self.task_form.av_pid_error.locator, 'AV_pid_error clear', Styles.Green, 'False alarm')
                # TODO проверять еще один локатор Timestamp discontiniuty
                color_list.append(self.task_form.continuity_count_square.locator.get_attribute('style'))

                work = time.time() - start
                if work > 60:
                    break
                time.sleep(1)

            red_groups = color_check(color_list)

            try:
                assert red_groups == 3, f"Red groups count mismatch: expected 2, got {red_groups}"
            except AssertionError as e:
                attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
                raise e

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.task_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.task_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

        finally:
            if stream:
                stream.close()
            if task_id:
                task_stop(project_id, ADMIN_ID, task_id)
                check_task_stopped(project_id, task_id, app_id)
