import subprocess
import time
import zipfile
import os
import re

import pytest
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError
from pytest import fixture, mark

from Frontend_Core.service.assertions import Assertions
from Frontend_Core.locators.probe import Iptv
from Frontend_Core.pages.happy_path import LoginPage, ProjectsPage, ProfilesPage, ProbePage, TaskPage, AdminPage
from Backend_Core.Control_Api.methods import get_app_id, get_task_id, clear_env
from Frontend_Core.service.env import add_env_variable

from system import probe_teardown, start_timer, elapsed_time, log_message
from common import testcase, attach_screenshot, attach_log
from constants import (ADMIN_USERNAME, ADMIN_PASSWORD, HOST_HTTPS_CERT_PATH, HOST_LIMIT_CERT_PATH, PROJECT_NAME, URL,
                       DEFAULT_IPTV_STREAM, IFACE, HOSTNAME, TEMP_E2E, PROBE_E2E, ADMIN_ID, PROXY, PROXY_USER,
                       PROXY_PASSWORD)

probe = None
project_id = None
pid = None

@pytest.mark.run(order=1)
@mark.happypath
@mark.smoke
@mark.frontend
@mark.usefixtures("setup_stream_1")
@mark.record_video
class TestHappyPath:

    @fixture(scope='function')
    def setup(self, page: Page):
        try:
            self.login_page = LoginPage(page)
            self.full_form, self.login_form = self.login_page.open()
            self.admin_page = AdminPage(page)
            self.projects_page = ProjectsPage(page)
            self.profiles_page = ProfilesPage(page)
            self.probe_page = ProbePage(page)
            self.task_page = TaskPage(page)
            self.assertion = Assertions(page)
            self.iface = IFACE
            self.host_limit_cert_path = HOST_LIMIT_CERT_PATH
            self.host_https_cert_path = HOST_HTTPS_CERT_PATH
            yield
        except (ValueError, KeyError, OSError) as e:
            log_message('New unknown Setup error')
            raise e


    @testcase(['13362'], 'Happypath')
    def test_happypath(self, setup, setup_stream_1):
        try:
            # =========================== Login ========================================================================
            log_message('Logging in')
            attach_screenshot(self.login_page.screenshot(), 'login_start')
            self.login_form.username_input.type(ADMIN_USERNAME)
            self.login_form.password_input.type(ADMIN_PASSWORD)
            self.login_form.sign_in_button.click()
            self.login_page.wait_for_load()
            attach_screenshot(self.login_page.screenshot(), 'login end')
            self.assertion.check_URL('', 'Wrong url', 'Current page should be main page')
            self.assertion.check_presence(self.login_form.login_success_label.locator, "No success popup",
                                          'Can`t find success label')
            self.assertion.have_text(self.full_form.account_menu.locator, ADMIN_USERNAME, 'Wrong header username',
                                     'No profile name in header')
            log_message('Logged in')
            # =========================== Admin settings ===============================================================
            log_message('Admin settings editing...')
            # =========================== Control api ==================================================================
            try:
                log_message('ControlApi editing...')
                self.full_form.admin.click()
                self.full_form, self.admin_form = self.admin_page.init_form()
                self.admin_form.control_api.click()
                self.admin_form.enable_control_api.check()
                self.admin_form.submit_api.click()
                attach_screenshot(self.admin_page.screenshot(), 'control_api')
                log_message('ControlApi enabled')
            except Exception as e:
                log_message(e)
                attach_screenshot(self.admin_page.screenshot(), 'control_api_fail')
                raise e
            # =========================== Email ========================================================================
            log_message('Email editing...')
            self.admin_form.email_tab.click()
            self.admin_form.delivery_method.locator.select_option('smtp')
            self.admin_form.delivery_method.click()
            self.admin_form.emission_mail.clear()
            self.admin_form.emission_mail.type('nikita.shishkanov@elecard.ru')
            self.admin_form.mail_server.clear()
            self.admin_form.mail_server.type('localhost')
            self.admin_form.port.clear()
            self.admin_form.port.type('25')
            self.admin_form.submit_mail.click()
            attach_screenshot(self.admin_page.screenshot(), 'email')
            log_message('Email enabled')
            # =========================== General settings =============================================================
            log_message('General settings editing...')
            self.admin_form.general_tab.click()
            self.admin_form.proxy_checkbox.check()
            self.admin_form.proxy_server.clear()
            self.admin_form.proxy_server.type(PROXY)
            if PROXY_USER and PROXY_PASSWORD != '':
                self.admin_form.proxy_user.clear()
                self.admin_form.proxy_user.type(PROXY_USER)
                self.admin_form.proxy_password.clear()
                self.admin_form.proxy_password.type(PROXY_PASSWORD)
            self.admin_form.submit_general.click()
            self.admin_page.wait_for_load()
            attach_screenshot(self.admin_page.screenshot(), 'general')
            log_message('General settings enabled')
            log_message('Waiting 20 secs for proxy...')
            time.sleep(20)
            # =========================== Telegram bot =================================================================
            # 1 try add telegram
            try:
                log_message('Telegram bot editing...')
                self.admin_form.telegram_tab.click()
                self.admin_form.enable_telegram_checkbox.check()
                self.admin_form.token.clear()
                self.admin_form.token.type('8443124537:AAFnq5RvIhDtH9xSEeoBUUwz_HR78VQsUDM')
                self.admin_form.bot_name.clear()
                self.admin_form.bot_name.type('Elecard_Boro_Test_bot')
                attach_screenshot(self.admin_page.screenshot(), 'telegram bot settings')
                self.admin_form.submit_telegram.click()
                self.admin_page.wait_for_load()
                attach_screenshot(self.admin_page.screenshot(), 'telegram confirmation')
            except Exception:
                # 2 try to add telegram
                try:
                    #attach_screenshot(self.admin_page.screenshot(), 'telegram confirmation error')
                    log_message('2 try to add Telegram bot')
                    time.sleep(61)
                    self.admin_form.enable_telegram_checkbox.check()
                    self.admin_form.token.clear()
                    self.admin_form.token.type('8443124537:AAFnq5RvIhDtH9xSEeoBUUwz_HR78VQsUDM')
                    self.admin_form.bot_name.clear()
                    self.admin_form.bot_name.type('Elecard_Boro_Test_bot')
                    attach_screenshot(self.admin_page.screenshot(), 'telegram bot settings')
                    self.admin_form.submit_telegram.click()
                    self.admin_page.wait_for_load()
                    attach_screenshot(self.admin_page.screenshot(), 'telegram 2 try')
                    self.admin_page.open_page('admin')
                except Exception as e:
                    log_message('Telegram bot was not added!')
                    log_message(e)
                    pytest.exit()
                    #add_env_variable("TELEGRAM", 0)
                    #self.admin_page.open_page('admin')
                else:
                    log_message('Telegram bot enabled from 2 try')
            else:
                log_message('Telegram bot enabled')
            log_message('Waiting 20 secs for applying admin settings')
            time.sleep(20)
            # =========================== Certificates =================================================================
            log_message('Checking sertificates...')
            self.admin_page.wait_for_load()
            self.admin_form.sertificates.click()
            self.admin_page.reload()
            self.admin_form.https_flag.locator.wait_for(state="attached")
            self.admin_form.limit_flag.locator.wait_for(state="attached")
            https_text = self.admin_form.https_flag.locator.text_content().strip()
            limit_text = self.admin_form.limit_flag.locator.text_content().strip()
            log_message(f'https status = {https_text}')
            log_message(f'limit status = {limit_text}')
            if https_text == 'valid' and limit_text == 'valid':
                log_message('Sertificates already uploaded!')
                pass
            else:
                log_message('Certificates not found, installing...')
                # Check CSR creation
                try:
                    # =========================== CSR creation =====================================================
                    self.admin_form.county.select_option('RU')
                    self.admin_form.state.type('Tomskaya obl')
                    self.admin_form.city.type('Tomsk')
                    self.admin_form.organiztion.type('Elecard-test')
                    self.admin_form.department.type('510')
                    self.admin_form.hostname.type(HOSTNAME)
                    self.admin_form.email.type(ADMIN_USERNAME)
                    self.admin_form.create_csr.click()
                    self.admin_page.wait_for_load()
                    self.assertion.check_presence(self.admin_form.success_label.locator, 'CSR wasn`t created', 'CSR Error')
                    with self.admin_page.expect_download() as download_info:
                        self.admin_form.download_csr.click()
                    download = download_info.value
                    download.save_as(TEMP_E2E / download.suggested_filename)
                except Exception as e:
                    attach_screenshot(self.admin_page.screenshot(), 'CSR creation error')
                    log_message(e)
                    log_message('CSR creation error! Probably CSR was already created')
                    pytest.exit()
                else:
                    log_message('CSR created and downloaded!')
                # =========================== Certs upload =====================================================
                # 1 try to upload certs
                try:
                    with self.admin_page.upload_file() as upload_info:
                        self.admin_form.upload_limit_cert.click()
                    file_chooser = upload_info.value
                    file_chooser.set_files(self.host_limit_cert_path)

                    with self.admin_page.upload_file() as upload_info:
                        self.admin_form.upload_https_cert.click()
                    file_chooser = upload_info.value
                    file_chooser.set_files(self.host_https_cert_path)

                    self.admin_form.upload_certs.click()
                    self.admin_page.wait_for_load()
                    self.assertion.check_presence(self.admin_form.success_label.locator, 'Certs wasn`t uploaded', 'Certs Error')
                except Exception as e:
                    # 2 try to upload certs
                    try:
                        log_message(e)
                        log_message('2 try to upload certs')
                        attach_screenshot(self.admin_page.screenshot(), 'certs 2 try')
                        self.admin_page.reload()
                        with self.admin_page.upload_file() as upload_info:
                            self.admin_form.upload_limit_cert.click()
                        file_chooser = upload_info.value
                        file_chooser.set_files(self.host_limit_cert_path)

                        with self.admin_page.upload_file() as upload_info:
                            self.admin_form.upload_https_cert.click()
                        file_chooser = upload_info.value
                        file_chooser.set_files(self.host_https_cert_path)
                        self.admin_form.upload_certs.click()
                        self.admin_page.wait_for_load()
                        self.assertion.check_presence(self.admin_form.success_label.locator, 'Certs wasn`t uploaded',
                                                  'Certs Error')
                    except Exception as e:
                        log_message(e)
                        log_message('Certs wasn`t uploaded after 2 tries!')
                        pytest.exit()
                    else:
                        log_message('Certs was uploaded after 2 tries!')
                else:
                    log_message('Certs uploaded!')
                # 2 Checking certificates
                try:
                    self.admin_form.https_flag.locator.wait_for(state="attached")
                    self.admin_form.limit_flag.locator.wait_for(state="attached")
                    self.assertion.check_presence(self.admin_form.https_flag.locator, 'Https cert status isn`t visible',
                                                  'Cant verify element')
                    self.assertion.check_presence(self.admin_form.limit_flag.locator, 'Limit cert status ins`t visible',
                                                  'Cant verify element')
                    https_text = self.admin_form.https_flag.locator.text_content().strip()
                    limit_text = self.admin_form.limit_flag.locator.text_content().strip()
                    assert https_text == 'valid'
                    assert limit_text == 'valid'
                    # self.assertion.have_style(self.admin_form.https_flag.locator, 'Wrong certificate', Styles.Green_valid)
                    # self.assertion.have_style(self.admin_form.limit_flag.locator, 'Wrong certificate', Styles.Green_valid)
                    # self.assertion.have_colour(self.admin_form.https_flag.locator, 'Wrong certificate', Colours.Green_certs)
                    # self.assertion.have_colour(self.admin_form.limit_flag.locator, 'Wrong certificate', Colours.Green_certs)
                except Exception as e:
                    attach_screenshot(self.admin_page.screenshot(), 'certs error')
                    log_message(e)
                    log_message('CERTS IS NOT VALID!!!')
                    pytest.exit()
                else:
                    log_message('Sertificates installed!')
                    self.admin_page.reload()
                    attach_screenshot(self.admin_page.screenshot(), 'Certs')
            # =========================== Checking limits ==========================================================
            # Checking limits
            try:
                self.full_form, self.projects_form = self.projects_page.init_form()
                self.full_form.main_page.click()
                start = start_timer()
                founded = False
                while not founded:
                    timeout = elapsed_time(start, 'Checking for limits...')
                    time.sleep(5)
                    self.projects_page.reload()
                    if timeout >= 120:
                        log_message('No limits, check certs!')
                        pytest.exit()
                        raise TimeoutError
                    actual_limits = self.projects_form._resources_limit.locator.inner_text()
                    log_message(f'Actual limits = {actual_limits}')
                    if int(actual_limits) > 0:
                        founded = True
            except Exception as e:
                attach_screenshot(self.projects_page.screenshot(), 'Limits error_projects')
                attach_screenshot(self.admin_page.screenshot(), 'Limits error_admin')
                log_message('e')
                log_message('NO LIMITS!!!')
                pytest.exit()
            else:
                log_message('Certificates applied!')
                log_message(f'Elapsed time for certs - {timeout} sec')
                attach_screenshot(self.projects_page.screenshot(), 'Limits')
            #=========================== Cleaning Environment ==========================================================
            log_message('Cleaning environment...')
            clear_env(ADMIN_ID)
            # =========================== Creating project ==========================================================
            log_message('Creating project...')
            self.projects_form.add_project.click()
            self.projects_page.wait_for_load()
            self.assertion.check_URL('/projects/new', 'Wrong url', 'Project wasn`t created')
            self.projects_form.input_title.type(PROJECT_NAME)
            self.projects_form.submit.click()
            self.projects_page.wait_for_load()
            attach_screenshot(self.projects_page.screenshot(), 'project_end')
            global project_id
            project_id = self.projects_page.get_project_id()
            self.assertion.check_URL(f'/projects/{project_id}/mosaic_view', 'Wrong url',
                                     'Current page should be mosaic_view')
            self.assertion.check_presence(self.projects_form.success_label.locator, "No empty project title - "
                                                                                    "Project is not created",
                                          'Can`t find success label')
            self.assertion.have_text(self.projects_form.success_label.locator, 'Your project is empty', 'Wrong text',
                                     'Wrong text on a success label')
            log_message(f'Project created, Project_id: {project_id}')
            #=========================== Installing Probe ==========================================================
            log_message('Installing probe...')
            # ===========================1. Downloading ==========================================================
            log_message('Downloading probe.zip...')
            attach_screenshot(self.projects_page.screenshot(), 'probe_start')
            with self.projects_page.expect_download() as download_info:
                self.projects_form.probe_download.click()
            download = download_info.value
            download.save_as(PROBE_E2E / download.suggested_filename)
            log_message('Probe.zip downloaded successfully!')
            # ===========================2. Creating paths and logs ======================================================
            cfg_path = PROBE_E2E / 'lin64/monitor.cfg'
            executable_path = PROBE_E2E / 'lin64/streamMonitor'
            webrtc_path = PROBE_E2E / 'lin64/webrtc'
            log_path = PROBE_E2E / 'logfile.txt'
            with open(log_path, 'w') as log_file:
                pass
            # ===========================3. Unpacking ==========================================================
            log_message('Unpacking probe...')
            try:
                with zipfile.ZipFile(PROBE_E2E / download.suggested_filename, 'r') as zip_ref:
                    zip_ref.extractall(PROBE_E2E)
            except FileExistsError:
                log_message('Probe.zip already exists, deleting...')
                subprocess.call(['sudo', 'rm', '-fr', PROBE_E2E / 'probe.zip'])
                log_message('Probe.zip was deleted')
            else:
                log_message(f'Probe.zip was unpacked into {PROBE_E2E}/probe.zip')
            # ===========================4. Changing monitor.cfg ==========================================================
            log_message('Changing monitor.cfg...')
            try:
                # Probe name repalce function
                def replace_app_description(text, new_value):
                    pattern = r'("AppDescription"\s*:\s*")[^"]*(")'
                    replacement = rf'\1{new_value}\2'
                    return re.sub(pattern, replacement, text)

                # Changing cfg
                with open(cfg_path, 'r') as file:
                    content = file.read()
                    log_message('Probe config before changing:', content)
                    updated_content = replace_app_description(content, 'happypath')
                with open(cfg_path, 'w') as file:
                    file.write(updated_content)
            except(OSError, PermissionError, TypeError, ValueError) as e:
                log_message('Can`t change monitor.cfg')
                raise e
            else:
                log_message('Monitor.cfg changed')
            # ===========================5. Running probe =========================================================
            log_message('Changing permissoins and running probe...')
            try:
                os.chmod(executable_path, 0o755)
                os.chmod(webrtc_path, 0o755)
                os.chmod(log_path, 0o777)
                command = ['sudo', executable_path, '-d', '&']
                with open(log_path, 'w') as logfile:
                    # Start + logs
                    process = subprocess.Popen(
                        command,
                        stdout=logfile,
                        stderr=logfile,
                        universal_newlines=True,
                        bufsize=1
                    )
                    global pid
                    pid = process.pid
                    #log_message(process.poll())
            except(OSError, PermissionError, TypeError, ValueError) as e:
                log_message('Cant start streamMonitor')
                raise e
            else:
                log_message(f'Probe started, pid:{pid}')
                app_id = get_app_id(project_id, 'happypath')
                global probe
                probe = 1
                attach_screenshot(self.projects_page.screenshot(), 'probe_end')
                self.assertion.check_presence(self.full_form.open_dashboard.locator, 'no Probes', 'Probe dont started')
            # =========================== Creating profile =========================================================
            log_message('Creating profile...')
            self.full_form.project_settings.click()
            #self.profiles_page.PATH = actual_profiles_page(project_id)
            self.full_form, self.profiles_form = self.profiles_page.init_form()
            self.full_form.kpi_profiles.click()
            self.profiles_form.locator.locator('.profile_name').click()
            kpi_profile_id = self.profiles_page.get_profile_id()
            self.profiles_form.locator.locator('div.tabs:nth-child(1) > div:nth-child(2) > a:nth-child(1)').click() # TODO добавить якорь
            attach_screenshot(self.profiles_page.screenshot(), 'profile_start')
            self.profiles_form.create_profile.click()
            profile_id = self.profiles_page.get_profile_id()
            self.profiles_form.video_buffer_overflow.check()
            self.profiles_form.task_crash_detected.check()
            self.profiles_form.tos_dscp_changed.check()
            self.profiles_form.tos_dscp_changed_level.select_option('4')
            self.profiles_form.ttl_changed.check()
            self.profiles_form.ttl_changed_level.select_option('1')
            self.profiles_form.maxIAT_error_check.check()
            self.profiles_form.maxIAT_error_level.select_option('3')
            self.profiles_form.maxIAT_error_period.type('20')
            self.profiles_form.maxIAT_error_measure.select_option('s')
            self.profiles_form.maxIAT_error_count.type('5')
            self.profiles_form.maxIAT_error_sound_on.click()
            self.profiles_form.maxIAT_error_sound.check()
            self.profiles_form.maxIAT_error_soundlist.click()
            self.profiles_form.glass_smashing.click()
            self.profiles_form.maxIAT_error_sound_end.check()
            self.profiles_form.maxIAT_error_end_soundlist.click()
            self.profiles_form.glass_toast.click()
            attach_screenshot(self.profiles_page.screenshot(), 'profile_mid')
            self.profiles_form.save.click()
            self.profiles_page.wait_for_load()
            attach_screenshot(self.profiles_page.screenshot(), 'profile_end')
            self.assertion.check_URL(f'{URL}projects/{project_id}/profiles?notif_id={profile_id}', 'Wrong URL',
                                     'Alarm profile wasn`t created')
            log_message(f'Profile with notif_id {profile_id} created...')
            # =========================== Creating task =========================================================
            log_message('Creating task...')
            self.full_form._open_dashboard.click()
            self.full_form.happypath_probe.click()
            #self.probe_page.PATH = actual_probe_page(project_id, app_id)
            self.full_form, self.probe_form = self.probe_page.init_form()
            attach_screenshot(self.probe_page.screenshot(), 'task_start')
            self.probe_form.add_task.click()
            self.probe_form.choose_iptv.click()
            self.probe_form.uri.clear()
            self.probe_form.uri.type(DEFAULT_IPTV_STREAM)
            self.probe_form.name.type('test_happypath')
            self.probe_form.interface.type(self.iface)
            self.probe_form.analysys.select_option('full')
            self.probe_form.video_freeze.check()
            self.probe_form.audio_loudness.check()
            self.probe_form.audio_decodability.check()
            self.probe_form.thumbnail.check()
            self.probe_form.select_profiles.click()
            self.probe_page._page.check(Iptv.KPI_PROFILE + kpi_profile_id)
            attach_screenshot(self.probe_page.screenshot(), 'task_profile')
            self.probe_page._page.check(Iptv.ALARM_PROFILE + profile_id)
            attach_screenshot(self.probe_page.screenshot(), 'task_mid')
            try:
                self.probe_form.submit_profile.click()
            except Exception:
                self.probe_page._page.get_by_role("button", name="OK").click()
            self.probe_form.submit_task.click()
            log_message('Pause 2 secs for screenshot')
            time.sleep(2)
            attach_screenshot(self.probe_page.screenshot(), 'task_started')
            try:
                task_id = get_task_id(project_id, app_id)
            except TimeoutError as e:
                attach_screenshot(self.probe_page.screenshot(), 'Timeout')
                log_message(e)
                log_message('Can`t get task id from AppTasks')
                raise e
            self.probe_page.wait_for_load()
            self.task_locator = self.probe_form.locator.locator(f'#taskid_{task_id}')
            self.probe_page.reload()
            self.task_locator.wait_for(state='visible')
            self.assertion.check_presence(self.task_locator, 'No task', 'Task don`t started')
            log_message('Task started!')
            # =========================== Cheaking canvas =========================================================
            log_message('Checking graphics...')
            self.probe_page._page.click(f'#link_taskid_{task_id}')
            #self.task_page.PATH = actual_task_page(project_id, app_id, task_id)
            log_message('Pause 5 secs for data')
            time.sleep(5)
            self.full_form, self.task_form = self.task_page.init_form()
            log_message('Checking bitrate...')
            self.assertion.check_presence(self.task_form.bitrate_graph.locator, 'No bitrate graph', 'No graph')
            attach_screenshot(self.task_form.bitrate_graph.screenshot(), 'Bitrate graph')
            self.task_form.cc_graph.wait_for_attached()
            log_message('Checking cc...')
            self.assertion.check_presence(self.task_form.cc_graph.locator, 'No cc graph', 'No graph')
            attach_screenshot(self.task_form.cc_graph.screenshot(), 'CC graph')
            self.task_form.iat_graph.wait_for_attached()
            log_message('Checking iat...')
            self.assertion.check_presence(self.task_form.iat_graph.locator, 'No iat graph', 'No graph')
            attach_screenshot(self.task_form.iat_graph.screenshot(), 'IAT graph')
            self.task_form.audio_graph.wait_for_attached()
            log_message('Checking audio...')
            self.assertion.check_presence(self.task_form.audio_graph.locator, 'No audio graph', 'No graph')
            attach_screenshot(self.task_form.audio_graph.screenshot(), 'Audio graph')
            self.task_form.ad_insertion_graph.wait_for_attached()
            log_message('Checking ads...')
            self.assertion.check_presence(self.task_form.ad_insertion_graph.locator, 'No ad insertion graph', 'No graph')
            attach_screenshot(self.task_form.ad_insertion_graph.screenshot(), 'Ad insertion graph')
            self.task_form.thumbnails_graph.wait_for_attached()
            log_message('Checking thumbs...')
            self.assertion.check_presence(self.task_form.thumbnails_graph.locator, 'No thumbnails graph', 'No graph')
            attach_screenshot(self.task_form.thumbnails_graph.screenshot(), 'Thumbnails graph')
            attach_screenshot(self.probe_page.screenshot(), 'task_end')
            log_message('Graphs checked!')
            # =========================== Cheaking views =========================================================
            log_message('Checking views...')
            self.full_form.open_block_view.click()
            self.probe_page.wait_for_load()
            log_message('Checking block view...')
            self.probe_page._page.locator(f'#block_{task_id}').wait_for(state='visible')
            self.assertion.check_URL(f'projects/{project_id}/block_view', 'Wrong url',
                                     'Current page should be block_view')
            attach_screenshot(self.probe_page.screenshot(), 'block_view')
            self.full_form.open_mosaic_view.click()
            self.probe_page.wait_for_load()
            log_message('Checking mosaic view...')
            self.probe_page._page.locator(f'#piece_{task_id}').wait_for(state='visible')
            self.assertion.check_URL(f'projects/{project_id}/mosaic_view', 'Wrong url',
                                     'Current page should be mosaic_view')
            attach_screenshot(self.probe_page.screenshot(), 'mosaic_view')
            self.full_form.open_live_view.click()
            self.probe_page.wait_for_load()
            log_message('Checking live view...')
            self.probe_page._page.locator(f'#taskid_{task_id}').wait_for(state='visible')
            self.assertion.check_URL(f'projects/{project_id}/live_view', 'Wrong url',
                                     'Current page should be live_view')
            attach_screenshot(self.probe_page.screenshot(), 'live_view')
            self.full_form.open_table_view.click()
            self.probe_page.wait_for_load()
            log_message('Checking table view...')
            self.probe_page._page.locator(f'#taskid_{task_id}').wait_for(state='visible')
            self.assertion.check_URL(f'projects/{project_id}/table_view', 'Wrong url',
                                     'Current page should be table_view')
            attach_screenshot(self.probe_page.screenshot(), 'table_view')
            self.full_form.open_alarms_journals.click()
            time.sleep(5)
            log_message('Checking alarm journals...')
            self.probe_page._page.locator('#table_alarm').wait_for(state='visible')
            self.assertion.check_URL(f'projects/{project_id}/alarm_journal', 'Wrong url',
                                     'Current page should be alarm_journal')
            attach_screenshot(self.probe_page.screenshot(), 'alarm_journal')
            self.full_form.open_graph_view.click()
            self.probe_page.wait_for_load()
            log_message('Checking graph view...')
            self.probe_page._page.locator(f'#row_{task_id}').wait_for(state='visible')
            self.assertion.check_URL(f'projects/{project_id}/graphmonitor', 'Wrong url',
                                     'Current page should be live_view')
            attach_screenshot(self.probe_page.screenshot(), 'graph_monitor')
            self.full_form.open_kpi_view.click()
            self.probe_page.wait_for_load()
            log_message('Checking kpi view...')
            self.probe_page._page.locator(f'#taskid_{task_id}').wait_for(state='visible')
            self.assertion.check_URL(f'projects/{project_id}/kpi_view', 'Wrong url',
                                    'Current page should be kpi_view')
            attach_screenshot(self.probe_page.screenshot(), 'kpi_view')
        except PlaywrightTimeoutError as e:
            attach_screenshot(self.probe_page.screenshot(), 'Playwright Timeout, cant find element')
            log_message('Unknown UI error!')
            pytest.exit()
            raise e
        except (ValueError, TypeError, KeyError, OSError, TimeoutError) as e:
            attach_screenshot(self.probe_page.screenshot(), 'New unknown error during test')
            log_message('Unknown test error!')
            log_message(e)
            pytest.exit('Happypath failed!')
            raise e
        finally:
            if probe == 1 and log_file:
                probe_teardown(pid, PROBE_E2E)
            if project_id:
                self.projects_page.delete_project(project_id)
