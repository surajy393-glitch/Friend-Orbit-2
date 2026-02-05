"""
Friend Orbit Backend API Tests
Tests for: archived people, export data, restore, notifications, archetypes

NOTE: Backend has inconsistency - GET /users/{id} uses telegram_id but 
PATCH/POST uses user.id (UUID). Tests adapted accordingly.
"""
import pytest
import requests
import os
import time
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Global test user storage - stores both telegram_id and user_id
_test_users = {}

def get_or_create_user(test_name: str):
    """Get existing user or create a new one. Returns (user_id, telegram_id)"""
    if test_name in _test_users:
        return _test_users[test_name]
    
    telegram_id = f"TEST_{test_name}_{uuid.uuid4().hex[:8]}"
    response = requests.post(f"{BASE_URL}/api/auth/telegram", json={
        "telegram_id": telegram_id,
        "first_name": test_name,
        "username": f"test_{test_name}"
    })
    if response.status_code == 200:
        user_id = response.json()['user']['id']
        _test_users[test_name] = (user_id, telegram_id)
        return (user_id, telegram_id)
    return (None, None)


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
            "telegram_id": f"TEST_auth_{uuid.uuid4().hex[:8]}",
            "first_name": "TestUser",
            "username": "testuser111"
        })
        assert response.status_code == 200
        data = response.json()
        assert 'user' in data
        assert 'id' in data['user']
        print(f"✓ Auth passed, user created: {data['user']['id']}")


class TestArchivedPeopleAPI:
    """Tests for archived people endpoint"""
    
    def test_get_archived_people_empty(self):
        """Test getting archived people returns empty list when none"""
        user_id, _ = get_or_create_user("archived_empty")
        response = requests.get(f"{BASE_URL}/api/people/archived?user_id={user_id}")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Archived list returned: {len(data)} items")
    
    def test_archive_and_get_archived_people(self):
        """Test archiving a person and retrieving them"""
        user_id, _ = get_or_create_user("archived_test")
        
        # Create a person first (note: user_id is query param)
        create_response = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "TEST_ArchiveMe",
            "relationship_type": "friend",
            "archetype": "Anchor"
        })
        assert create_response.status_code == 200, f"Create failed: {create_response.json()}"
        person_id = create_response.json()['id']
        
        # Archive the person
        archive_response = requests.delete(f"{BASE_URL}/api/people/{person_id}")
        assert archive_response.status_code == 200
        
        # Get archived people - should contain our person
        archived_response = requests.get(f"{BASE_URL}/api/people/archived?user_id={user_id}")
        assert archived_response.status_code == 200
        archived_list = archived_response.json()
        archived_names = [p['name'] for p in archived_list]
        assert 'TEST_ArchiveMe' in archived_names
        print(f"✓ Person archived and retrieved in list")
    
    def test_restore_archived_person(self):
        """Test restoring an archived person"""
        user_id, _ = get_or_create_user("restore_test")
        
        # Create person
        create_response = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "TEST_RestoreMe",
            "relationship_type": "family",
            "archetype": "Sage"
        })
        assert create_response.status_code == 200, f"Create failed: {create_response.json()}"
        person_id = create_response.json()['id']
        
        # Archive
        archive_res = requests.delete(f"{BASE_URL}/api/people/{person_id}")
        assert archive_res.status_code == 200
        
        # Verify archived
        archived_response = requests.get(f"{BASE_URL}/api/people/archived?user_id={user_id}")
        archived_ids = [p['id'] for p in archived_response.json()]
        assert person_id in archived_ids, "Person not in archived list"
        
        # Restore
        restore_response = requests.post(f"{BASE_URL}/api/people/{person_id}/restore")
        assert restore_response.status_code == 200, f"Restore failed: {restore_response.json()}"
        restored = restore_response.json()
        assert restored['archived'] == False
        assert restored['gravity_score'] == 50.0  # Reset gravity
        print(f"✓ Person restored successfully: {restored['name']}")


class TestExportDataAPI:
    """Tests for export user data endpoint"""
    
    def test_export_user_data(self):
        """Test exporting all user data"""
        user_id, _ = get_or_create_user("export_test")
        
        # Create some people for this user
        for i, archetype in enumerate(['Anchor', 'Spark']):
            requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
                "name": f"TEST_ExportPerson_{i}",
                "relationship_type": "friend",
                "archetype": archetype
            })
        
        response = requests.get(f"{BASE_URL}/api/users/{user_id}/export")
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
        assert data['user']['id'] == user_id
        
        # Verify people count (should have at least 2 we created)
        assert data['stats']['total_people'] >= 2
        print(f"✓ Export data received: {data['stats']}")
    
    def test_export_nonexistent_user(self):
        """Test exporting data for non-existent user returns 404"""
        response = requests.get(f"{BASE_URL}/api/users/non-existent-user-id/export")
        assert response.status_code == 404
        print("✓ Non-existent user returns 404")


class TestNotificationSettings:
    """Tests for notification settings persistence
    
    NOTE: GET /users/{id} uses telegram_id (not UUID), while PATCH uses UUID
    """
    
    def test_default_notification_settings(self):
        """Test default notification settings are true"""
        user_id, telegram_id = get_or_create_user("notif_default")
        # Use telegram_id for GET
        response = requests.get(f"{BASE_URL}/api/users/{telegram_id}")
        assert response.status_code == 200, f"Get user failed: {response.json()}"
        user = response.json()
        assert user['daily_reminder'] == True
        assert user['drift_alerts'] == True
        print(f"✓ Default notifications: daily_reminder={user['daily_reminder']}, drift_alerts={user['drift_alerts']}")
    
    def test_update_notification_settings(self):
        """Test updating notification settings"""
        user_id, telegram_id = get_or_create_user("notif_update")
        
        # Turn off daily reminder (PATCH uses user_id UUID)
        response = requests.patch(f"{BASE_URL}/api/users/{user_id}", json={
            "daily_reminder": False
        })
        assert response.status_code == 200
        assert response.json()['daily_reminder'] == False
        
        # Verify persistence (GET uses telegram_id)
        get_response = requests.get(f"{BASE_URL}/api/users/{telegram_id}")
        assert get_response.json()['daily_reminder'] == False
        
        # Turn off drift alerts
        response2 = requests.patch(f"{BASE_URL}/api/users/{user_id}", json={
            "drift_alerts": False
        })
        assert response2.status_code == 200
        assert response2.json()['drift_alerts'] == False
        print("✓ Notification settings updated and persisted")


class TestArchetypes:
    """Tests for all archetype types when adding people"""
    
    @pytest.mark.parametrize("archetype", ["Anchor", "Spark", "Sage", "Comet"])
    def test_create_person_with_archetype(self, archetype):
        """Test creating person with each archetype"""
        user_id, _ = get_or_create_user(f"arch_{archetype}")
        
        response = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": f"TEST_{archetype}Person",
            "relationship_type": "friend",
            "archetype": archetype
        })
        assert response.status_code == 200, f"Create failed: {response.json()}"
        data = response.json()
        assert data['archetype'] == archetype
        assert data['name'] == f"TEST_{archetype}Person"
        print(f"✓ Created person with archetype: {archetype}")


class TestPermanentDelete:
    """Tests for permanent delete functionality"""
    
    def test_permanent_delete_archived_person(self):
        """Test permanently deleting an archived person"""
        user_id, _ = get_or_create_user("perm_delete")
        
        # Create a person
        create_response = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "TEST_DeleteForever",
            "relationship_type": "friend",
            "archetype": "Comet"
        })
        assert create_response.status_code == 200, f"Create failed: {create_response.json()}"
        person_id = create_response.json()['id']
        
        # Archive first
        requests.delete(f"{BASE_URL}/api/people/{person_id}")
        
        # Permanent delete
        perm_response = requests.delete(f"{BASE_URL}/api/people/{person_id}/permanent")
        assert perm_response.status_code == 200
        
        # Verify person is gone completely
        get_response = requests.get(f"{BASE_URL}/api/people/{person_id}")
        assert get_response.status_code == 404
        print("✓ Person permanently deleted")


class TestSettingsTabsAPI:
    """Tests for settings-related endpoints
    
    NOTE: GET /users/{id} uses telegram_id (not UUID), while PATCH uses UUID
    """
    
    def test_get_user_profile(self):
        """Test getting user profile for Account tab"""
        user_id, telegram_id = get_or_create_user("settings_profile")
        # GET uses telegram_id
        response = requests.get(f"{BASE_URL}/api/users/{telegram_id}")
        assert response.status_code == 200, f"Get user failed: {response.json()}"
        user = response.json()
        assert 'display_name' in user
        assert 'timezone' in user
        print(f"✓ User profile: {user['display_name']}")
    
    def test_update_display_name(self):
        """Test updating display name"""
        user_id, telegram_id = get_or_create_user("settings_display")
        
        # PATCH uses user_id UUID
        response = requests.patch(f"{BASE_URL}/api/users/{user_id}", json={
            "display_name": "TEST_NewName"
        })
        assert response.status_code == 200
        assert response.json()['display_name'] == "TEST_NewName"
        
        # Verify persistence (GET uses telegram_id)
        get_response = requests.get(f"{BASE_URL}/api/users/{telegram_id}")
        assert get_response.json()['display_name'] == "TEST_NewName"
        print("✓ Display name updated")
    
    def test_update_orbit_settings(self):
        """Test updating orbit settings"""
        user_id, _ = get_or_create_user("settings_orbit")
        
        response = requests.patch(f"{BASE_URL}/api/users/{user_id}", json={
            "inner_circle_size": 8,
            "drift_strictness": "strict"
        })
        assert response.status_code == 200
        assert response.json()['inner_circle_size'] == 8
        assert response.json()['drift_strictness'] == "strict"
        print("✓ Orbit settings updated")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
