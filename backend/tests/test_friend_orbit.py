"""
Friend Orbit Backend API Tests
Tests for: archived people, export data, restore, notifications, archetypes
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthAndAuth:
    """Health check and authentication tests"""
    
    def test_health_endpoint(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        print(f"✓ Health check passed: {data}")
    
    def test_telegram_auth_creates_user(self):
        """Test user creation via Telegram auth"""
        response = requests.post(f"{BASE_URL}/api/auth/telegram", json={
            "telegram_id": "TEST_user_111",
            "first_name": "TestUser",
            "username": "testuser111"
        })
        assert response.status_code == 200
        data = response.json()
        assert 'user' in data
        assert data['user']['telegram_id'] == 'TEST_user_111'
        print(f"✓ Auth passed, user created: {data['user']['id']}")
        return data['user']['id']


class TestArchivedPeopleAPI:
    """Tests for archived people endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup_user(self):
        """Create a test user for each test"""
        response = requests.post(f"{BASE_URL}/api/auth/telegram", json={
            "telegram_id": f"TEST_archived_{int(time.time())}",
            "first_name": "ArchivedTest",
            "username": "archivedtestuser"
        })
        self.user_id = response.json()['user']['id']
        yield
    
    def test_get_archived_people_empty(self):
        """Test getting archived people returns empty list when none"""
        response = requests.get(f"{BASE_URL}/api/people/archived?user_id={self.user_id}")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0
        print(f"✓ Empty archived list: {data}")
    
    def test_archive_and_get_archived_people(self):
        """Test archiving a person and retrieving them"""
        # Create a person first
        create_response = requests.post(f"{BASE_URL}/api/people", json={
            "user_id": self.user_id,
            "name": "TEST_ArchiveMe",
            "relationship_type": "friend",
            "archetype": "Anchor"
        })
        assert create_response.status_code == 200
        person_id = create_response.json()['id']
        
        # Archive the person
        archive_response = requests.delete(f"{BASE_URL}/api/people/{person_id}")
        assert archive_response.status_code == 200
        
        # Get archived people - should contain our person
        archived_response = requests.get(f"{BASE_URL}/api/people/archived?user_id={self.user_id}")
        assert archived_response.status_code == 200
        archived_list = archived_response.json()
        assert len(archived_list) == 1
        assert archived_list[0]['name'] == 'TEST_ArchiveMe'
        print(f"✓ Person archived and retrieved: {archived_list[0]['name']}")
    
    def test_restore_archived_person(self):
        """Test restoring an archived person"""
        # Create and archive a person
        create_response = requests.post(f"{BASE_URL}/api/people", json={
            "user_id": self.user_id,
            "name": "TEST_RestoreMe",
            "relationship_type": "family",
            "archetype": "Sage"
        })
        person_id = create_response.json()['id']
        
        # Archive
        requests.delete(f"{BASE_URL}/api/people/{person_id}")
        
        # Restore
        restore_response = requests.post(f"{BASE_URL}/api/people/{person_id}/restore")
        assert restore_response.status_code == 200
        restored = restore_response.json()
        assert restored['archived'] == False
        assert restored['gravity_score'] == 50.0  # Reset gravity
        
        # Verify no longer in archived list
        archived_response = requests.get(f"{BASE_URL}/api/people/archived?user_id={self.user_id}")
        assert len(archived_response.json()) == 0
        
        # Verify in active people list
        active_response = requests.get(f"{BASE_URL}/api/people?user_id={self.user_id}")
        assert len(active_response.json()) == 1
        print(f"✓ Person restored successfully: {restored['name']}")


class TestExportDataAPI:
    """Tests for export user data endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup_user(self):
        """Create a test user with data"""
        response = requests.post(f"{BASE_URL}/api/auth/telegram", json={
            "telegram_id": f"TEST_export_{int(time.time())}",
            "first_name": "ExportTest",
            "username": "exporttestuser"
        })
        self.user_id = response.json()['user']['id']
        
        # Create some people
        for i, archetype in enumerate(['Anchor', 'Spark', 'Sage']):
            requests.post(f"{BASE_URL}/api/people", json={
                "user_id": self.user_id,
                "name": f"TEST_Person_{i}",
                "relationship_type": "friend",
                "archetype": archetype
            })
        yield
    
    def test_export_user_data(self):
        """Test exporting all user data"""
        response = requests.get(f"{BASE_URL}/api/users/{self.user_id}/export")
        assert response.status_code == 200
        data = response.json()
        
        # Verify export structure
        assert 'exported_at' in data
        assert 'version' in data
        assert 'user' in data
        assert 'people' in data
        assert 'meteors' in data
        assert 'stats' in data
        
        # Verify user data
        assert data['user']['id'] == self.user_id
        
        # Verify people count
        assert data['stats']['total_people'] == 3
        print(f"✓ Export data received: {data['stats']}")
    
    def test_export_nonexistent_user(self):
        """Test exporting data for non-existent user returns 404"""
        response = requests.get(f"{BASE_URL}/api/users/non-existent-user-id/export")
        assert response.status_code == 404
        print("✓ Non-existent user returns 404")


class TestNotificationSettings:
    """Tests for notification settings persistence"""
    
    @pytest.fixture(autouse=True)
    def setup_user(self):
        """Create a test user"""
        response = requests.post(f"{BASE_URL}/api/auth/telegram", json={
            "telegram_id": f"TEST_notif_{int(time.time())}",
            "first_name": "NotifTest",
            "username": "notiftestuser"
        })
        self.user_id = response.json()['user']['id']
        yield
    
    def test_default_notification_settings(self):
        """Test default notification settings are true"""
        response = requests.get(f"{BASE_URL}/api/users/{self.user_id}")
        assert response.status_code == 200
        user = response.json()
        assert user['daily_reminder'] == True
        assert user['drift_alerts'] == True
        print(f"✓ Default notifications: daily_reminder={user['daily_reminder']}, drift_alerts={user['drift_alerts']}")
    
    def test_update_notification_settings(self):
        """Test updating notification settings"""
        # Turn off daily reminder
        response = requests.patch(f"{BASE_URL}/api/users/{self.user_id}", json={
            "daily_reminder": False
        })
        assert response.status_code == 200
        assert response.json()['daily_reminder'] == False
        
        # Verify persistence
        get_response = requests.get(f"{BASE_URL}/api/users/{self.user_id}")
        assert get_response.json()['daily_reminder'] == False
        assert get_response.json()['drift_alerts'] == True  # Unchanged
        
        # Turn off drift alerts
        response2 = requests.patch(f"{BASE_URL}/api/users/{self.user_id}", json={
            "drift_alerts": False
        })
        assert response2.status_code == 200
        assert response2.json()['drift_alerts'] == False
        print("✓ Notification settings updated and persisted")


class TestArchetypes:
    """Tests for all archetype types when adding people"""
    
    @pytest.fixture(autouse=True)
    def setup_user(self):
        """Create a test user"""
        response = requests.post(f"{BASE_URL}/api/auth/telegram", json={
            "telegram_id": f"TEST_arch_{int(time.time())}",
            "first_name": "ArchTest",
            "username": "archtestuser"
        })
        self.user_id = response.json()['user']['id']
        yield
    
    @pytest.mark.parametrize("archetype", ["Anchor", "Spark", "Sage", "Comet"])
    def test_create_person_with_archetype(self, archetype):
        """Test creating person with each archetype"""
        response = requests.post(f"{BASE_URL}/api/people", json={
            "user_id": self.user_id,
            "name": f"TEST_{archetype}Person",
            "relationship_type": "friend",
            "archetype": archetype
        })
        assert response.status_code == 200
        data = response.json()
        assert data['archetype'] == archetype
        assert data['name'] == f"TEST_{archetype}Person"
        print(f"✓ Created person with archetype: {archetype}")


class TestPermanentDelete:
    """Tests for permanent delete functionality"""
    
    @pytest.fixture(autouse=True)
    def setup_user(self):
        """Create a test user"""
        response = requests.post(f"{BASE_URL}/api/auth/telegram", json={
            "telegram_id": f"TEST_perm_{int(time.time())}",
            "first_name": "PermDeleteTest",
            "username": "permdeletetestuser"
        })
        self.user_id = response.json()['user']['id']
        yield
    
    def test_permanent_delete_archived_person(self):
        """Test permanently deleting an archived person"""
        # Create a person
        create_response = requests.post(f"{BASE_URL}/api/people", json={
            "user_id": self.user_id,
            "name": "TEST_DeleteForever",
            "relationship_type": "friend",
            "archetype": "Comet"
        })
        person_id = create_response.json()['id']
        
        # Archive first
        requests.delete(f"{BASE_URL}/api/people/{person_id}")
        
        # Permanent delete
        perm_response = requests.delete(f"{BASE_URL}/api/people/{person_id}/permanent")
        assert perm_response.status_code == 200
        
        # Verify person is gone completely
        get_response = requests.get(f"{BASE_URL}/api/people/{person_id}")
        assert get_response.status_code == 404
        
        # Verify not in archived list either
        archived_response = requests.get(f"{BASE_URL}/api/people/archived?user_id={self.user_id}")
        assert len(archived_response.json()) == 0
        print("✓ Person permanently deleted")


class TestSettingsTabsAPI:
    """Tests for settings-related endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup_user(self):
        """Create a test user"""
        response = requests.post(f"{BASE_URL}/api/auth/telegram", json={
            "telegram_id": f"TEST_settings_{int(time.time())}",
            "first_name": "SettingsTest",
            "username": "settingstestuser"
        })
        self.user_id = response.json()['user']['id']
        yield
    
    def test_get_user_profile(self):
        """Test getting user profile for Account tab"""
        response = requests.get(f"{BASE_URL}/api/users/{self.user_id}")
        assert response.status_code == 200
        user = response.json()
        assert 'display_name' in user
        assert 'timezone' in user
        print(f"✓ User profile: {user['display_name']}")
    
    def test_update_display_name(self):
        """Test updating display name"""
        response = requests.patch(f"{BASE_URL}/api/users/{self.user_id}", json={
            "display_name": "TEST_NewName"
        })
        assert response.status_code == 200
        assert response.json()['display_name'] == "TEST_NewName"
        
        # Verify persistence
        get_response = requests.get(f"{BASE_URL}/api/users/{self.user_id}")
        assert get_response.json()['display_name'] == "TEST_NewName"
        print("✓ Display name updated")
    
    def test_update_orbit_settings(self):
        """Test updating orbit settings"""
        response = requests.patch(f"{BASE_URL}/api/users/{self.user_id}", json={
            "inner_circle_size": 8,
            "drift_strictness": "strict"
        })
        assert response.status_code == 200
        assert response.json()['inner_circle_size'] == 8
        assert response.json()['drift_strictness'] == "strict"
        print("✓ Orbit settings updated")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
