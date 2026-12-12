    @testcase(['13364'], 'App_list') # TODO testcase
    @mark.parametrize('app_status', ['all', 'active', 'stopped'])
    def test_app_list(self, setup, app_status):
        response = app_list(PROJECT_ID, ADMIN_ID, app_status)
        attach_json(response.content, 'Response')
        data = response.json()
        assert response.status_code == 201
        assert 'result' in response.json()['reply'][0]
        if app_status == 'all':
            for item in data["reply"][0]["result"]:
                if item['app_id'] == APP_ID:
                    assert item['alive'] == True
                if item['app_id'] == APP_ID_2:
                    assert item['alive'] == False
        elif app_status == 'active':
            assert data['reply'][0]["result"][0]['app_id'] == APP_ID
            assert data['reply'][0]["result"][0]['name'] == 'parameters'
        elif app_status == 'stopped':
            assert data['reply'][0]["result"][0]['app_id'] == APP_ID_2
            assert data['reply'][0]["result"][0]['name'] == 'stopped_probe'

    @testcase(['13365'], 'App_state') # TODO testcase
    def test_app_state(self, setup):
        response = app_state(PROJECT_ID, ADMIN_ID, APP_IDS)
        attach_json(response.content, 'Response')
        data = response.json()
        assert response.status_code == 201
        assert 'result' in response.json()['reply'][0]
        for item in data["reply"][0]["result"]:
            if item['app_id'] == APP_ID:
                assert item['status'] == 'active'
            if item['app_id'] == APP_ID_2:
                assert item['alive'] == 'not started'

    @testcase(['13366'], 'App_tasks') # TODO testcase
    def test_app_tasks(self, setup):
        response = app_tasks(PROJECT_ID, ADMIN_ID, APP_IDS)
        attach_json(response.content, 'Response')
        data = response.json()
        assert response.status_code == 201
        assert 'result' in response.json()['reply'][0]
        for item in data["reply"][0]["result"]:
            if item['app_id'] == APP_ID:
                assert GTASK_ID in item['live_tasks']
