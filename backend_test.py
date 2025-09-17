#!/usr/bin/env python3
"""
Healthcare Interoperability Bridge - Backend API Testing
Tests all endpoints for NAMASTE to ICD-11 mapping with FHIR bundle creation
"""

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, List

class HealthcareAPITester:
    def __init__(self, base_url="https://fhir-bridge.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name: str, success: bool, details: str = ""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}: PASSED")
        else:
            print(f"❌ {name}: FAILED - {details}")
        
        self.test_results.append({
            'name': name,
            'success': success,
            'details': details
        })

    def run_api_test(self, name: str, method: str, endpoint: str, expected_status: int, 
                     data: Dict = None, params: Dict = None) -> tuple:
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
            else:
                raise ValueError(f"Unsupported method: {method}")

            success = response.status_code == expected_status
            response_data = {}
            
            try:
                response_data = response.json()
            except:
                response_data = {"raw_response": response.text}

            if success:
                self.log_test(name, True)
                print(f"   Status: {response.status_code}")
                if isinstance(response_data, dict) and len(str(response_data)) < 500:
                    print(f"   Response: {json.dumps(response_data, indent=2)}")
                elif isinstance(response_data, list):
                    print(f"   Response: List with {len(response_data)} items")
                    if response_data and len(str(response_data[0])) < 200:
                        print(f"   First item: {json.dumps(response_data[0], indent=2)}")
            else:
                self.log_test(name, False, f"Expected {expected_status}, got {response.status_code}")
                print(f"   Status: {response.status_code}")
                print(f"   Error: {response_data}")

            return success, response_data

        except requests.exceptions.Timeout:
            self.log_test(name, False, "Request timeout (30s)")
            return False, {}
        except requests.exceptions.ConnectionError:
            self.log_test(name, False, "Connection error")
            return False, {}
        except Exception as e:
            self.log_test(name, False, f"Exception: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test health check endpoint"""
        return self.run_api_test("Health Check", "GET", "health", 200)

    def test_system_stats(self):
        """Test system statistics"""
        return self.run_api_test("System Statistics", "GET", "stats", 200)

    def test_namaste_search(self):
        """Test NAMASTE code search with various queries"""
        test_queries = [
            ("kasa", "en", "cough in English"),
            ("jwara", "en", "fever in English"), 
            ("atisara", "en", "diarrhea in English"),
            ("कास", "hi", "cough in Hindi"),
            ("ज्वर", "hi", "fever in Hindi")
        ]
        
        results = []
        for query, lang, description in test_queries:
            success, data = self.run_api_test(
                f"NAMASTE Search - {description}",
                "GET", 
                "search",
                200,
                params={"query": query, "language": lang, "limit": 5}
            )
            results.append((success, data, query, lang))
        
        return results

    def test_autocomplete(self):
        """Test autocomplete functionality"""
        return self.run_api_test(
            "Autocomplete Search",
            "GET",
            "autocomplete", 
            200,
            params={"q": "ka", "limit": 10}
        )

    def test_categories(self):
        """Test category endpoints"""
        # Get all categories
        success1, categories_data = self.run_api_test("Get Categories", "GET", "categories", 200)
        
        # Test category-specific search if categories exist
        if success1 and categories_data.get('categories'):
            first_category = categories_data['categories'][0]
            success2, _ = self.run_api_test(
                f"Get Codes by Category - {first_category}",
                "GET",
                f"category/{first_category}",
                200,
                params={"limit": 10}
            )
            return success1 and success2
        
        return success1

    def test_icd11_search(self):
        """Test ICD-11 search functionality"""
        test_queries = [
            ("cough", "en", "cough in English"),
            ("fever", "en", "fever in English"),
            ("diarrhea", "en", "diarrhea in English")
        ]
        
        results = []
        for query, lang, description in test_queries:
            success, data = self.run_api_test(
                f"ICD-11 Search - {description}",
                "GET",
                "icd11/search",
                200,
                params={"query": query, "language": lang}
            )
            results.append((success, data, query))
        
        return results

    def test_mapping_workflow(self):
        """Test the complete mapping workflow"""
        print("\n🔄 Testing Complete Mapping Workflow...")
        
        # Step 1: Search for a NAMASTE code
        success, namaste_results = self.run_api_test(
            "Search NAMASTE for Mapping",
            "GET",
            "search",
            200,
            params={"query": "kasa", "language": "en", "limit": 5}
        )
        
        if not success or not namaste_results:
            self.log_test("Mapping Workflow", False, "No NAMASTE codes found for mapping")
            return False
        
        # Step 2: Search for corresponding ICD-11 code
        success, icd11_results = self.run_api_test(
            "Search ICD-11 for Mapping",
            "GET", 
            "icd11/search",
            200,
            params={"query": "cough", "language": "en"}
        )
        
        if not success or not icd11_results.get('results'):
            self.log_test("Mapping Workflow", False, "No ICD-11 codes found for mapping")
            return False
        
        # Step 3: Create mapping
        namaste_code = namaste_results[0]['code'] if namaste_results else "TEST001"
        icd11_code = icd11_results['results'][0]['id'] if icd11_results.get('results') else "TEST-ICD11"
        icd11_title = icd11_results['results'][0]['title'] if icd11_results.get('results') else "Test ICD-11 Code"
        
        mapping_data = {
            "namaste_code": namaste_code,
            "icd11_code": icd11_code,
            "icd11_title": icd11_title
        }
        
        success, mapping_result = self.run_api_test(
            "Create Mapping",
            "POST",
            "map",
            200,
            data=mapping_data
        )
        
        if not success:
            self.log_test("Mapping Workflow", False, "Failed to create mapping")
            return False
        
        # Step 4: Verify mapping was created
        success, mappings = self.run_api_test(
            "Get All Mappings",
            "GET",
            "mappings",
            200,
            params={"limit": 10}
        )
        
        if success and mappings:
            self.log_test("Mapping Workflow", True, f"Successfully created mapping with FHIR bundle")
            
            # Step 5: Test FHIR bundle retrieval if available
            if mapping_result.get('fhir_bundle_id'):
                bundle_success, _ = self.run_api_test(
                    "Get FHIR Bundle",
                    "GET",
                    f"fhir/bundle/{mapping_result['fhir_bundle_id']}",
                    200
                )
                return bundle_success
            
            return True
        else:
            self.log_test("Mapping Workflow", False, "Mapping not found in mappings list")
            return False

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting Healthcare Interoperability Bridge API Tests")
        print(f"📍 Testing against: {self.base_url}")
        print("=" * 80)
        
        # Basic connectivity tests
        self.test_health_check()
        self.test_system_stats()
        
        # Search functionality tests
        namaste_results = self.test_namaste_search()
        self.test_autocomplete()
        self.test_categories()
        
        # ICD-11 integration tests
        icd11_results = self.test_icd11_search()
        
        # Complete workflow test
        self.test_mapping_workflow()
        
        # Print summary
        print("\n" + "=" * 80)
        print("📊 TEST SUMMARY")
        print("=" * 80)
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run)*100:.1f}%")
        
        # Print failed tests
        failed_tests = [test for test in self.test_results if not test['success']]
        if failed_tests:
            print("\n❌ FAILED TESTS:")
            for test in failed_tests:
                print(f"   • {test['name']}: {test['details']}")
        
        # Print successful key tests
        key_successes = [test for test in self.test_results if test['success'] and 
                        any(keyword in test['name'].lower() for keyword in ['health', 'search', 'mapping', 'icd11'])]
        if key_successes:
            print("\n✅ KEY SUCCESSFUL TESTS:")
            for test in key_successes:
                print(f"   • {test['name']}")
        
        return self.tests_passed == self.tests_run

def main():
    """Main test execution"""
    tester = HealthcareAPITester()
    
    try:
        success = tester.run_all_tests()
        return 0 if success else 1
    except KeyboardInterrupt:
        print("\n⚠️  Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Unexpected error: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())