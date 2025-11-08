import requests
import random
import time
from concurrent.futures import ThreadPoolExecutor
import json

# API endpoint
BASE_URL = "http://localhost:8000"

# Sample data for testing
SAMPLE_DESCRIPTIONS = [
    "Attempted SQL injection in login form",
    "Brute force attack detected on admin panel",
    "XSS payload found in contact form submission",
    "Port scan detected from suspicious IP",
    "DDoS attack in progress",
    "Legitimate user login",
    "API key validation request",
    "Normal web traffic",
    "Suspicious file upload attempt",
    "Unauthorized access attempt"
]

SAMPLE_STEPS = [
    "1. Identify target 2. Send malicious payload 3. Exploit vulnerability",
    "1. Scan for open ports 2. Attempt default credentials 3. Escalate privileges",
    "1. Inject script 2. Wait for admin 3. Steal session",
    "1. Multiple failed login attempts 2. Account lockout",
    "Legitimate user activity with valid credentials",
    "Normal API request with valid token"
]

CATEGORIES = ["Web Attack", "Brute Force", "DDoS", "Normal", "Suspicious"]
TARGET_TYPES = ["Web Application", "API", "Database", "Network"]
TOOLS = ["sqlmap,hydra", "nmap,metasploit", "custom script", "none"]

def generate_sample_request():
    return {
        "description": random.choice(SAMPLE_DESCRIPTIONS),
        "steps": random.choice(SAMPLE_STEPS),
        "category": random.choice(CATEGORIES),
        "target_type": random.choice(TARGET_TYPES),
        "tools": random.choice(TOOLS)
    }

def send_request():
    try:
        data = generate_sample_request()
        response = requests.post(
            f"{BASE_URL}/predict",
            json=data,
            timeout=5
        )
        return {
            "status": response.status_code,
            "response": response.json() if response.status_code == 200 else {},
            "data": data
        }
    except Exception as e:
        return {
            "error": str(e),
            "data": data
        }

def run_load_test(num_requests=100, max_workers=10):
    print(f"Starting load test with {num_requests} requests using {max_workers} workers")
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(send_request) for _ in range(num_requests)]
        
        results = {
            'success': 0,
            'errors': 0,
            'status_codes': {},
            'avg_response_time': 0,
            'total_time': 0
        }
        
        start_time = time.time()
        
        for i, future in enumerate(futures, 1):
            try:
                result = future.result()
                status = result.get('status', 'error')
                
                if status == 200:
                    results['success'] += 1
                else:
                    results['errors'] += 1
                
                results['status_codes'][status] = results['status_codes'].get(status, 0) + 1
                
                if i % 10 == 0:
                    print(f"Processed {i}/{num_requests} requests")
                
            except Exception as e:
                print(f"Error processing request: {e}")
                results['errors'] += 1
        
        end_time = time.time()
        results['total_time'] = end_time - start_time
        results['avg_response_time'] = results['total_time'] / num_requests if num_requests > 0 else 0
        
        print("\nTest completed!")
        print(f"Total requests: {num_requests}")
        print(f"Successful: {results['success']}")
        print(f"Errors: {results['errors']}")
        print(f"Status codes: {json.dumps(results['status_codes'], indent=2)}")
        print(f"Total time: {results['total_time']:.2f} seconds")
        print(f"Average response time: {results['avg_response_time']*1000:.2f} ms")
        
        return results

if __name__ == "__main__":
    # Test single request
    print("Testing single request...")
    result = send_request()
    print(json.dumps(result, indent=2))
    
    # Uncomment to run load test
    # run_load_test(num_requests=1000, max_workers=20)
