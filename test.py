#!/usr/bin/env python3
"""
Test script for elevation service using reference data points
"""
import requests
import json
import time

BASE_URL = "http://localhost:8010"

# Reference data points with known elevations
REFERENCE_POINTS = [
    {"lat": -22.55941, "lng": 17.08323, "expected": 1655, "location": "Namibia"},
    {"lat": 22.3700556, "lng": 114.1535941, "expected": 271, "location": "Hong Kong"},
    {"lat": 46.8131873, "lng": 8.22421, "expected": 1302, "location": "Switzerland (Matterhorn area)"},
    {"lat": 68.681955, "lng": 33.823624, "expected": 206, "location": "Northern Norway"},
    {"lat": 0, "lng": 0, "expected": -4934, "location": "Atlantic Ocean"},
]

def test_health():
    """Test health endpoint"""
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=10)
        if response.status_code == 200:
            print("[PASS] Health check: Service is running")
            return True
        else:
            print(f"[FAIL] Health check failed: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"[FAIL] Health check failed: {e}")
        return False

def test_single_point(point):
    """Test a single reference point"""
    lat, lng = point["lat"], point["lng"]
    expected = point["expected"]
    location = point["location"]
    
    try:
        response = requests.get(
            f"{BASE_URL}/elevation?locations={lat},{lng}", 
            timeout=5
        )
        
        if response.status_code != 200:
            print(f"[FAIL] {location}: HTTP {response.status_code}")
            return None
            
        data = response.json()
        if data["status"] != "OK" or not data["results"]:
            print(f"[FAIL] {location}: Invalid response format")
            return None
            
        actual = data["results"][0]["elevation"]
        difference = abs(actual - expected)
        accuracy_percent = (1 - difference / expected) * 100 if expected != 0 else 0
        
        status = "PASS" if difference <= 50 else "WARN" if difference <= 100 else "FAIL"
        
        print(f"[{status}] {location}:")
        print(f"   Coordinates: ({lat}, {lng})")
        print(f"   Expected: {expected}m")
        print(f"   Actual: {actual}m")
        print(f"   Difference: {difference}m")
        print(f"   Accuracy: {accuracy_percent:.1f}%")
        print()
        
        return {
            "location": location,
            "coordinates": (lat, lng),
            "expected": expected,
            "actual": actual,
            "difference": difference,
            "accuracy_percent": accuracy_percent
        }
        
    except requests.exceptions.RequestException as e:
        print(f"[FAIL] {location}: Request failed - {e}")
        return None
    except Exception as e:
        print(f"[FAIL] {location}: Error - {e}")
        return None

def test_batch_request():
    """Test all points in a single batch request"""
    print("Testing batch request...")
    
    locations_str = "|".join([f"{p['lat']},{p['lng']}" for p in REFERENCE_POINTS])
    
    try:
        response = requests.get(
            f"{BASE_URL}/elevation?locations={locations_str}",
            timeout=10
        )
        
        if response.status_code != 200:
            print(f"[FAIL] Batch request failed: HTTP {response.status_code}")
            return
            
        data = response.json()
        if data["status"] != "OK":
            print(f"[FAIL] Batch request failed: {data}")
            return
            
        print("[PASS] Batch request successful")
        print(f"   Retrieved {len(data['results'])} elevation points")
        
        for i, result in enumerate(data["results"]):
            ref_point = REFERENCE_POINTS[i]
            actual = result["elevation"]
            expected = ref_point["expected"]
            difference = abs(actual - expected)
            print(f"   {ref_point['location']}: {actual}m (expected {expected}m, diff: {difference}m)")
        
    except Exception as e:
        print(f"[FAIL] Batch request error: {e}")

def calculate_summary(results):
    """Calculate and display test summary"""
    if not results:
        print("[FAIL] No valid results to summarize")
        return
        
    valid_results = [r for r in results if r is not None]
    if not valid_results:
        print("[FAIL] No valid results to summarize")
        return
    
    total_points = len(valid_results)
    avg_difference = sum(r["difference"] for r in valid_results) / total_points
    avg_accuracy = sum(r["accuracy_percent"] for r in valid_results) / total_points
    
    accurate_points = sum(1 for r in valid_results if r["difference"] <= 50)
    reasonable_points = sum(1 for r in valid_results if r["difference"] <= 100)
    
    print("SUMMARY:")
    print(f"   Total points tested: {total_points}")
    print(f"   Average difference: {avg_difference:.1f}m")
    print(f"   Average accuracy: {avg_accuracy:.1f}%")
    print(f"   Points within 50m: {accurate_points}/{total_points} ({accurate_points/total_points*100:.1f}%)")
    print(f"   Points within 100m: {reasonable_points}/{total_points} ({reasonable_points/total_points*100:.1f}%)")
    
    if avg_difference <= 50:
        print("Overall assessment: EXCELLENT accuracy")
    elif avg_difference <= 100:
        print("Overall assessment: GOOD accuracy")
    elif avg_difference <= 200:
        print("Overall assessment: ACCEPTABLE accuracy")
    else:
        print("Overall assessment: POOR accuracy")

def main():
    print("ELEVATION SERVICE REFERENCE DATA TEST")
    print("=" * 50)
    
    # Test service health
    if not test_health():
        print("Service is not available. Please start the service first.")
        return
    
    print(f"\nTesting {len(REFERENCE_POINTS)} reference points...")
    print("-" * 50)
    
    results = []
    
    # Test each point individually
    for i, point in enumerate(REFERENCE_POINTS, 1):
        print(f"Testing point {i}/{len(REFERENCE_POINTS)}...")
        result = test_single_point(point)
        results.append(result)
        
        # No delay needed for cached tiles
    
    print("-" * 50)
    
    # Test batch request
    test_batch_request()
    
    print("\n" + "=" * 50)
    calculate_summary(results)

if __name__ == "__main__":
    main()
