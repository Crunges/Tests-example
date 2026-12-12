import os
import time
import psutil
import csv

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError
from pytest import fixture, mark

from Frontend_Core.pages.task import TaskPage
from Frontend_Core.service.assertions import Assertions
from Frontend_Core.pages.probe import ProbePage
from Frontend_Core.service.attributes import Class
from Backend_Core.Control_Api.requests import task_start, task_start2, task_info
from Backend_Core.Web_Api.methods import download_probe, create_project, create_profile, turn_on_guest
from Backend_Core.Control_Api.methods import get_app_id, get_task_id, clear_env, check_app_stopped, check_app_alive, \
    check_task_alive, check_task_statistics

from common import testcase, attach_screenshot, attach_log, attach_csv, attach_json
from constants import DEFAULT_IPTV_STREAM, actual_probe_page, IFACE, PROBE_E2E, ADMIN_ID, TEMP_E2E, \
    DEFAULT_STREAM_NAME, DEFAULT_STREAM_TAGS, DEFAULT_STREAM_TAGS_REV
from system import probe_teardown, start_probe, log_message, delete_probe, get_child_processes, get_pid_list, \
    check_csv_integrity, delete_files


@mark.smoke
@mark.probe
@mark.frontend
@mark.usefixtures("setup_stream_1")
class TestProbe:

    @fixture(scope='function')
    def setup(self, page: Page):
        try:
            log_message('Start setup tasks')
            global probe
            probe = 0
            self.probe_page = ProbePage(page)
            self.task_page = TaskPage(page)
            self.assertion = Assertions(page)
            clear_env(ADMIN_ID)
            global project_id
            project_id = create_project()
            download_probe(project_id, PROBE_E2E)
            global proc, pid
            pid, proc = start_probe(PROBE_E2E, 'frontend_probe')
            global app_id
            app_id = get_app_id(project_id, 'frontend_probe')
            probe = 1
            global profile_id
            profile_id = create_profile(project_id, 'alarm')
            turn_on_guest(project_id)
            self.probe_page.PATH = actual_probe_page(project_id, app_id)
            self.full_form, self.probe_form = self.probe_page.open()
            self.full_form, self.task_form = self.task_page.init_form()
            self.assertion.check_presence(self.full_form.open_dashboard.locator, 'no Probes', 'Probe dont started')
            log_message('Complete setup tasks')
            yield
            log_message('Start teardown')

            if not os.path.exists('thumbs'):
                os.makedirs('thumbs')

            if probe == 3:
                delete_probe(PROBE_E2E)
                log_message('Complete teardown')
            else:
                probe_teardown(pid, PROBE_E2E)
            self.probe_page.delete_project(project_id)
            delete_files('thumbs')
            log_message('Complete teardown')
        except (ValueError, KeyError, OSError) as e:
            attach_screenshot(self.probe_page.screenshot(), 'Error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

    @fixture(scope='function')
    def setup_tasks(self):
        log_message('Start setup tasks')
        global task_id
        task_id = task_start(project_id, ADMIN_ID, app_id)[0]
        check_task_alive(project_id, task_id, app_id)
        global task_id_2
        task_id_2 = task_start2(project_id, ADMIN_ID, app_id, profile_id)[0]
        check_task_alive(project_id, task_id_2, app_id)
        log_message('Setup tasks complete')

    @mark.testing
    @testcase(['13349'], 'Start IPTV task')
    def test_start_iptv(self, setup):
        try:
            self.probe_form.add_task.click()
            self.probe_form.choose_iptv.click()
            self.probe_form.uri.clear()
            self.probe_form.uri.type(DEFAULT_IPTV_STREAM)
            self.probe_form.name.type('test_iptv')
            self.probe_form.interface.type(IFACE)
            self.probe_form.analysys.select_option('full')
            self.probe_form.video_freeze.check()
            self.probe_form.audio_loudness.check()
            self.probe_form.audio_decodability.check()
            self.probe_form.thumbnail.check()
            self.probe_form.submit_task.click()
            task_id = get_task_id(project_id, app_id)
            self.probe_page.wait_for_load()
            task_locator = self.probe_form.locator.locator(f'#taskid_{task_id}')
            self.probe_page.reload()
            task_locator.wait_for(state='visible')
            self.assertion.check_presence(task_locator, 'No task', 'Task don`t started')
            # check graphics
            self.probe_page._page.click(f'#link_taskid_{task_id}')
            time.sleep(15) # wait for data
            self.full_form, self.task_form = self.task_page.init_form()
            self.assertion.check_URL(f'projects/{project_id}/apps/{app_id}/tasks/{task_id}', 'Wrong url',
                                     'Current page should be task page!')
            self.assertion.check_presence(self.task_form.bitrate_graph.locator, 'No bitrate graph', 'No graph')
            attach_screenshot(self.task_form.bitrate_graph.screenshot(), 'Bitrate graph')
            self.task_form.cc_graph.wait_for_attached()
            self.assertion.check_presence(self.task_form.cc_graph.locator, 'No cc graph', 'No graph')
            attach_screenshot(self.task_form.cc_graph.screenshot(), 'CC graph')
            self.task_form.iat_graph.wait_for_attached()
            self.assertion.check_presence(self.task_form.iat_graph.locator, 'No iat graph', 'No graph')
            attach_screenshot(self.task_form.iat_graph.screenshot(), 'IAT graph')
            self.task_form.audio_graph.wait_for_attached()
            self.assertion.check_presence(self.task_form.audio_graph.locator, 'No audio graph', 'No graph')
            attach_screenshot(self.task_form.audio_graph.screenshot(), 'Audio graph')
            self.task_form.ad_insertion_graph.wait_for_attached()
            self.assertion.check_presence(self.task_form.ad_insertion_graph.locator, 'No scte graph', 'No graph')
            attach_screenshot(self.task_form.ad_insertion_graph.screenshot(), 'SCTE graph')
            try:
                self.task_form.thumbnails_graph.wait_for_attached()
                self.assertion.check_presence(self.task_form.thumbnails_graph.locator, 'No thumbnails graph', 'No graph')
                attach_screenshot(self.task_form.thumbnails_graph.screenshot(), 'Thumbnails graph')
                check_task_statistics(project_id, ADMIN_ID, app_id, task_id, 'Thumb')
            except AssertionError as e:
                log_message(e)
                log_message('Checking thumbs...')
                check_task_statistics(project_id, ADMIN_ID, app_id, task_id, 'Thumb')
                self.assertion.check_presence(self.task_form.thumbnails_graph.locator, 'No thumbnails graph',
                                              'No graph')

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.probe_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.probe_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

    @mark.skip
    @testcase([''], 'Start IPTV task by sniff') # TODO testcase
    def test_start_iptv_sniff(self, setup):
        try:
            self.probe_form.add_task.click()
            self.probe_form.sniff.click()
            self.probe_form.sniff_if_chooser.click()
            try:
                self.probe_page._page.get_by_text('lo(127.0.0.1)').click()
            except Exception:
                self.probe_page.reload()
                self.probe_form.add_task.click()
                self.probe_form.sniff.click()
                self.probe_form.sniff_if_chooser.click()
                self.probe_page._page.get_by_text('lo(127.0.0.1)').click()
            self.probe_form.start_sniff.click()
            #self.probe_form.sniff_task.click()
            self.probe_page._page.get_by_text('lo(127.0.0.1)').click()
            self.probe_form.add_sniff_task.click()
            #form
            self.probe_form.name.type('test_iptv')
            self.probe_form.analysys.select_option('full')
            self.probe_form.video_freeze.check()
            self.probe_form.audio_loudness.check()
            self.probe_form.audio_decodability.check()
            self.probe_form.thumbnail.check()
            self.probe_form.submit_task.click()
            task_id = get_task_id(project_id, app_id)
            self.probe_page.wait_for_load()
            self.task_locator = self.probe_form.locator.locator(f'#taskid_{task_id}')
            self.probe_page.reload()
            self.task_locator.wait_for(state='visible')
            self.assertion.check_presence(self.task_locator, 'No task', 'Task don`t started')
            # check graphics
            self.probe_page._page.click(f'#link_taskid_{task_id}')
            time.sleep(5) # wait for data
            self.full_form, self.task_form = self.task_page.init_form()
            self.assertion.check_presence(self.task_form.bitrate_graph.locator, 'No bitrate graph', 'No graph')
            attach_screenshot(self.task_form.bitrate_graph.screenshot(), 'Bitrate graph')
            self.task_form.cc_graph.wait_for_attached()
            self.assertion.check_presence(self.task_form.cc_graph.locator, 'No cc graph', 'No graph')
            attach_screenshot(self.task_form.cc_graph.screenshot(), 'CC graph')
            self.task_form.iat_graph.wait_for_attached()
            self.assertion.check_presence(self.task_form.iat_graph.locator, 'No iat graph', 'No graph')
            attach_screenshot(self.task_form.iat_graph.screenshot(), 'IAT graph')
            self.task_form.audio_graph.wait_for_attached()
            self.assertion.check_presence(self.task_form.audio_graph.locator, 'No audio graph', 'No graph')
            attach_screenshot(self.task_form.audio_graph.screenshot(), 'Audio graph')
            self.task_form._ad_insertion_graph.wait_for_attached()
            self.assertion.check_presence(self.task_form.ad_insertion_graph.locator, 'No scte graph', 'No graph')
            attach_screenshot(self.task_form.ad_insertion_graph.screenshot(), 'SCTE graph')
            self.task_form._thumbnails_graph.wait_for_attached()
            self.assertion.check_presence(self.task_form.thumbnails_graph.locator, 'No thumbnails graph', 'No graph')
            attach_screenshot(self.task_form.thumbnails_graph.screenshot(), 'Thumbnails graph')

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.probe_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.probe_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

    @testcase(['16476'], 'Stop probe')
    def test_stop_probe(self, setup):
        try:
            self.probe_form.stop_probe.click()
            self.probe_form.stop_confirm.click()
            check_app_stopped(project_id, 'frontend_probe')
            assert proc.poll() is not None
            global probe
            probe = 3
            self.probe_form.event_journal.click()
            time.sleep(5) # TODO optimize
            event_stop_request_locator = self.probe_page._page.locator(f'#dlg_probe_events_history_{app_id} > div > div.oa.db > table > tbody > tr:nth-child(2) > td.col_200.tal')
            event_stop_locator = self.probe_page._page.locator(f'#dlg_probe_events_history_{app_id} > div > div.oa.db > table > tbody > tr:nth-child(1) > td.col_200.tal')
            self.assertion.check_presence(event_stop_request_locator, 'Missing stop request event ','No event in journal')
            self.assertion.check_presence(event_stop_locator, 'Missing stop event ','No event in journal')
            self.assertion.have_text(event_stop_request_locator, 'probe stop request', 'Wrong event (probe stop request) text', 'Wrong event text')
            self.assertion.have_text(event_stop_locator, 'probe stop', 'Wrong event (probe stop) text', 'Wrong event text')
            self.assertion.have_text(self.probe_form.app_status.locator, 'not started', 'Wrong status', 'Wrong probe status')
            self.full_form.open_dashboard.click()
            probe_lamp_locator = self.probe_page._page.locator(f'#sidebar_probe_{app_id} > div:nth-child(1) > span')
            try:
                self.assertion.have_class(probe_lamp_locator, 'Wrong colour', Class.Gray_lamp_dashboard)
            except Exception:
                self.probe_page.reload()
                self.probe_page.wait_for_load()
                probe_lamp_locator = self.probe_page._page.locator(f'#sidebar_probe_{app_id} > div:nth-child(1) > span')
                self.assertion.have_class(probe_lamp_locator, 'Wrong colour', Class.Gray_lamp_dashboard)

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.probe_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.probe_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

    @testcase(['16508'], 'Reload probe')
    def test_reload_probe(self, setup):
        try:
            main_pid = pid
            log_message(f"Main PID: {main_pid}")
            main_proc = psutil.Process(main_pid)
            children_initial = get_child_processes(main_proc)
            initial_pids = get_pid_list(children_initial)
            log_message(f"Child processes before reload: {initial_pids}")

            self.probe_form.reload_probe.click()
            self.probe_form.reload_probe_confirm.click()

            check_app_stopped(project_id, 'frontend_probe')
            self.assertion.have_text(self.probe_form.app_status.locator, 'not started', 'Wrong status','Wrong probe status')
            self.full_form.open_dashboard.click()
            #probe_lamp_locator = self.probe_page._page.locator(f'#sidebar_probe_{app_id} > div:nth-child(1) > span')
            #self.assertion.have_class(probe_lamp_locator, 'Wrong colour', Class.Gray_lamp_dashboard)
            check_app_alive(project_id, 'frontend_probe')

            children_after = get_child_processes(main_proc)
            after_pids = get_pid_list(children_after)
            log_message(f"Child processes after reload: {after_pids}")

            disappeared = set(initial_pids) - set(after_pids)
            new = set(after_pids) - set(initial_pids)

            if disappeared:
                log_message(f"Processes disappeared: {disappeared}")
            if new:
                log_message(f"New processes: {new}")
            if not disappeared and not new:
                raise AssertionError('Child processes from streamMonitor did not restart')

            self.probe_form.event_journal.click()
            event_restart_request_locator = self.probe_page._page.locator(f'#dlg_probe_events_history_{app_id} > div > div.oa.db > table > tbody > tr:nth-child(3) > td.col_200.tal')
            event_stop_locator = self.probe_page._page.locator(f'#dlg_probe_events_history_{app_id} > div > div.oa.db > table > tbody > tr:nth-child(2) > td.col_200.tal')
            event_start_locator = self.probe_page._page.locator(f'#dlg_probe_events_history_{app_id} > div > div.oa.db > table > tbody > tr:nth-child(1) > td.col_200.tal')

            self.assertion.check_presence(event_restart_request_locator, 'Missing restart request event ','No event in journal')
            self.assertion.check_presence(event_stop_locator, 'Missing stop event ','No event in journal')
            self.assertion.check_presence(event_start_locator, 'Missing start event ', 'No event in journal')

            self.assertion.have_text(event_restart_request_locator, 'probe restart request', 'Wrong event (probe restart request) text', 'Wrong event text')
            self.assertion.have_text(event_stop_locator, 'probe stop', 'Wrong event (probe stop) text', 'Wrong event text')
            self.assertion.have_text(event_start_locator, 'probe start', 'Wrong event (probe start) text','Wrong event text')
            self.assertion.have_text(self.probe_form.app_status.locator, 'active', 'Wrong status', 'Wrong probe status')
            probe_lamp_locator = self.probe_page._page.locator(f'#sidebar_probe_{app_id} > div:nth-child(1) > span')
            self.assertion.have_class(probe_lamp_locator, 'Wrong colour', Class.Green_lamp_dashboard)

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.probe_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.probe_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

    @testcase(['16509'], 'Reload probe with 2 tasks')
    def test_reload_probe_with_tasks(self, setup, setup_tasks):
        try:
            self.probe_page.wait_for_load()
            task_locator = self.probe_form.locator.locator(f'#taskid_{task_id}')
            task_locator_2 = self.probe_form.locator.locator(f'#taskid_{task_id}')
            self.probe_page.reload()
            self.assertion.check_presence(task_locator, 'No task', 'Task1 don`t started')
            self.assertion.check_presence(task_locator_2, 'No task', 'Task2 don`t started')
            main_pid = pid
            log_message(f"Main PID: {main_pid}")
            main_proc = psutil.Process(main_pid)
            children_initial = get_child_processes(main_proc)
            initial_pids = get_pid_list(children_initial)
            log_message(f"Child processes before reload: {initial_pids}")
            self.probe_form.reload_probe.click()
            self.probe_form.reload_probe_confirm.click()

            #=============================================RELOAD========================================================

            check_app_stopped(project_id, 'frontend_probe')
            #probe_lamp_locator = self.probe_page._page.locator(f'#sidebar_probe_{app_id} > div:nth-child(1) > span')
            #self.assertion.have_class(probe_lamp_locator, 'Wrong colour', Class.Gray_lamp_dashboard)
            self.assertion.check_absence(self.probe_form.add_task_block.locator, 'add_task_block didnt disappeared', 'add_task_block didnt disappeared')
            self.assertion.check_absence(task_locator, 'No task', 'Task1 don`t disappeared')
            self.assertion.check_absence(task_locator_2, 'No task', 'Task2 don`t disappeared')
            self.assertion.have_text(self.probe_form.app_status.locator, 'not started', 'Wrong status',
                                     'Wrong probe status')
            self.full_form.open_dashboard.click()
            check_app_alive(project_id, 'frontend_probe')

            #=============================================START=========================================================

            children_after = get_child_processes(main_proc)
            after_pids = get_pid_list(children_after)
            log_message(f"Child processes after reload: {after_pids}")

            disappeared = set(initial_pids) - set(after_pids)
            new = set(after_pids) - set(initial_pids)

            if disappeared:
                log_message(f"Processes disappeared: {disappeared}")
            if new:
                log_message(f"New processes: {new}")
            if not disappeared and not new:
                raise AssertionError('Child processes from streamMonitor did not restart')

            check_task_alive(project_id, task_id, app_id)
            check_task_alive(project_id, task_id_2, app_id)

            try:
                self.assertion.check_presence(task_locator, 'No task', 'Task1 don`t restarted')
                self.assertion.check_presence(task_locator_2, 'No task', 'Task2 don`t restarted')
            except Exception:
                self.probe_page.reload()
                self.assertion.check_presence(task_locator, 'No task', 'Task1 don`t restarted')
                self.assertion.check_presence(task_locator_2, 'No task', 'Task2 don`t restarted')
                log_message('Tasks finded after reload page')

            self.probe_form.event_journal.click()
            event_restart_request_locator = self.probe_page._page.locator(
                f'#dlg_probe_events_history_{app_id} > div > div.oa.db > table > tbody > tr:nth-child(3) > td.col_200.tal')
            event_stop_locator = self.probe_page._page.locator(
                f'#dlg_probe_events_history_{app_id} > div > div.oa.db > table > tbody > tr:nth-child(2) > td.col_200.tal')
            event_start_locator = self.probe_page._page.locator(
                f'#dlg_probe_events_history_{app_id} > div > div.oa.db > table > tbody > tr:nth-child(1) > td.col_200.tal')

            self.assertion.check_presence(event_restart_request_locator, 'Missing stop request event ',
                                          'No event in journal')
            self.assertion.check_presence(event_stop_locator, 'Missing stop event ', 'No event in journal')
            self.assertion.check_presence(event_start_locator, 'Missing start event ', 'No event in journal')

            self.assertion.have_text(event_restart_request_locator, 'probe restart request',
                                     'Wrong event (probe restart request) text', 'Wrong event text')
            self.assertion.have_text(event_stop_locator, 'probe stop', 'Wrong event (probe stop) text',
                                     'Wrong event text')
            self.assertion.have_text(event_start_locator, 'probe start', 'Wrong event (probe start) text',
                                     'Wrong event text')
            self.assertion.have_text(self.probe_form.app_status.locator, 'active', 'Wrong status', 'Wrong probe status')
            probe_lamp_locator = self.probe_page._page.locator(f'#sidebar_probe_{app_id} > div:nth-child(1) > span')
            self.assertion.have_class(probe_lamp_locator, 'Wrong colour', Class.Green_lamp_dashboard)

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.probe_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.probe_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e

    @mark.usefixtures("setup_stream_2")
    @testcase([''], 'Save probe config into file') # TODO testcase
    def test_save_config_into_file(self, setup, setup_tasks):
        try:
            # TODO Create HLS/DASH player/allrand - task
            # TODO Create SRT call/list- task
            # TODO add test to save config in web
            self.probe_page.reload()
            self.probe_page.wait_for_load()
            time.sleep(10)
            attach_screenshot(self.probe_page.screenshot(), 'Probe_page')
            self.probe_form.save_probe_config.wait_for_attached()
            self.probe_form.save_probe_config.click()
            self.probe_form.name_for_config.type('test_save_config')
            attach_screenshot(self.probe_page.screenshot(), 'Csv_window')
            # download CSV
            self.probe_form.export_to_file.wait_for_attached()
            with self.probe_page.expect_download() as download_info:
                self.probe_form.export_to_file.click_force()
            download = download_info.value
            download.save_as(TEMP_E2E / download.suggested_filename)
            config_path = TEMP_E2E / download.suggested_filename
            # master
            # removing sep=
            with open(config_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                print(lines)
            if '\ufeffsep=;\n' in lines:
                with open(config_path, 'w', encoding='utf-8') as f:
                   f.writelines(lines[1:])
            # adding to reports
            with open(config_path, 'rb') as f:
                config = f.read()
            attach_csv(config, 'test_save_config.csv')
            #asserts
            # master
            REQUIRED_COLUMNS = ['uri', 'name', 'interface', 'proxy', 'igmpSourceFilter', 'profiles', 'tags', 'service',
                                'VideoDecodability', 'Freeze', 'Thumb', 'ThumbPeriod', 'ThumbFreeze', 'ThumbSCTE35',
                                'EPSNR', 'AudioLoudness', 'AudioDecodability', 'OTTmode', 'UpdateMaster', #'sniff',
                                'ColorBars', 'BlackFrames', 'ConstantColorFrames']
            # release
            # REQUIRED_COLUMNS = ['uri', 'name', 'interface', 'proxy', 'igmpSourceFilter', 'profiles', 'tags', 'service',
            #                     'VideoDecodability', 'Freeze', 'Thumb', 'ThumbPeriod', 'ThumbFreeze', 'ThumbSCTE35',
            #                     'EPSNR', 'AudioLoudness', 'AudioDecodability', 'OTTmode', 'UpdateMaster']
            check_csv_integrity(config_path, REQUIRED_COLUMNS)

            with open(config_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f, delimiter=';')

                rows = list(reader)

                assert len(rows) >= 2, f"Expected 2 rows in csv, got {len(rows)}"
                #TODO change 2 task
                try:
                    assert rows[0]['uri'] == "udp://239.1.32.100:1314", f"Error in CSV! Got: {rows[0]['uri']}, Expected: udp://239.1.32.100:1314"
                except AssertionError:
                    assert rows[0]['uri'] == "udp://239.1.32.110:1314", f"Error in CSV! Got: {rows[1]['uri']}, Expected: udp://239.1.32.110:1314"
                try:
                    assert rows[1]['uri'] == "udp://239.1.32.110:1314", f"Error in CSV! Got: {rows[1]['uri']}, Expected: udp://239.1.32.110:1314"
                except AssertionError:
                    assert rows[1]['uri'] == "udp://239.1.32.100:1314", f"Error in CSV! Got: {rows[0]['uri']}, Expected: udp://239.1.32.100:1314"

                try:
                    assert rows[0]['name'] == "iptv_test2", f"Error in CSV! Got: {rows[0]['name']}, Expected: iptv_test2"
                except AssertionError:
                    assert rows[0]['name'] == "iptv_test", f"Error in CSV! Got: {rows[1]['name']}, Expected: iptv_test"
                try:
                    assert rows[1]['name'] == "iptv_test", f"Error in CSV! Got: {rows[1]['name']}, Expected: iptv_test"
                except AssertionError:
                    assert rows[1]['name'] == "iptv_test2", f"Error in CSV! Got: {rows[0]['name']}, Expected: iptv_test2"

                assert rows[0]['interface'] == IFACE, f"Error in CSV! Got: {rows[0]['interface']}, Expected: {IFACE}"
                assert rows[1]['interface'] == IFACE, f"Error in CSV! Got: {rows[1]['interface']}, Expected: {IFACE}"
                assert rows[0]['proxy'] == '', f"Error in CSV! Got: {rows[0]['proxy']}, Expected: 'empty'" # TODO change proxy task1
                assert rows[1]['proxy'] == '', f"Error in CSV! Got: {rows[1]['proxy']}, Expected: 'empty'"
                assert rows[0]['igmpSourceFilter'] == '', f"Error in CSV! Got: {rows[0]['igmpSourceFilter']}, Expected: 'empty'" # TODO change source task1
                assert rows[1]['igmpSourceFilter'] == '', f"Error in CSV! Got: {rows[1]['igmpSourceFilter']}, Expected: 'empty'"

                try:
                    assert rows[0]['profiles'] == 'alarm:new profile,threshold:TV,', f"Error in CSV! Got: {rows[0]['profiles']}, Expected: 'alarm:new profile,threshold:TV,'"
                except AssertionError:
                    assert rows[0]['profiles'] == 'alarm:default,threshold:TV,', f"Error in CSV! Got: {rows[0]['profiles']}, Expected: 'alarm:default,threshold:TV,'"
                try:
                    assert rows[1]['profiles'] == 'alarm:default,threshold:TV,', f"Error in CSV! Got: {rows[0]['profiles']}, Expected: 'alarm:default,threshold:TV,'"
                except AssertionError:
                    assert rows[1]['profiles'] == 'alarm:new profile,threshold:TV,', f"Error in CSV! Got: {rows[0]['profiles']}, Expected: 'alarm:new profile,threshold:TV,'"

                try:
                    assert rows[0]['tags'] == 'web_api,123', f"Error in CSV! Got: {rows[0]['tags']}, Expected: 'web_api,123'"
                except AssertionError:
                    assert rows[0]['tags'] == 'web_api,wrб1512', f"Error in CSV! Got: {rows[0]['tags']}, Expected: 'web_api,wrб1512'"
                    #assert rows[0]['tags'] == '123,web_api', f"Error in CSV! Got: {rows[0]['tags']}, Expected: '123,web_api'"
                try:
                    assert rows[1]['tags'] == 'web_api,wrб1512', f"Error in CSV! Got: {rows[0]['tags']}, Expected: 'web_api,wrб1512'"
                except AssertionError:
                    #assert rows[1]['tags'] == 'wrб1512,web_api', f"Error in CSV! Got: {rows[0]['tags']}, Expected: 'wrб1512,web_api'"
                    assert rows[1]['tags'] == 'web_api,123', f"Error in CSV! Got: {rows[0]['tags']}, Expected: 'web_api,123'"

                try:
                    assert rows[0]['service'] == 'ctrl_api_media', f"Error in CSV! Got: {rows[0]['service']}, Expected: 'ctrl_api_media'"
                except AssertionError:
                    assert rows[0]['service'] == 'ctrl_api', f"Error in CSV! Got: {rows[0]['service']}, Expected: 'ctrl_api'"

                try:
                    assert rows[1]['service'] == 'ctrl_api', f"Error in CSV! Got: {rows[0]['service']}, Expected: 'ctrl_api'"
                except AssertionError:
                    assert rows[1]['service'] == 'ctrl_api_media', f"Error in CSV! Got: {rows[0]['service']}, Expected: 'ctrl_api_media'"

                assert rows[0]['VideoDecodability'] == 'off', f"Error in CSV! Got: {rows[0]['VideoDecodability']}, Expected: 'off'"
                assert rows[1]['VideoDecodability'] == 'off', f"Error in CSV! Got: {rows[0]['VideoDecodability']}, Expected: 'off'" # TODO Change Decodability task2
                assert rows[0]['Freeze'] == 'false', f"Error in CSV! Got: {rows[0]['Freeze']}, Expected: 'false'"
                assert rows[1]['Freeze'] == 'false', f"Error in CSV! Got: {rows[0]['Freeze']}, Expected: 'false'" # TODO Change Freeze task2
                assert rows[0]['Thumb'] == 'true', f"Error in CSV! Got: {rows[0]['Thumb']}, Expected: 'true'"
                assert rows[1]['Thumb'] == 'true', f"Error in CSV! Got: {rows[0]['Thumb']}, Expected: 'true'" # TODO change thumb task2
                assert rows[0]['ThumbPeriod'] == '10', f"Error in CSV! Got: {rows[0]['ThumbPeriod']}, Expected: '10'"
                assert rows[1]['ThumbPeriod'] == '10', f"Error in CSV! Got: {rows[0]['ThumbPeriod']}, Expected: '10'" # TODO change thumb task2
                assert rows[0]['ThumbFreeze'] == '10', f"Error in CSV! Got: {rows[0]['ThumbFreeze']}, Expected: '10'"
                assert rows[1]['ThumbFreeze'] == '10', f"Error in CSV! Got: {rows[0]['ThumbFreeze']}, Expected: '10'" # TODO change thumb task2
                assert rows[0]['ThumbSCTE35'] == '1', f"Error in CSV! Got: {rows[0]['ThumbSCTE35']}, Expected: '1'"
                assert rows[1]['ThumbSCTE35'] == '1', f"Error in CSV! Got: {rows[0]['ThumbSCTE35']}, Expected: '1'" # TODO change thumb task2
                assert rows[0]['EPSNR'] == 'false', f"Error in CSV! Got: {rows[0]['EPSNR']}, Expected: 'false'"
                assert rows[1]['EPSNR'] == 'false', f"Error in CSV! Got: {rows[0]['EPSNR']}, Expected: 'false'" # TODO change EPSNR task2
                assert rows[0]['AudioLoudness'] == 'false', f"Error in CSV! Got: {rows[0]['AudioLoudness']}, Expected: 'false'" # TODO change audioloudness task1
                assert rows[1]['AudioLoudness'] == 'false', f"Error in CSV! Got: {rows[0]['AudioLoudness']}, Expected: 'false'"
                assert rows[0]['AudioDecodability'] == 'false', f"Error in CSV! Got: {rows[0]['AudioDecodability']}, Expected: 'false'" # TODO change audiodecodability task1
                assert rows[1]['AudioDecodability'] == 'false', f"Error in CSV! Got: {rows[0]['AudioDecodability']}, Expected: 'false'"
                assert rows[0]['OTTmode'] == 'Player', f"Error in CSV! Got: {rows[0]['OTTmode']}, Expected: 'Player'"
                assert rows[1]['OTTmode'] == 'Player', f"Error in CSV! Got: {rows[0]['OTTmode']}, Expected: 'Player'"
                assert rows[0]['UpdateMaster'] == 'true', f"Error in CSV! Got: {rows[0]['UpdateMaster']}, Expected: 'true'"
                assert rows[1]['UpdateMaster'] == 'true', f"Error in CSV! Got: {rows[0]['UpdateMaster']}, Expected: 'true'"
                #assert rows[0]['sniff'] == 'false', f"Error in CSV! Got: {rows[0]['sniff']}, Expected: 'false'"
                #assert rows[1]['sniff'] == 'false', f"Error in CSV! Got: {rows[0]['sniff']}, Expected: 'false'"
                assert rows[0]['ColorBars'] == 'false', f"Error in CSV! Got: {rows[0]['ColorBars']}, Expected: 'false'"
                assert rows[1]['ColorBars'] == 'false', f"Error in CSV! Got: {rows[0]['ColorBars']}, Expected: 'false'"
                assert rows[0]['BlackFrames'] == 'false', f"Error in CSV! Got: {rows[0]['BlackFrames']}, Expected: 'false'"
                assert rows[1]['BlackFrames'] == 'false', f"Error in CSV! Got: {rows[0]['BlackFrames']}, Expected: 'false'"
                assert rows[0]['ConstantColorFrames'] == 'false', f"Error in CSV! Got: {rows[0]['ConstantColorFrames']}, Expected: 'false'"
                assert rows[1]['ConstantColorFrames'] == 'false', f"Error in CSV! Got: {rows[0]['ConstantColorFrames']}, Expected: 'false'"
            if os.path.exists(config_path):
                os.remove(config_path)

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.probe_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.probe_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            if os.path.exists(config_path):
                os.remove(config_path)
            raise e

    @mark.record_video
    @mark.usefixtures("setup_stream_2")
    @testcase([''], 'Apply probe config from file by adding') # TODO testcase
    def test_apply_config(self, setup, setup_tasks):
        try:
            # TODO add test to apply config from file by add new
            # TODO add test to apply config from web by replacing
            # TODO add test to apply config from web by add new
            config_path = TEMP_E2E / 'test_config.csv'
            self.probe_form.apply_config.click()
            with self.probe_page.upload_file() as upload_info:
                self.probe_form.import_from_file.click()
            file_chooser = upload_info.value
            file_chooser.set_files(config_path)
            self.probe_form.apply_import.click()
            self.probe_form.add_to_active_tasks.click()
            self.probe_form.dont_save_imported_config.click()
            self.probe_page.reload()
            check_task_alive(project_id, task_id_2, app_id)
            check_task_alive(project_id, task_id, app_id)
            try:
                self.probe_page._page.get_by_role("link", name='iptv_test_c', exact=True).click()
            except Exception:
                log_message('Timeout, reloading...')
                self.probe_page.reload()
                self.probe_page._page.get_by_role("link", name='iptv_test_c', exact=True).click()
            attach_screenshot(self.probe_page.screenshot(), 'Task 3')
            task_id_3 = self.task_page.get_task_id()

            # Api asserts

            response = task_info(project_id, ADMIN_ID, int(task_id_3))
            attach_json(response.content, 'Response_task_3')
            assert response.status_code == 201
            assert 'result' in response.json()['reply'][0]
            assert response.json()['reply'][0]['result'][0]['task_id'] == int(task_id_3)
            assert response.json()['reply'][0]['result'][0]['app_id'] == app_id
            assert response.json()['reply'][0]['result'][0]['uri'] == DEFAULT_IPTV_STREAM
            assert response.json()['reply'][0]['result'][0]['name'] == 'iptv_test_c'
            assert response.json()['reply'][0]['result'][0]['status'] == 'Started'
            assert response.json()['reply'][0]['result'][0]['service'] == 'ctrl_api'
            try:
                assert response.json()['reply'][0]['result'][0]['tags'] == DEFAULT_STREAM_TAGS_REV
            except AssertionError:
                assert response.json()['reply'][0]['result'][0]['tags'] == DEFAULT_STREAM_TAGS
            assert response.json()['reply'][0]['result'][0]['task_config']['addr'] == DEFAULT_IPTV_STREAM
            assert response.json()['reply'][0]['result'][0]['task_config']['audio']['checkDecodability'] == False
            assert response.json()['reply'][0]['result'][0]['task_config']['audio']['enableAnalysis'] == False
            assert response.json()['reply'][0]['result'][0]['task_config']['freeze']['enable'] == False
            assert response.json()['reply'][0]['result'][0]['task_config']['iface'] == IFACE
            assert response.json()['reply'][0]['result'][0]['task_config']['name'] == 'iptv_test_c'
            assert response.json()['reply'][0]['result'][0]['task_config']['protocol'] == 'iptv'
            assert response.json()['reply'][0]['result'][0]['task_config']['thumbnail']['default_period'] == 10
            assert response.json()['reply'][0]['result'][0]['task_config']['thumbnail']['enable'] == True
            assert response.json()['reply'][0]['result'][0]['task_config']['thumbnail']['freeze_period'] == 10
            assert response.json()['reply'][0]['result'][0]['task_config']['thumbnail']['scte35_period'] == 1
            assert response.json()['reply'][0]['result'][0]['task_config']['video']['DecodabilityMode'] == 'off'
            assert response.json()['reply'][0]['result'][0]['task_config']['video']['epsnr'] == False
            assert response.json()['reply'][0]['result'][0]['description']['protocol'] == 'iptv'

            # UI asserts

            self.assertion.have_text(self.task_form.task_name.locator, 'iptv_test_c', 'UI error! Wrong task name', 'Wrong name')
            self.assertion.have_text(self.task_form.task_service.locator, 'ctrl_api', 'UI error! Wrong task service', 'Wrong service')
            self.assertion.have_text(self.task_form.task_uri.locator, 'udp://239.1.32.110:1314', 'UI error! Wrong task uri', 'Wrong uri')
            # self.assertion.have_text(self.task_form.task_start_time.locator, '', 'UI error! Wrong task uri', 'Wrong start_time')
            # Start time
            self.task_form.task_configuration.click()
            self.assertion.value_have_text(self.task_form.conf_name.locator, 'iptv_test_c', 'UI error! Wrong task name', 'Wrong name')
            # IFACE
            self.assertion.value_have_text(self.task_form.conf_iface.locator, IFACE, 'UI error! Wrong task iface', 'Wrong iface')
            # self.task_form.conf_iface.click()
            # self.task_page._page.keyboard.press("ControlOrMeta+A")
            # selected_text = self.task_page._page.evaluate("window.getSelection().toString()")
            # assert selected_text == IFACE

            self.assertion.not_to_be_checked(self.task_form.conf_freeze.locator, 'UI error! Freeze is checked', 'Freeze') # TODO change task
            self.assertion.value_have_text(self.task_form.conf_service.locator, 'ctrl_api', 'UI error! Wrong task service', 'Wrong service')
            self.assertion.not_to_be_checked(self.task_form.conf_audio_decodability.locator, 'UI error! Audio Decodability is checked', 'Audio decode') # TODO change task
            self.assertion.not_to_be_checked(self.task_form.conf_audio_loudness.locator,'UI error! Audio Loudness is checked', 'Audio loudness') # TODO change task
            self.assertion.to_be_checked(self.task_form.conf_thumbs_capture.locator, 'UI error! Thumbs Capture not checked', 'Thumbs Capture')
            self.assertion.value_have_text(self.task_form.conf_thumbs_freeze.locator, '10', 'UI error! Wrong Thumbs freeze', 'Thumbs Freeze')
            self.assertion.value_have_text(self.task_form.conf_thumbs_interval.locator, '10', 'UI error! Wrong Thumbs interval', 'Thumbs Interval')
            self.assertion.value_have_text(self.task_form.conf_thumbs_scte_35.locator, '1', 'UI error! Wrong Thumbs scte 35', 'Thumbs SCTE 35')
            self.assertion.value_have_text(self.task_form.conf_decodability.locator, 'off', 'UI error! Wrong Video Decodability', 'Video Decodability') # TODO change task

            self.probe_page._page.go_back()
            self.probe_page._page.get_by_role("link", name='iptv_test2_c', exact=True).click()
            attach_screenshot(self.probe_page.screenshot(), 'Task 4')
            task_id_4 = self.task_page.get_task_id()

            # Api asserts

            response = task_info(project_id, ADMIN_ID, int(task_id_4))
            attach_json(response.content, 'Response_task_4')
            assert response.status_code == 201
            assert 'result' in response.json()['reply'][0]
            assert response.json()['reply'][0]['result'][0]['task_id'] == int(task_id_4)
            assert response.json()['reply'][0]['result'][0]['app_id'] == app_id
            assert response.json()['reply'][0]['result'][0]['uri'] == 'udp://239.1.32.100:1314'
            assert response.json()['reply'][0]['result'][0]['name'] == 'iptv_test2_c'
            assert response.json()['reply'][0]['result'][0]['status'] == 'Started'
            assert response.json()['reply'][0]['result'][0]['service'] == 'ctrl_api_media'
            try:
                assert response.json()['reply'][0]['result'][0]['tags'] == 'web_api,123'
            except AssertionError:
                assert response.json()['reply'][0]['result'][0]['tags'] == '123,web_api'
            assert response.json()['reply'][0]['result'][0]['task_config']['addr'] == 'udp://239.1.32.100:1314'
            assert response.json()['reply'][0]['result'][0]['task_config']['audio']['checkDecodability'] == False
            assert response.json()['reply'][0]['result'][0]['task_config']['audio']['enableAnalysis'] == False
            assert response.json()['reply'][0]['result'][0]['task_config']['freeze']['enable'] == False
            assert response.json()['reply'][0]['result'][0]['task_config']['iface'] == IFACE
            assert response.json()['reply'][0]['result'][0]['task_config']['name'] == 'iptv_test2_c'
            assert response.json()['reply'][0]['result'][0]['task_config']['protocol'] == 'iptv'
            assert response.json()['reply'][0]['result'][0]['task_config']['thumbnail']['default_period'] == 10
            assert response.json()['reply'][0]['result'][0]['task_config']['thumbnail']['enable'] == True
            assert response.json()['reply'][0]['result'][0]['task_config']['thumbnail']['freeze_period'] == 10
            assert response.json()['reply'][0]['result'][0]['task_config']['thumbnail']['scte35_period'] == 1
            assert response.json()['reply'][0]['result'][0]['task_config']['video']['DecodabilityMode'] == 'off'
            assert response.json()['reply'][0]['result'][0]['task_config']['video']['epsnr'] == False
            assert response.json()['reply'][0]['result'][0]['description']['protocol'] == 'iptv'

            # UI asserts

            self.assertion.have_text(self.task_form.task_name.locator, 'iptv_test2_c', 'UI error! Wrong task name', 'Wrong name')
            self.assertion.have_text(self.task_form.task_service.locator, 'ctrl_api_media', 'UI error! Wrong task service', 'Wrong service')
            self.assertion.have_text(self.task_form.task_uri.locator, 'udp://239.1.32.100:1314', 'UI error! Wrong task uri','Wrong uri')
            #self.assertion.have_text(self.task_form.task_start_time.locator, '', 'UI error! Wrong task uri', 'Wrong start time')

            self.task_form.task_configuration.click()
            self.assertion.value_have_text(self.task_form.conf_name.locator, 'iptv_test2_c', 'UI error! Wrong task name','Wrong name')

            self.assertion.value_have_text(self.task_form.conf_iface.locator, IFACE, 'UI error! Wrong task iface', 'Wrong iface')
            # self.task_form.conf_iface.locator.click()
            # self.task_page._page.keyboard.press("ControlOrMeta+A")
            # selected_text = self.task_page._page.evaluate("window.getSelection().toString()")
            # assert selected_text == IFACE

            self.assertion.not_to_be_checked(self.task_form.conf_freeze.locator, 'UI error! Freeze checked', 'Freeze')
            self.assertion.value_have_text(self.task_form.conf_service.locator, 'ctrl_api_media', 'UI error! Wrong task service', 'Wrong service')
            self.assertion.not_to_be_checked(self.task_form.conf_audio_decodability.locator, 'UI error! Audio Decodability checked', 'Audio decode')
            self.assertion.not_to_be_checked(self.task_form.conf_audio_loudness.locator,'UI error! Audio Loudness checked', 'Audio loudness')
            self.assertion.to_be_checked(self.task_form.conf_thumbs_capture.locator, 'UI error! Thumbs Capture not checked', 'Thumbs Capture')
            self.assertion.value_have_text(self.task_form.conf_thumbs_freeze.locator, '10', 'UI error! Wrong Thumbs freeze', 'Thumbs Freeze')
            self.assertion.value_have_text(self.task_form.conf_thumbs_interval.locator, '10', 'UI error! Wrong Thumbs interval', 'Thumbs Interval')
            self.assertion.value_have_text(self.task_form.conf_thumbs_scte_35.locator, '1', 'UI error! Wrong Thumbs scte 35', 'Thumbs SCTE 35')
            self.assertion.value_have_text(self.task_form.conf_decodability.locator, 'off', 'UI error! Wrong Video Decodability', 'Video Decodability')
            log_message('Test completed successfully')

        except PlaywrightTimeoutError as e:
            attach_screenshot(self.probe_page.screenshot(), 'Playwright Timeout, cant find element')
            raise e
        except (ValueError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.probe_page.screenshot(), 'Unknown error during test')
            if probe == 1:
                attach_log(PROBE_E2E / 'logfile.txt', 'Probe log')
            raise e
