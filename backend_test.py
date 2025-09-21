import requests
import sys
import json
from datetime import datetime

class CarbonCalculatorAPITester:
    def __init__(self, base_url="https://carbon-genius.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0

    def run_test(self, name, method, endpoint, expected_status, data=None, timeout=30):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=timeout)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=timeout)

            print(f"   Status Code: {response.status_code}")
            
            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                    return True, response_data
                except:
                    return True, response.text
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except requests.exceptions.Timeout:
            print(f"❌ Failed - Request timed out after {timeout} seconds")
            return False, {}
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        return self.run_test("Root Endpoint", "GET", "", 200)

    def test_status_endpoints(self):
        """Test status check endpoints"""
        # Test creating a status check
        status_data = {"client_name": "test_client"}
        success, response = self.run_test("Create Status Check", "POST", "status", 200, status_data)
        
        if success:
            # Test getting status checks
            self.run_test("Get Status Checks", "GET", "status", 200)
        
        return success

    def test_carbon_calculation_single_activity(self):
        """Test carbon calculation with single activities"""
        test_cases = [
            {
                "name": "Tree Planting Only",
                "data": {"tree_planting": 10}
            },
            {
                "name": "Campus Cleanup Only", 
                "data": {"campus_cleanup": 2.5}
            },
            {
                "name": "Recycling Only",
                "data": {"recycling": 15.0}
            },
            {
                "name": "Energy Efficient Only",
                "data": {"energy_efficient": "Switched to LED bulbs and unplugged devices"}
            },
            {
                "name": "Water Conservation Actions Only",
                "data": {"water_conservation_actions": "Fixed leaky faucets and took shorter showers"}
            },
            {
                "name": "Water Conservation Liters Only",
                "data": {"water_conservation_liters": 100.0}
            }
        ]

        all_passed = True
        for test_case in test_cases:
            success, response = self.run_test(
                f"Carbon Calculation - {test_case['name']}", 
                "POST", 
                "calculate-carbon", 
                200, 
                test_case['data'],
                timeout=60  # AI calls may take longer
            )
            if success:
                # Validate response structure
                required_fields = ['id', 'total_co2_saved', 'detailed_breakdown', 'calculation_summary', 'timestamp', 'input_data']
                missing_fields = [field for field in required_fields if field not in response]
                if missing_fields:
                    print(f"   ⚠️  Missing fields in response: {missing_fields}")
                    all_passed = False
                else:
                    print(f"   ✅ Response structure valid")
                    print(f"   CO2 Saved: {response.get('total_co2_saved', 'N/A')} kg")
            else:
                all_passed = False

        return all_passed

    def test_carbon_calculation_multiple_activities(self):
        """Test carbon calculation with multiple activities"""
        test_data = {
            "tree_planting": 5,
            "recycling": 10.0,
            "energy_efficient": "Used energy-efficient appliances",
            "water_conservation_liters": 50.0
        }
        
        success, response = self.run_test(
            "Carbon Calculation - Multiple Activities", 
            "POST", 
            "calculate-carbon", 
            200, 
            test_data,
            timeout=60
        )
        
        if success:
            print(f"   CO2 Saved: {response.get('total_co2_saved', 'N/A')} kg")
            print(f"   Breakdown: {response.get('detailed_breakdown', 'N/A')[:100]}...")
        
        return success

    def test_carbon_calculation_water_conservation_both(self):
        """Test water conservation with both actions and liters"""
        test_data = {
            "water_conservation_actions": "Installed water-saving devices",
            "water_conservation_liters": 75.0
        }
        
        success, response = self.run_test(
            "Carbon Calculation - Water Conservation Both", 
            "POST", 
            "calculate-carbon", 
            200, 
            test_data,
            timeout=60
        )
        
        return success

    def test_carbon_calculation_edge_cases(self):
        """Test edge cases and error scenarios"""
        edge_cases = [
            {
                "name": "Empty Request",
                "data": {},
                "expected_status": 400
            },
            {
                "name": "Zero Values",
                "data": {"tree_planting": 0, "recycling": 0.0},
                "expected_status": 400
            },
            {
                "name": "Negative Values",
                "data": {"tree_planting": -5},
                "expected_status": 200  # Backend might handle this gracefully
            },
            {
                "name": "Very Large Values",
                "data": {"tree_planting": 10000},
                "expected_status": 200
            }
        ]

        all_passed = True
        for case in edge_cases:
            success, _ = self.run_test(
                f"Edge Case - {case['name']}", 
                "POST", 
                "calculate-carbon", 
                case['expected_status'], 
                case['data'],
                timeout=60
            )
            if not success and case['expected_status'] == 200:
                all_passed = False

        return all_passed

    def test_get_calculations(self):
        """Test getting stored calculations"""
        return self.run_test("Get Calculations", "GET", "calculations", 200)

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Carbon Calculator API Tests")
        print(f"   Base URL: {self.base_url}")
        print(f"   API URL: {self.api_url}")
        print("=" * 60)

        # Test basic endpoints
        self.test_root_endpoint()
        self.test_status_endpoints()
        
        # Test carbon calculation functionality
        self.test_carbon_calculation_single_activity()
        self.test_carbon_calculation_multiple_activities()
        self.test_carbon_calculation_water_conservation_both()
        
        # Test edge cases
        self.test_carbon_calculation_edge_cases()
        
        # Test data retrieval
        self.test_get_calculations()

        # Print final results
        print("\n" + "=" * 60)
        print(f"📊 Final Results: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed")
            return 1

def main():
    tester = CarbonCalculatorAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())