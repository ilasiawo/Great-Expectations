#!/usr/bin/env python3
"""
Backend testing script for AI-Powered Data Quality Assistant
Tests all API endpoints to ensure they're working correctly
"""

import requests
import json
import time
import sys
from pathlib import Path

# Add the app directory to Python path
app_dir = Path(__file__).parent / "app"
sys.path.insert(0, str(app_dir))

# Configuration
BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api/v1"

def test_health_check():
    """Test the health check endpoint"""
    print("🔍 Testing health check...")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/health")
        if response.status_code == 200:
            print("✅ Health check passed")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to backend. Is it running?")
        return False

def test_tables_endpoints():
    """Test table-related endpoints"""
    print("\n🔍 Testing tables endpoints...")
    
    # List tables
    try:
        response = requests.get(f"{API_BASE}/tables/")
        if response.status_code == 200:
            tables = response.json()
            print(f"✅ List tables: Found {len(tables)} tables")
            
            if tables:
                table_name = tables[0]
                
                # Get schema
                response = requests.get(f"{API_BASE}/tables/{table_name}/schema")
                if response.status_code == 200:
                    schema = response.json()
                    print(f"✅ Get schema: {len(schema.get('columns', []))} columns")
                else:
                    print(f"❌ Get schema failed: {response.status_code}")
                
                # Get sample data
                response = requests.get(f"{API_BASE}/tables/{table_name}/sample")
                if response.status_code == 200:
                    sample_data = response.json()
                    print(f"✅ Get sample data: {len(sample_data)} rows")
                else:
                    print(f"❌ Get sample data failed: {response.status_code}")
                
                return table_name
            else:
                print("⚠️  No tables found")
                return None
        else:
            print(f"❌ List tables failed: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Tables test error: {e}")
        return None

def test_rules_endpoints(table_name):
    """Test rule-related endpoints"""
    if not table_name:
        print("⚠️  Skipping rules test - no table available")
        return
    
    print(f"\n🔍 Testing rules endpoints for table: {table_name}")
    
    # List rules
    try:
        response = requests.get(f"{API_BASE}/rules/{table_name}")
        if response.status_code == 200:
            rules = response.json()
            print(f"✅ List rules: Found {len(rules)} rules")
            
            # Create a test rule
            test_rule = {
                "name": "Test Rule",
                "description": "A test rule for validation",
                "column": "email",
                "rule_type": "not_null",
                "parameters": {"strict": True},
                "ge_config": {"expectation_type": "expect_column_values_to_not_be_null"}
            }
            
            response = requests.post(f"{API_BASE}/rules/{table_name}", json=test_rule)
            if response.status_code == 200:
                created_rule = response.json()
                rule_id = created_rule["id"]
                print(f"✅ Create rule: Created rule with ID {rule_id}")
                
                # Get rule
                response = requests.get(f"{API_BASE}/rules/{table_name}/{rule_id}")
                if response.status_code == 200:
                    print("✅ Get rule: Retrieved created rule")
                else:
                    print(f"❌ Get rule failed: {response.status_code}")
                
                # Update rule
                update_data = {"description": "Updated test rule description"}
                response = requests.put(f"{API_BASE}/rules/{table_name}/{rule_id}", json=update_data)
                if response.status_code == 200:
                    print("✅ Update rule: Rule updated successfully")
                else:
                    print(f"❌ Update rule failed: {response.status_code}")
                
                # Export rules
                response = requests.get(f"{API_BASE}/rules/{table_name}/export")
                if response.status_code == 200:
                    export_data = response.json()
                    print(f"✅ Export rules: Exported {len(export_data.get('rules', []))} rules")
                else:
                    print(f"❌ Export rules failed: {response.status_code}")
                
                # Delete rule
                response = requests.delete(f"{API_BASE}/rules/{table_name}/{rule_id}")
                if response.status_code == 200:
                    print("✅ Delete rule: Rule deleted successfully")
                else:
                    print(f"❌ Delete rule failed: {response.status_code}")
                
            else:
                print(f"❌ Create rule failed: {response.status_code}")
        else:
            print(f"❌ List rules failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Rules test error: {e}")

def test_ai_endpoints(table_name):
    """Test AI-related endpoints"""
    if not table_name:
        print("⚠️  Skipping AI test - no table available")
        return
    
    print(f"\n🔍 Testing AI endpoints for table: {table_name}")
    
    try:
        # Get table schema and sample data for AI tests
        schema_response = requests.get(f"{API_BASE}/tables/{table_name}/schema")
        sample_response = requests.get(f"{API_BASE}/tables/{table_name}/sample")
        
        if schema_response.status_code != 200 or sample_response.status_code != 200:
            print("⚠️  Skipping AI test - cannot get table data")
            return
        
        schema = schema_response.json()
        sample_data = sample_response.json()
        
        # Test rule generation
        rule_gen_request = {
            "table_name": table_name,
            "schema": schema.get("columns", []),
            "sample_data": sample_data[:3],  # Use first 3 rows
            "natural_language_description": "Check for valid email addresses"
        }
        
        response = requests.post(f"{API_BASE}/ai/generate-rule", json=rule_gen_request)
        if response.status_code == 200:
            ai_response = response.json()
            print("✅ Generate rule: AI generated rule successfully")
        else:
            print(f"❌ Generate rule failed: {response.status_code}")
        
        # Test failure explanation
        failure_request = {
            "table_name": table_name,
            "rule_name": "Email Validation",
            "rule_type": "not_null",
            "failure_details": {"message": "Found null values in email column"},
            "sample_failing_data": [{"id": 1, "email": None}]
        }
        
        response = requests.post(f"{API_BASE}/ai/explain-failure", json=failure_request)
        if response.status_code == 200:
            print("✅ Explain failure: AI explained failure successfully")
        else:
            print(f"❌ Explain failure failed: {response.status_code}")
        
        # Test fix suggestion
        fix_request = {
            "table_name": table_name,
            "rule_name": "Email Validation",
            "rule_type": "not_null",
            "failure_details": {"message": "Found null values in email column"},
            "sample_failing_data": [{"id": 1, "email": None}]
        }
        
        response = requests.post(f"{API_BASE}/ai/suggest-fix", json=fix_request)
        if response.status_code == 200:
            print("✅ Suggest fix: AI suggested fix successfully")
        else:
            print(f"❌ Suggest fix failed: {response.status_code}")
        
    except Exception as e:
        print(f"❌ AI test error: {e}")

def test_results_endpoints(table_name):
    """Test results-related endpoints"""
    if not table_name:
        print("⚠️  Skipping results test - no table available")
        return
    
    print(f"\n🔍 Testing results endpoints for table: {table_name}")
    
    try:
        # Run rules (will use mock data)
        run_request = {
            "table_name": table_name,
            "rule_ids": [1, 2, 3],  # Mock rule IDs
            "include_sample_data": True
        }
        
        response = requests.post(f"{API_BASE}/results/{table_name}/run-rules", json=run_request)
        if response.status_code == 200:
            results = response.json()
            print(f"✅ Run rules: Executed {results.get('total_rules', 0)} rules")
            print(f"   Passed: {results.get('passed_rules', 0)}, Failed: {results.get('failed_rules', 0)}")
            
            execution_id = results.get("execution_id")
            
            # Get latest results
            response = requests.get(f"{API_BASE}/results/{table_name}/latest")
            if response.status_code == 200:
                latest = response.json()
                print("✅ Get latest results: Retrieved latest execution")
            else:
                print(f"❌ Get latest results failed: {response.status_code}")
            
            # Get execution history
            response = requests.get(f"{API_BASE}/results/{table_name}/history")
            if response.status_code == 200:
                history = response.json()
                print(f"✅ Get history: Retrieved {len(history)} executions")
            else:
                print(f"❌ Get history failed: {response.status_code}")
            
            # Get specific execution
            if execution_id:
                response = requests.get(f"{API_BASE}/results/execution/{execution_id}")
                if response.status_code == 200:
                    print("✅ Get execution by ID: Retrieved specific execution")
                else:
                    print(f"❌ Get execution by ID failed: {response.status_code}")
            
        else:
            print(f"❌ Run rules failed: {response.status_code}")
        
    except Exception as e:
        print(f"❌ Results test error: {e}")

def test_fixes_endpoints(table_name):
    """Test fixes-related endpoints"""
    if not table_name:
        print("⚠️  Skipping fixes test - no table available")
        return
    
    print(f"\n🔍 Testing fixes endpoints for table: {table_name}")
    
    try:
        # Preview fix
        preview_request = {
            "table_name": table_name,
            "sql_statement": "UPDATE users SET email = 'fixed@example.com' WHERE email IS NULL",
            "description": "Fix null email addresses"
        }
        
        response = requests.post(f"{API_BASE}/fixes/{table_name}/preview", json=preview_request)
        if response.status_code == 200:
            preview = response.json()
            print(f"✅ Preview fix: Preview generated for {preview.get('affected_rows', 0)} rows")
            
            # Apply fix
            apply_request = {
                "table_name": table_name,
                "sql_statement": preview_request["sql_statement"],
                "description": preview_request["description"],
                "preview_data": {
                    "affected_rows": preview.get("affected_rows", 0),
                    "before_data": preview.get("before_data", []),
                    "after_data": preview.get("after_data", [])
                },
                "user_confirmation": True
            }
            
            response = requests.post(f"{API_BASE}/fixes/{table_name}/apply", json=apply_request)
            if response.status_code == 200:
                applied_fix = response.json()
                print(f"✅ Apply fix: Fix applied successfully (ID: {applied_fix.get('fix_id')})")
                
                # Get audit log
                response = requests.get(f"{API_BASE}/fixes/{table_name}/audit")
                if response.status_code == 200:
                    audit = response.json()
                    print(f"✅ Get audit: Retrieved {len(audit)} audit entries")
                else:
                    print(f"❌ Get audit failed: {response.status_code}")
                
            else:
                print(f"❌ Apply fix failed: {response.status_code}")
        else:
            print(f"❌ Preview fix failed: {response.status_code}")
        
    except Exception as e:
        print(f"❌ Fixes test error: {e}")

def test_cache_endpoints():
    """Test cache-related endpoints"""
    print("\n🔍 Testing cache endpoints...")
    
    try:
        # Get AI cache status
        response = requests.get(f"{API_BASE}/ai/cache/status")
        if response.status_code == 200:
            cache_status = response.json()
            print(f"✅ AI cache status: {cache_status.get('total_cache_entries', 0)} entries")
        else:
            print(f"❌ AI cache status failed: {response.status_code}")
        
        # Get results cache status
        response = requests.get(f"{API_BASE}/results/cache/status")
        if response.status_code == 200:
            cache_status = response.json()
            print(f"✅ Results cache status: {cache_status.get('total_cached_executions', 0)} executions")
        else:
            print(f"❌ Results cache status failed: {response.status_code}")
        
    except Exception as e:
        print(f"❌ Cache test error: {e}")

def main():
    """Main test function"""
    print("🧪 AI-Powered Data Quality Assistant - Backend Test Suite")
    print("=" * 60)
    
    # Test health check first
    if not test_health_check():
        print("\n❌ Backend is not running or not accessible")
        print("   Please start the backend with: python run_backend.py")
        return
    
    # Wait a moment for backend to fully initialize
    time.sleep(2)
    
    # Test all endpoints
    table_name = test_tables_endpoints()
    test_rules_endpoints(table_name)
    test_ai_endpoints(table_name)
    test_results_endpoints(table_name)
    test_fixes_endpoints(table_name)
    test_cache_endpoints()
    
    print("\n" + "=" * 60)
    print("🎉 Backend test suite completed!")
    print("\n📚 API Documentation available at:")
    print(f"   {BASE_URL}/docs")
    print(f"   {BASE_URL}/redoc")
    print("\n🔗 Health check:")
    print(f"   {BASE_URL}/api/v1/health")

if __name__ == "__main__":
    main()
