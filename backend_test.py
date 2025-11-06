#!/usr/bin/env python3
"""
Netra-X Backend API Testing Suite
Tests all backend endpoints comprehensively
"""

import requests
import json
import os
from pathlib import Path

# Configuration
BASE_URL = "https://logdefender-1.preview.emergentagent.com/api"
CSV_FILE_PATH = "/app/cybersecurity_threat_detection_logs.csv"

# Test data
TEST_USER = {
    "email": "analyst@netra-x.com",
    "password": "test123",
    "name": "Test Analyst"
}

class NetraXTester:
    def __init__(self):
        self.base_url = BASE_URL
        self.token = None
        self.session = requests.Session()
        self.test_results = []
        
    def log_result(self, test_name, success, message, response_data=None):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        self.test_results.append({
            "test": test_name,
            "success": success,
            "message": message,
            "response_data": response_data
        })
        
    def test_health_check(self):
        """Test API health check"""
        try:
            response = self.session.get(f"{self.base_url}/health")
            if response.status_code == 200:
                data = response.json()
                self.log_result("Health Check", True, f"API is healthy. ML models: {data.get('ml_models', 'unknown')}", data)
                return True
            else:
                self.log_result("Health Check", False, f"Health check failed with status {response.status_code}")
                return False
        except Exception as e:
            self.log_result("Health Check", False, f"Health check error: {str(e)}")
            return False
    
    def test_user_registration(self):
        """Test user registration"""
        try:
            response = self.session.post(
                f"{self.base_url}/auth/register",
                json=TEST_USER
            )
            
            if response.status_code == 201 or response.status_code == 200:
                data = response.json()
                if "token" in data and "user" in data:
                    self.token = data["token"]
                    self.session.headers.update({"Authorization": f"Bearer {self.token}"})
                    self.log_result("User Registration", True, f"User registered successfully. Token received.", data)
                    return True
                else:
                    self.log_result("User Registration", False, "Registration response missing token or user data", data)
                    return False
            elif response.status_code == 400:
                # User might already exist, try login instead
                self.log_result("User Registration", True, "User already exists (expected), will try login", response.json())
                return self.test_user_login()
            else:
                self.log_result("User Registration", False, f"Registration failed with status {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_result("User Registration", False, f"Registration error: {str(e)}")
            return False
    
    def test_user_login(self):
        """Test user login"""
        try:
            login_data = {
                "email": TEST_USER["email"],
                "password": TEST_USER["password"]
            }
            
            response = self.session.post(
                f"{self.base_url}/auth/login",
                json=login_data
            )
            
            if response.status_code == 200:
                data = response.json()
                if "token" in data and "user" in data:
                    self.token = data["token"]
                    self.session.headers.update({"Authorization": f"Bearer {self.token}"})
                    self.log_result("User Login", True, f"Login successful. Token received.", data)
                    return True
                else:
                    self.log_result("User Login", False, "Login response missing token or user data", data)
                    return False
            else:
                self.log_result("User Login", False, f"Login failed with status {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_result("User Login", False, f"Login error: {str(e)}")
            return False
    
    def test_get_me(self):
        """Test get current user endpoint"""
        try:
            if not self.token:
                self.log_result("Get Me", False, "No authentication token available")
                return False
                
            response = self.session.get(f"{self.base_url}/auth/me")
            
            if response.status_code == 200:
                data = response.json()
                if "email" in data and data["email"] == TEST_USER["email"]:
                    self.log_result("Get Me", True, "User data retrieved successfully", data)
                    return True
                else:
                    self.log_result("Get Me", False, "User data mismatch", data)
                    return False
            else:
                self.log_result("Get Me", False, f"Get me failed with status {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_result("Get Me", False, f"Get me error: {str(e)}")
            return False
    
    def test_log_upload(self):
        """Test CSV log upload and ML prediction"""
        try:
            if not self.token:
                self.log_result("Log Upload", False, "No authentication token available")
                return False
            
            if not os.path.exists(CSV_FILE_PATH):
                self.log_result("Log Upload", False, f"CSV file not found at {CSV_FILE_PATH}")
                return False
            
            with open(CSV_FILE_PATH, 'rb') as f:
                files = {'file': ('cybersecurity_threat_detection_logs.csv', f, 'text/csv')}
                response = self.session.post(
                    f"{self.base_url}/logs/upload",
                    files=files
                )
            
            if response.status_code == 200:
                data = response.json()
                if "logs_processed" in data and "alerts_created" in data:
                    logs_count = data["logs_processed"]
                    alerts_count = data["alerts_created"]
                    self.log_result("Log Upload", True, f"Uploaded {logs_count} logs, created {alerts_count} alerts", data)
                    return True
                else:
                    self.log_result("Log Upload", False, "Upload response missing expected fields", data)
                    return False
            else:
                self.log_result("Log Upload", False, f"Upload failed with status {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_result("Log Upload", False, f"Upload error: {str(e)}")
            return False
    
    def test_get_logs(self):
        """Test get logs endpoint with various filters"""
        try:
            if not self.token:
                self.log_result("Get Logs", False, "No authentication token available")
                return False
            
            # Test get all logs
            response = self.session.get(f"{self.base_url}/logs")
            if response.status_code != 200:
                self.log_result("Get All Logs", False, f"Failed with status {response.status_code}", response.text)
                return False
            
            all_logs = response.json()
            if not isinstance(all_logs, list):
                self.log_result("Get All Logs", False, "Response is not a list", all_logs)
                return False
            
            self.log_result("Get All Logs", True, f"Retrieved {len(all_logs)} logs")
            
            # Check if logs have ML predictions
            if all_logs and len(all_logs) > 0:
                sample_log = all_logs[0]
                required_fields = ['ml_prediction', 'rf_prediction', 'xgb_prediction', 'confidence']
                missing_fields = [field for field in required_fields if field not in sample_log or sample_log[field] is None]
                
                if missing_fields:
                    self.log_result("ML Predictions Check", False, f"Missing ML prediction fields: {missing_fields}", sample_log)
                else:
                    self.log_result("ML Predictions Check", True, f"All ML prediction fields present. Sample confidence: {sample_log['confidence']}")
            
            # Test filtering by threat type
            threat_types = ['malicious', 'suspicious', 'benign']
            for threat_type in threat_types:
                response = self.session.get(f"{self.base_url}/logs?threat_type={threat_type}")
                if response.status_code == 200:
                    filtered_logs = response.json()
                    self.log_result(f"Get {threat_type.title()} Logs", True, f"Retrieved {len(filtered_logs)} {threat_type} logs")
                else:
                    self.log_result(f"Get {threat_type.title()} Logs", False, f"Failed with status {response.status_code}")
            
            return True
        except Exception as e:
            self.log_result("Get Logs", False, f"Get logs error: {str(e)}")
            return False
    
    def test_get_alerts(self):
        """Test get alerts endpoint with filters"""
        try:
            if not self.token:
                self.log_result("Get Alerts", False, "No authentication token available")
                return False
            
            # Test get all alerts
            response = self.session.get(f"{self.base_url}/alerts")
            if response.status_code != 200:
                self.log_result("Get All Alerts", False, f"Failed with status {response.status_code}", response.text)
                return False
            
            all_alerts = response.json()
            if not isinstance(all_alerts, list):
                self.log_result("Get All Alerts", False, "Response is not a list", all_alerts)
                return False
            
            self.log_result("Get All Alerts", True, f"Retrieved {len(all_alerts)} alerts")
            
            # Test filtering by status
            response = self.session.get(f"{self.base_url}/alerts?status=active")
            if response.status_code == 200:
                active_alerts = response.json()
                self.log_result("Get Active Alerts", True, f"Retrieved {len(active_alerts)} active alerts")
            else:
                self.log_result("Get Active Alerts", False, f"Failed with status {response.status_code}")
            
            # Test filtering by severity
            response = self.session.get(f"{self.base_url}/alerts?severity=high")
            if response.status_code == 200:
                high_alerts = response.json()
                self.log_result("Get High Severity Alerts", True, f"Retrieved {len(high_alerts)} high severity alerts")
            else:
                self.log_result("Get High Severity Alerts", False, f"Failed with status {response.status_code}")
            
            return all_alerts
        except Exception as e:
            self.log_result("Get Alerts", False, f"Get alerts error: {str(e)}")
            return []
    
    def test_alert_feedback(self, alerts):
        """Test alert feedback system"""
        try:
            if not self.token:
                self.log_result("Alert Feedback", False, "No authentication token available")
                return False
            
            if not alerts or len(alerts) == 0:
                self.log_result("Alert Feedback", False, "No alerts available for feedback testing")
                return False
            
            # Get first alert ID
            alert_id = alerts[0]["id"]
            feedback_data = {
                "feedback": "true_positive",
                "comment": "Verified threat"
            }
            
            response = self.session.put(
                f"{self.base_url}/alerts/{alert_id}/feedback",
                json=feedback_data
            )
            
            if response.status_code == 200:
                data = response.json()
                self.log_result("Alert Feedback", True, f"Feedback submitted successfully for alert {alert_id}", data)
                return True
            else:
                self.log_result("Alert Feedback", False, f"Feedback failed with status {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_result("Alert Feedback", False, f"Alert feedback error: {str(e)}")
            return False
    
    def test_dashboard_stats(self):
        """Test dashboard statistics endpoint"""
        try:
            if not self.token:
                self.log_result("Dashboard Stats", False, "No authentication token available")
                return False
            
            response = self.session.get(f"{self.base_url}/dashboard/stats")
            
            if response.status_code == 200:
                data = response.json()
                required_fields = [
                    'total_logs', 'total_threats', 'benign_count', 
                    'suspicious_count', 'malicious_count', 'active_alerts',
                    'top_threat_sources', 'threat_timeline'
                ]
                
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    self.log_result("Dashboard Stats", False, f"Missing required fields: {missing_fields}", data)
                    return False
                else:
                    stats_summary = f"Total logs: {data['total_logs']}, Threats: {data['total_threats']}, Active alerts: {data['active_alerts']}"
                    self.log_result("Dashboard Stats", True, f"Dashboard stats retrieved successfully. {stats_summary}", data)
                    return True
            else:
                self.log_result("Dashboard Stats", False, f"Dashboard stats failed with status {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_result("Dashboard Stats", False, f"Dashboard stats error: {str(e)}")
            return False
    
    def test_network_activity(self):
        """Test network activity endpoint"""
        try:
            if not self.token:
                self.log_result("Network Activity", False, "No authentication token available")
                return False
            
            response = self.session.get(f"{self.base_url}/dashboard/network-activity")
            
            if response.status_code == 200:
                data = response.json()
                if "network_activity" in data and isinstance(data["network_activity"], list):
                    activity_count = len(data["network_activity"])
                    
                    # Check if network activity has required fields
                    if activity_count > 0:
                        sample_activity = data["network_activity"][0]
                        required_fields = ['source_ip', 'dest_ip', 'ml_prediction', 'confidence', 'bytes_transferred']
                        missing_fields = [field for field in required_fields if field not in sample_activity]
                        
                        if missing_fields:
                            self.log_result("Network Activity", False, f"Missing fields in network activity: {missing_fields}", sample_activity)
                            return False
                    
                    self.log_result("Network Activity", True, f"Retrieved {activity_count} network activity records", data)
                    return True
                else:
                    self.log_result("Network Activity", False, "Response missing network_activity array", data)
                    return False
            else:
                self.log_result("Network Activity", False, f"Network activity failed with status {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_result("Network Activity", False, f"Network activity error: {str(e)}")
            return False
    
    def run_all_tests(self):
        """Run all backend tests in sequence"""
        print("🚀 Starting Netra-X Backend API Tests")
        print("=" * 50)
        
        # Test sequence
        self.test_health_check()
        
        # Authentication tests
        auth_success = self.test_user_registration()
        if auth_success:
            self.test_get_me()
        
        # Log upload and ML prediction
        if auth_success:
            self.test_log_upload()
        
        # Logs API tests
        if auth_success:
            self.test_get_logs()
        
        # Alerts API tests
        if auth_success:
            alerts = self.test_get_alerts()
            if alerts:
                self.test_alert_feedback(alerts)
        
        # Dashboard tests
        if auth_success:
            self.test_dashboard_stats()
            self.test_network_activity()
        
        # Summary
        print("\n" + "=" * 50)
        print("📊 TEST SUMMARY")
        print("=" * 50)
        
        passed = sum(1 for result in self.test_results if result["success"])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total)*100:.1f}%")
        
        # Show failed tests
        failed_tests = [result for result in self.test_results if not result["success"]]
        if failed_tests:
            print("\n❌ FAILED TESTS:")
            for test in failed_tests:
                print(f"  - {test['test']}: {test['message']}")
        
        return passed == total

if __name__ == "__main__":
    tester = NetraXTester()
    success = tester.run_all_tests()
    exit(0 if success else 1)