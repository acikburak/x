#!/usr/bin/env python3
"""
Backend API Testing for Global Post & Sentiment Analysis Platform
Tests all CRUD operations, WebSocket functionality, and analytics endpoints
"""

import requests
import json
import sys
import time
from datetime import datetime
from typing import Dict, List, Optional

class GlobalPostAPITester:
    def __init__(self, base_url="https://geosentiment.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_resources = {
            'countries': [],
            'hashtags': [],
            'posts': [],
            'followed_users': [],
            'keywords': [],
            'sentiment_analysis': []
        }

    def log_test(self, name: str, success: bool, details: str = ""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED {details}")
        else:
            print(f"❌ {name} - FAILED {details}")
        return success

    def make_request(self, method: str, endpoint: str, data: Dict = None, expected_status: int = 200) -> tuple:
        """Make HTTP request and return success status and response"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)
            else:
                return False, {}

            success = response.status_code == expected_status
            
            if success:
                try:
                    return True, response.json()
                except:
                    return True, {}
            else:
                print(f"   Status: {response.status_code}, Expected: {expected_status}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}
                
        except Exception as e:
            print(f"   Exception: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        success, response = self.make_request('GET', '')
        return self.log_test(
            "Root API Endpoint", 
            success and 'message' in response,
            f"- {response.get('message', '')}" if success else ""
        )

    def test_initialize_data(self):
        """Test data initialization endpoint"""
        success, response = self.make_request('POST', 'initialize-data')
        return self.log_test(
            "Initialize Sample Data", 
            success and 'message' in response,
            f"- {response.get('message', '')}" if success else ""
        )

    def test_countries_crud(self):
        """Test Countries CRUD operations"""
        print("\n🌍 Testing Countries CRUD Operations:")
        
        # Test GET countries (should have data after initialization)
        success, countries = self.make_request('GET', 'countries')
        if not self.log_test("Get Countries", success and isinstance(countries, list)):
            return False
        
        print(f"   Found {len(countries)} countries")
        
        # Test CREATE country
        new_country = {
            "country_name": "Test Country",
            "country_code": "TC",
            "latitude": 40.0,
            "longitude": 30.0
        }
        
        success, created_country = self.make_request('POST', 'countries', new_country, 200)
        if self.log_test("Create Country", success and 'id' in created_country):
            self.created_resources['countries'].append(created_country['id'])
        
        # Test GET specific country
        if created_country and 'id' in created_country:
            success, country = self.make_request('GET', f"countries/{created_country['id']}")
            self.log_test("Get Specific Country", success and country.get('country_name') == 'Test Country')
        
        return True

    def test_hashtags_crud(self):
        """Test Hashtags CRUD operations"""
        print("\n🏷️ Testing Hashtags CRUD Operations:")
        
        # Get countries first for hashtag creation
        success, countries = self.make_request('GET', 'countries')
        if not countries:
            return self.log_test("Hashtags Test", False, "- No countries available")
        
        # Test GET hashtags
        success, hashtags = self.make_request('GET', 'hashtags')
        if not self.log_test("Get Hashtags", success and isinstance(hashtags, list)):
            return False
        
        print(f"   Found {len(hashtags)} hashtags")
        
        # Test CREATE hashtag
        new_hashtag = {
            "hashtag": "#testhashtag",
            "country_id": countries[0]['id']
        }
        
        success, created_hashtag = self.make_request('POST', 'hashtags', new_hashtag, 200)
        if self.log_test("Create Hashtag", success and 'id' in created_hashtag):
            self.created_resources['hashtags'].append(created_hashtag['id'])
        
        return True

    def test_posts_crud(self):
        """Test Posts CRUD operations"""
        print("\n📝 Testing Posts CRUD Operations:")
        
        # Get required data for post creation
        success, countries = self.make_request('GET', 'countries')
        success2, hashtags = self.make_request('GET', 'hashtags')
        
        if not countries or not hashtags:
            return self.log_test("Posts Test", False, "- Missing countries or hashtags")
        
        # Test GET posts
        success, posts = self.make_request('GET', 'posts')
        if not self.log_test("Get Posts", success and isinstance(posts, list)):
            return False
        
        print(f"   Found {len(posts)} posts")
        
        # Test CREATE post
        new_post = {
            "hashtag_id": hashtags[0]['id'],
            "country_id": countries[0]['id'],
            "username": "test_user",
            "post_content": "This is a test post for API testing",
            "user_image_url": "https://example.com/avatar.jpg",
            "post_url": "https://example.com/post/123"
        }
        
        success, created_post = self.make_request('POST', 'posts', new_post, 200)
        if self.log_test("Create Post", success and 'id' in created_post):
            self.created_resources['posts'].append(created_post['id'])
            
            # Test DELETE post
            success, _ = self.make_request('DELETE', f"posts/{created_post['id']}")
            self.log_test("Delete Post", success)
        
        return True

    def test_followed_users_crud(self):
        """Test Followed Users CRUD operations"""
        print("\n👥 Testing Followed Users CRUD Operations:")
        
        # Test GET followed users
        success, users = self.make_request('GET', 'followed-users')
        if not self.log_test("Get Followed Users", success and isinstance(users, list)):
            return False
        
        print(f"   Found {len(users)} followed users")
        
        # Test CREATE followed user
        new_user = {
            "username": "test_followed_user"
        }
        
        success, created_user = self.make_request('POST', 'followed-users', new_user, 200)
        if self.log_test("Create Followed User", success and 'id' in created_user):
            self.created_resources['followed_users'].append(created_user['id'])
        
        return True

    def test_keywords_crud(self):
        """Test Keywords CRUD operations"""
        print("\n🔑 Testing Keywords CRUD Operations:")
        
        # Test GET keywords
        success, keywords = self.make_request('GET', 'keywords')
        if not self.log_test("Get Keywords", success and isinstance(keywords, list)):
            return False
        
        print(f"   Found {len(keywords)} keywords")
        
        # Test CREATE keyword
        new_keyword = {
            "keyword": "test_keyword"
        }
        
        success, created_keyword = self.make_request('POST', 'keywords', new_keyword, 200)
        if self.log_test("Create Keyword", success and 'id' in created_keyword):
            self.created_resources['keywords'].append(created_keyword['id'])
        
        return True

    def test_sentiment_analysis_crud(self):
        """Test Sentiment Analysis CRUD operations"""
        print("\n📊 Testing Sentiment Analysis CRUD Operations:")
        
        # Get posts for sentiment analysis
        success, posts = self.make_request('GET', 'posts')
        if not posts:
            return self.log_test("Sentiment Analysis Test", False, "- No posts available")
        
        # Test GET sentiment analysis
        success, sentiments = self.make_request('GET', 'sentiment-analysis')
        if not self.log_test("Get Sentiment Analysis", success and isinstance(sentiments, list)):
            return False
        
        print(f"   Found {len(sentiments)} sentiment analyses")
        
        # Test CREATE sentiment analysis
        new_sentiment = {
            "post_id": posts[0]['id'],
            "result": "Positive"
        }
        
        success, created_sentiment = self.make_request('POST', 'sentiment-analysis', new_sentiment, 200)
        if self.log_test("Create Sentiment Analysis", success and 'id' in created_sentiment):
            self.created_resources['sentiment_analysis'].append(created_sentiment['id'])
        
        return True

    def test_analytics_endpoints(self):
        """Test Analytics endpoints"""
        print("\n📈 Testing Analytics Endpoints:")
        
        # Test posts by country analytics
        success, posts_by_country = self.make_request('GET', 'analytics/posts-by-country')
        self.log_test("Posts by Country Analytics", success and isinstance(posts_by_country, list))
        
        # Test sentiment summary analytics
        success, sentiment_summary = self.make_request('GET', 'analytics/sentiment-summary')
        self.log_test("Sentiment Summary Analytics", success and isinstance(sentiment_summary, list))
        
        return True

    def test_cleanup_endpoint(self):
        """Test cleanup old posts endpoint"""
        print("\n🧹 Testing Cleanup Endpoint:")
        
        success, response = self.make_request('DELETE', 'posts/cleanup')
        return self.log_test(
            "Cleanup Old Posts", 
            success and 'message' in response,
            f"- {response.get('message', '')}" if success else ""
        )

    def test_websocket_connection(self):
        """Test WebSocket connection (basic connectivity test)"""
        print("\n🔌 Testing WebSocket Connection:")
        
        try:
            import websocket
            ws_url = self.base_url.replace('https://', 'wss://').replace('http://', 'ws://') + '/ws'
            
            def on_open(ws):
                print("   WebSocket connection opened")
                ws.send("test message")
            
            def on_message(ws, message):
                print(f"   Received: {message}")
                ws.close()
            
            def on_error(ws, error):
                print(f"   WebSocket error: {error}")
            
            def on_close(ws, close_status_code, close_msg):
                print("   WebSocket connection closed")
            
            ws = websocket.WebSocketApp(ws_url,
                                      on_open=on_open,
                                      on_message=on_message,
                                      on_error=on_error,
                                      on_close=on_close)
            
            # Run for 3 seconds
            ws.run_forever(timeout=3)
            return self.log_test("WebSocket Connection", True, "- Connection successful")
            
        except ImportError:
            return self.log_test("WebSocket Connection", False, "- websocket-client not installed")
        except Exception as e:
            return self.log_test("WebSocket Connection", False, f"- {str(e)}")

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting Global Post & Sentiment Analysis Platform API Tests")
        print("=" * 70)
        print(f"Testing API at: {self.api_url}")
        print("=" * 70)
        
        start_time = time.time()
        
        # Basic connectivity
        if not self.test_root_endpoint():
            print("❌ Cannot connect to API. Stopping tests.")
            return False
        
        # Initialize data
        self.test_initialize_data()
        
        # CRUD operations
        self.test_countries_crud()
        self.test_hashtags_crud()
        self.test_posts_crud()
        self.test_followed_users_crud()
        self.test_keywords_crud()
        self.test_sentiment_analysis_crud()
        
        # Analytics
        self.test_analytics_endpoints()
        
        # Cleanup
        self.test_cleanup_endpoint()
        
        # WebSocket (optional)
        self.test_websocket_connection()
        
        # Results
        end_time = time.time()
        duration = end_time - start_time
        
        print("\n" + "=" * 70)
        print("📊 TEST RESULTS SUMMARY")
        print("=" * 70)
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run)*100:.1f}%")
        print(f"Duration: {duration:.2f} seconds")
        
        if self.tests_passed == self.tests_run:
            print("🎉 ALL TESTS PASSED!")
            return True
        else:
            print("⚠️ SOME TESTS FAILED!")
            return False

def main():
    """Main function"""
    tester = GlobalPostAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())