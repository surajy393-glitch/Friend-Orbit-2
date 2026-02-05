"""
Friend Orbit - Gravity System Tests
Tests for: 0% starting gravity, +2% per interaction, distance calculation,
negative gravity visibility rules, flat 2D orbit system

New rules:
- New people start at 0% gravity (outer rim)
- Log Interaction: +2% gravity per interaction
- Each day missed: -4% gravity decay
- Negative gravity planets hidden from universe view
- Distance formula: MAX_DISTANCE=180, MIN_DISTANCE=50
  distance = 180 - (gravity/100 * 130)
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Storage for test users
_gravity_test_users = {}

def get_or_create_user(test_name: str):
    """Get existing user or create a new one. Returns (user_id, telegram_id)"""
    if test_name in _gravity_test_users:
        return _gravity_test_users[test_name]
    
    telegram_id = f"GTEST_{test_name}_{uuid.uuid4().hex[:8]}"
    response = requests.post(f"{BASE_URL}/api/auth/telegram", json={
        "telegram_id": telegram_id,
        "display_name": f"Gravity Test {test_name}"
    })
    if response.status_code == 200:
        user_id = response.json()['user']['id']
        _gravity_test_users[test_name] = (user_id, telegram_id)
        return (user_id, telegram_id)
    return (None, None)


class TestNewPersonStartsAtZeroGravity:
    """Test that new people start at 0% gravity and 180px distance (outer rim)"""
    
    def test_new_person_gravity_zero(self):
        """New person should start at 0% gravity"""
        user_id, _ = get_or_create_user("start_gravity")
        
        response = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_NewPlanet",
            "relationship_type": "friend",
            "archetype": "Anchor"
        })
        assert response.status_code == 200, f"Create failed: {response.text}"
        person = response.json()
        
        # Assert gravity starts at 0%
        assert person['gravity_score'] == 0.0, f"Expected 0% gravity, got {person['gravity_score']}"
        print(f"✓ New person starts at 0% gravity: {person['gravity_score']}%")
    
    def test_new_person_distance_max(self):
        """New person should start at 180px distance (outer rim)"""
        user_id, _ = get_or_create_user("start_distance")
        
        response = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_OuterRim",
            "relationship_type": "friend",
            "archetype": "Spark"
        })
        assert response.status_code == 200
        person = response.json()
        
        # Assert distance is 180px (outer rim)
        assert person['distance_from_sun'] == 180, f"Expected 180px, got {person['distance_from_sun']}"
        print(f"✓ New person starts at max distance: {person['distance_from_sun']}px")
    
    def test_new_person_in_outer_zone(self):
        """New person should be in 'outer' zone"""
        user_id, _ = get_or_create_user("start_zone")
        
        response = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_ZoneCheck",
            "relationship_type": "family"
        })
        assert response.status_code == 200
        person = response.json()
        
        # Get the person to check orbit_zone
        get_response = requests.get(f"{BASE_URL}/api/people/{person['id']}")
        assert get_response.status_code == 200
        person_data = get_response.json()
        
        # With 0% gravity, should be in outer zone
        assert person_data['orbit_zone'] == 'outer', f"Expected outer zone, got {person_data['orbit_zone']}"
        print(f"✓ New person is in outer zone: {person_data['orbit_zone']}")


class TestInteractionIncreasesGravity:
    """Test Log Interaction increases gravity by exactly +2%"""
    
    def test_single_interaction_plus_2_percent(self):
        """Single interaction should add exactly +2% gravity"""
        user_id, _ = get_or_create_user("interact_single")
        
        # Create person (starts at 0%)
        create_res = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_Interact1",
            "relationship_type": "friend"
        })
        assert create_res.status_code == 200
        person_id = create_res.json()['id']
        initial_gravity = create_res.json()['gravity_score']
        
        # Log interaction
        interact_res = requests.post(f"{BASE_URL}/api/people/{person_id}/interaction")
        assert interact_res.status_code == 200
        result = interact_res.json()
        
        # Assert +2% increase
        expected_gravity = initial_gravity + 2
        assert result['gravity_score'] == expected_gravity, f"Expected {expected_gravity}%, got {result['gravity_score']}"
        assert result['score_change'] == 2, f"Expected score_change=2, got {result['score_change']}"
        print(f"✓ Interaction increased gravity by +2%: {initial_gravity}% -> {result['gravity_score']}%")
    
    def test_multiple_interactions_cumulative(self):
        """Multiple interactions should add +2% each time"""
        user_id, _ = get_or_create_user("interact_multi")
        
        create_res = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_MultiInteract",
            "relationship_type": "friend"
        })
        assert create_res.status_code == 200
        person_id = create_res.json()['id']
        
        # Log 5 interactions
        for i in range(5):
            requests.post(f"{BASE_URL}/api/people/{person_id}/interaction")
        
        # Get final gravity
        get_res = requests.get(f"{BASE_URL}/api/people/{person_id}")
        assert get_res.status_code == 200
        final_gravity = get_res.json()['gravity_score']
        
        # 0% + (5 * 2%) = 10%
        assert final_gravity == 10, f"Expected 10% after 5 interactions, got {final_gravity}"
        print(f"✓ 5 interactions: 0% -> 10% (correct)")
    
    def test_interaction_max_cap_100_percent(self):
        """Gravity should cap at 100%"""
        user_id, _ = get_or_create_user("interact_cap")
        
        create_res = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_CapTest",
            "relationship_type": "partner"  # high value
        })
        assert create_res.status_code == 200
        person_id = create_res.json()['id']
        
        # Log 60 interactions (should go from 0% to 100%, capped)
        # 60 * 2 = 120%, but should cap at 100
        for i in range(60):
            requests.post(f"{BASE_URL}/api/people/{person_id}/interaction")
        
        get_res = requests.get(f"{BASE_URL}/api/people/{person_id}")
        assert get_res.status_code == 200
        final_gravity = get_res.json()['gravity_score']
        
        assert final_gravity == 100, f"Expected 100% (capped), got {final_gravity}"
        print(f"✓ Gravity caps at 100%: {final_gravity}%")


class TestDistanceCalculation:
    """Test distance from sun calculation based on gravity"""
    
    def test_distance_decreases_with_gravity(self):
        """Higher gravity should mean closer to sun (lower distance)"""
        user_id, _ = get_or_create_user("distance_calc")
        
        create_res = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_Distance",
            "relationship_type": "friend"
        })
        assert create_res.status_code == 200
        person_id = create_res.json()['id']
        initial_distance = create_res.json()['distance_from_sun']
        
        # Log interaction
        interact_res = requests.post(f"{BASE_URL}/api/people/{person_id}/interaction")
        assert interact_res.status_code == 200
        
        new_distance = interact_res.json()['distance_from_sun']
        distance_change = interact_res.json().get('distance_change', 0)
        
        # Distance should decrease
        assert new_distance < initial_distance, f"Distance should decrease: {initial_distance} -> {new_distance}"
        assert distance_change > 0, f"Expected positive distance_change (closer), got {distance_change}"
        print(f"✓ Distance decreased: {initial_distance}px -> {new_distance}px (change: {distance_change}px)")
    
    def test_distance_formula_correct(self):
        """Distance = 180 - (gravity/100 * 130)"""
        user_id, _ = get_or_create_user("distance_formula")
        
        create_res = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_Formula",
            "relationship_type": "friend"
        })
        assert create_res.status_code == 200
        person_id = create_res.json()['id']
        
        # Log 50 interactions to get to 100% gravity
        for i in range(50):
            requests.post(f"{BASE_URL}/api/people/{person_id}/interaction")
        
        get_res = requests.get(f"{BASE_URL}/api/people/{person_id}")
        person = get_res.json()
        
        gravity = person['gravity_score']
        distance = person['distance_from_sun']
        
        # Formula: 180 - (gravity/100 * 130)
        expected_distance = round(180 - ((gravity / 100) * 130))
        
        # Allow some rounding tolerance
        assert abs(distance - expected_distance) <= 1, f"Expected distance ~{expected_distance}px, got {distance}px for {gravity}%"
        print(f"✓ Distance formula correct: gravity={gravity}%, distance={distance}px (expected ~{expected_distance}px)")


class TestGravityZones:
    """Test orbit zones based on gravity score"""
    
    def test_zone_outer_below_30(self):
        """0-29% gravity should be outer zone"""
        user_id, _ = get_or_create_user("zone_outer")
        
        create_res = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_OuterZone",
            "relationship_type": "friend"
        })
        assert create_res.status_code == 200
        person_id = create_res.json()['id']
        
        # 10 interactions = 20% gravity (outer)
        for i in range(10):
            requests.post(f"{BASE_URL}/api/people/{person_id}/interaction")
        
        get_res = requests.get(f"{BASE_URL}/api/people/{person_id}")
        person = get_res.json()
        
        assert person['gravity_score'] == 20
        assert person['orbit_zone'] == 'outer', f"Expected outer zone for 20%, got {person['orbit_zone']}"
        print(f"✓ 20% gravity = outer zone")
    
    def test_zone_goldilocks_30_to_59(self):
        """30-59% gravity should be goldilocks zone"""
        user_id, _ = get_or_create_user("zone_gold")
        
        create_res = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_GoldilocksZone",
            "relationship_type": "friend"
        })
        assert create_res.status_code == 200
        person_id = create_res.json()['id']
        
        # 20 interactions = 40% gravity (goldilocks)
        for i in range(20):
            requests.post(f"{BASE_URL}/api/people/{person_id}/interaction")
        
        get_res = requests.get(f"{BASE_URL}/api/people/{person_id}")
        person = get_res.json()
        
        assert person['gravity_score'] == 40
        assert person['orbit_zone'] == 'goldilocks', f"Expected goldilocks zone for 40%, got {person['orbit_zone']}"
        print(f"✓ 40% gravity = goldilocks zone")
    
    def test_zone_inner_60_plus(self):
        """60%+ gravity should be inner zone"""
        user_id, _ = get_or_create_user("zone_inner")
        
        create_res = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_InnerZone",
            "relationship_type": "partner"
        })
        assert create_res.status_code == 200
        person_id = create_res.json()['id']
        
        # 35 interactions = 70% gravity (inner)
        for i in range(35):
            requests.post(f"{BASE_URL}/api/people/{person_id}/interaction")
        
        get_res = requests.get(f"{BASE_URL}/api/people/{person_id}")
        person = get_res.json()
        
        assert person['gravity_score'] == 70
        assert person['orbit_zone'] == 'inner', f"Expected inner zone for 70%, got {person['orbit_zone']}"
        print(f"✓ 70% gravity = inner zone")


class TestNegativeGravityFiltering:
    """Test that negative gravity planets are handled correctly
    Note: We can't directly test gravity decay without time manipulation,
    but we can verify the API returns proper orbit_zone data"""
    
    def test_people_list_returns_gravity_scores(self):
        """Verify people list includes gravity scores for filtering"""
        user_id, _ = get_or_create_user("negative_list")
        
        # Create a couple people
        for name in ["GTEST_Neg1", "GTEST_Neg2"]:
            requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
                "name": name,
                "relationship_type": "friend"
            })
        
        # Get people list
        response = requests.get(f"{BASE_URL}/api/people?user_id={user_id}")
        assert response.status_code == 200
        people = response.json()
        
        # Verify gravity_score is returned for each
        for person in people:
            assert 'gravity_score' in person, f"Missing gravity_score for {person['name']}"
        
        print(f"✓ People list includes gravity_score for all {len(people)} people")


class TestInteractionResponseDetails:
    """Test that interaction response includes all required details"""
    
    def test_interaction_response_fields(self):
        """Interaction response should include score_change and distance_change"""
        user_id, _ = get_or_create_user("interact_response")
        
        create_res = requests.post(f"{BASE_URL}/api/people?user_id={user_id}", json={
            "name": "GTEST_ResponseCheck",
            "relationship_type": "friend"
        })
        assert create_res.status_code == 200
        person_id = create_res.json()['id']
        
        interact_res = requests.post(f"{BASE_URL}/api/people/{person_id}/interaction")
        assert interact_res.status_code == 200
        result = interact_res.json()
        
        # Check required fields
        assert 'gravity_score' in result
        assert 'distance_from_sun' in result
        assert 'orbit_zone' in result
        assert 'score_change' in result
        assert 'distance_change' in result
        assert 'last_interaction' in result
        
        print(f"✓ Interaction response has all fields: gravity={result['gravity_score']}%, distance={result['distance_from_sun']}px, score_change=+{result['score_change']}%")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
