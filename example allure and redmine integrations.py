import functools
from typing import Callable

import allure


def testcase(ids: list[str], title: str, description: str = ''):
    def decorator(test_function: Callable):
        if len(ids) <= 0:
            @allure.title(title)
            @allure.description(description)
            @functools.wraps(test_function)
            def wrapper(*args, **kwargs):

                return test_function(*args, **kwargs)
            return wrapper

        testcase_id = ids[0]

        @testcase(ids[1:], title, description)
        @allure.testcase(f'https://redmine.elecard.net.ru/issues/{testcase_id}', f'#{testcase_id}')
        @functools.wraps(test_function)
        def wrapper(*args, **kwargs):
            return test_function(*args, **kwargs)
        return wrapper

    return decorator

def attach_screenshot(png_bytes, name):
    allure.attach(
        png_bytes,
        name=name,
        attachment_type=allure.attachment_type.PNG)

def attach_video(video, name):
    allure.attach(
        video,
        name=name,
        attachment_type=allure.attachment_type.WEBM)

def attach_json(json_bytes, name):
    allure.attach(
        json_bytes,
        name=name,
        attachment_type=allure.attachment_type.JSON
    )

def attach_log(file_path, name):
    with open(file_path, 'r') as f:
        file_bytes = f.read()
        allure.attach(
            file_bytes,
            name=name,
            attachment_type=allure.attachment_type.TEXT
        )

def attach_pcap(file_path, name):
    allure.attach(
        file_path,
        name=name,
        attachment_type=allure.attachment_type.PCAP
    )

def attach_csv(file_path, name):
    allure.attach(
        file_path,
        name=name,
        attachment_type=allure.attachment_type.CSV
    )
