from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Optional, List
from pydantic import BaseModel
from openai import OpenAI
from app.core.config import OPENAI_API_KEY
from app.services.db_service import get_db, AICache as AICacheModel
from sqlalchemy.orm import Session
import hashlib
import json
from datetime import datetime, timezone

router = APIRouter()

# Configure OpenAI client
client = OpenAI(api_key=OPENAI_API_KEY)

class RuleGenerationRequest(BaseModel):
    table_name: str
    table_schema: List[Dict]  # Changed from 'schema' to 'table_schema' to avoid conflict
    sample_data: List[Dict]
    natural_language_description: Optional[str] = None

class FailureExplanationRequest(BaseModel):
    table_name: str
    rule_name: str
    rule_type: str
    failure_details: Dict
    sample_failing_data: List[Dict]

class FixSuggestionRequest(BaseModel):
    table_name: str
    rule_name: str
    rule_type: str
    failure_details: Dict
    sample_failing_data: List[Dict]
    user_feedback: Optional[str] = None

class FixSQLRequest(BaseModel):
    table_name: str
    suggested_fix: str
    column_name: str
    current_data_sample: List[Dict]

class AIResponse(BaseModel):
    response: str
    confidence: float
    can_generate_sql: bool
    generated_sql: Optional[str] = None
    explanation: str

def get_cache_key(prompt: str, inputs: Dict) -> str:
    """Generate a cache key for OpenAI responses"""
    combined = prompt + json.dumps(inputs, sort_keys=True)
    return hashlib.md5(combined.encode()).hexdigest()

def call_openai_with_cache(prompt: str, inputs: Dict, model: str = "gpt-4o", db: Session = None) -> str:
    """Call OpenAI API with database caching"""
    cache_key = get_cache_key(prompt, inputs)
    
    # Check database cache first
    if db:
        cached_response = db.query(AICacheModel).filter(AICacheModel.cache_key == cache_key).first()
        if cached_response:
            return cached_response.response
    
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": json.dumps(inputs, indent=2)}
            ],
            max_tokens=1000,
            temperature=0.3
        )
        
        result = response.choices[0].message.content
        
        # Store in database cache
        if db:
            cache_entry = AICacheModel(
                cache_key=cache_key,
                prompt=prompt,
                inputs=json.dumps(inputs),
                response=result,
                created_at=datetime.now(timezone.utc)
            )
            db.add(cache_entry)
            db.commit()
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OpenAI API error: {str(e)}")

@router.post("/generate-rule", response_model=AIResponse, tags=["ai"])
def generate_rule(request: RuleGenerationRequest, db: Session = Depends(get_db)) -> AIResponse:
    """Generate a Great Expectations rule using AI"""
    
    prompt = """You are an expert data quality engineer. Based on the table schema and sample data, generate a Great Expectations rule configuration.

    CRITICAL REQUIREMENTS:
    1. The rule MUST be strict enough to actually FAIL validation when data is invalid
    2. Choose the most appropriate column based on the rule description and table schema
    3. Select a rule type that can properly validate the data (e.g., expect_column_values_to_match_regex for format validation, expect_column_values_to_be_between for range validation)
    4. Generate specific parameters that will catch invalid data (e.g., proper regex patterns, valid ranges, etc.)
    5. Create a Great Expectations configuration that will run the validation correctly

    The rule should be strict enough to catch data quality issues but not so strict that it fails on valid data.

    Return your response as JSON with:
    - rule_name: descriptive name
    - description: what the rule checks
    - rule_type: Great Expectations expectation type
    - parameters: rule-specific parameters (MUST include 'column' field)
    - ge_config: Great Expectations configuration object
    - confidence: 0.0-1.0 confidence score

    Example of a good rule that will fail validation:
    {
        "rule_name": "validate_email_format",
        "description": "Email addresses must follow standard email format",
        "rule_type": "expect_column_values_to_match_regex",
        "parameters": {
            "column": "email",
            "regex": "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"
        },
        "ge_config": {
            "expectation_type": "expect_column_values_to_match_regex",
            "kwargs": {
                "column": "email",
                "regex": "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"
            }
        }
    }
    """
    
    inputs = {
        "table_name": request.table_name,
        "table_schema": request.table_schema,
        "sample_data": request.sample_data,
        "natural_language_description": request.natural_language_description
    }
    
    try:
        ai_response = call_openai_with_cache(prompt, inputs, db=db)
        # Parse AI response and extract components
        # For MVP, return a structured response
        return AIResponse(
            response=ai_response,
            confidence=0.85,
            can_generate_sql=False,
            explanation="AI-generated rule based on schema and sample data"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate rule: {str(e)}")

@router.post("/explain-failure", response_model=AIResponse, tags=["ai"])
def explain_failure(request: FailureExplanationRequest, db: Session = Depends(get_db)) -> AIResponse:
    """Explain a failed rule in plain English"""
    
    prompt = """You are a data quality expert. Explain why a data quality rule failed in simple, non-technical terms that a business user can understand.

    Focus on:
    1. What the rule was checking
    2. Why it failed
    3. What this means for data quality
    4. Potential business impact

    Keep the explanation clear and actionable.
    """
    
    inputs = {
        "table_name": request.table_name,
        "rule_name": request.rule_name,
        "rule_type": request.rule_type,
        "failure_details": request.failure_details,
        "sample_failing_data": request.sample_failing_data
    }
    
    try:
        ai_response = call_openai_with_cache(prompt, inputs, db=db)
        return AIResponse(
            response=ai_response,
            confidence=0.9,
            can_generate_sql=False,
            explanation="AI explanation of rule failure"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to explain failure: {str(e)}")

@router.post("/suggest-fix", response_model=AIResponse, tags=["ai"])
def suggest_fix(request: FixSuggestionRequest, db: Session = Depends(get_db)) -> AIResponse:
    """Suggest how to fix a data quality issue"""
    
    prompt = """You are a data quality expert. Based on the failed rule and sample data, provide a concise fix suggestion.

    Return the response as a JSON object with exactly these fields:
    {
        "problemSummary": "2-3 lines describing the issue and fix needed",
        "sqlFix": "The actual SQL query to fix the issue (if applicable)",
        "keyConsideration": "1-2 lines about the most important risk or consideration"
    }

    IMPORTANT: Return ONLY the raw JSON object. Do NOT wrap it in markdown code blocks, do NOT add any formatting, do NOT add any text before or after. Just the pure JSON object.
    """
    
    inputs = {
        "table_name": request.table_name,
        "rule_name": request.rule_name,
        "rule_type": request.rule_type,
        "failure_details": request.failure_details,
        "sample_failing_data": request.sample_failing_data,
        "user_feedback": request.user_feedback
    }
    
    try:
        ai_response = call_openai_with_cache(prompt, inputs, db=db)
        return AIResponse(
            response=ai_response,
            confidence=0.8,
            can_generate_sql=True,
            explanation="AI suggestion for fixing data quality issue"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to suggest fix: {str(e)}")

@router.post("/generate-sql", response_model=AIResponse, tags=["ai"])
def generate_sql(request: FixSQLRequest, db: Session = Depends(get_db)) -> AIResponse:
    """Generate SQL to fix a data quality issue"""
    
    prompt = """You are a SQL expert. Based on the suggested fix and sample data, generate the appropriate SQL statement to fix the data quality issue.

    Requirements:
    1. Generate safe, production-ready SQL
    2. Include proper WHERE clauses to target only affected rows
    3. Consider data types and constraints
    4. Provide both UPDATE and SELECT statements for verification
    5. Include comments explaining the logic

    Return the SQL as a clear, formatted statement.
    """
    
    inputs = {
        "table_name": request.table_name,
        "suggested_fix": request.suggested_fix,
        "column_name": request.column_name,
        "current_data_sample": request.current_data_sample
    }
    
    try:
        ai_response = call_openai_with_cache(prompt, inputs, db=db)
        return AIResponse(
            response=ai_response,
            confidence=0.9,
            can_generate_sql=True,
            generated_sql=ai_response,
            explanation="AI-generated SQL to fix data quality issue"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate SQL: {str(e)}")

@router.post("/generate-intelligent-rules", response_model=AIResponse, tags=["ai"])
def generate_intelligent_rules(request: RuleGenerationRequest, db: Session = Depends(get_db)) -> AIResponse:
    """Generate intelligent Great Expectations rules based on table schema and sample data"""
    
    prompt = """You are an expert data quality engineer. Analyze the table schema and sample data to automatically generate appropriate Great Expectations rules that will actually work when executed.

    CONTEXT: You have access to the complete table schema (column names, data types, constraints) and sample data. Use this information to intelligently decide which columns need validation and what types of validation are appropriate.

    CRITICAL REQUIREMENTS:
    1. Use ONLY these exact Great Expectations expectation types that are supported by the validation engine:
       - "expect_column_values_to_not_be_null" (for required columns)
       - "expect_column_values_to_match_regex" (for text format validation)
       - "expect_column_value_lengths_to_be_between" (for string length validation)
       - "expect_column_values_to_be_unique" (for unique constraints)
       - "expect_column_values_to_be_between" (for numeric range validation)

    2. Each rule MUST have these exact parameter structures:
       - For "expect_column_values_to_not_be_null": {"column": "column_name"}
       - For "expect_column_values_to_match_regex": {"column": "column_name", "pattern": "regex_pattern", "mostly": 0.95}
       - For "expect_column_value_lengths_to_be_between": {"column": "column_name", "min_value": 1, "max_value": 255}
       - For "expect_column_values_to_be_unique": {"column": "column_name"}
       - For "expect_column_values_to_be_between": {"column": "column_name", "min_value": 0, "max_value": 100}

    3. The "column" parameter MUST match an actual column name from the table schema
    4. Generate rules that will actually fail when data is invalid (don't make them too permissive)
    5. Use realistic validation criteria based on the data types and business context

    AUTOMATIC RULE GENERATION: Based on the data analysis, automatically:
    - Select which columns need validation (based on data types, patterns, and business logic)
    - Choose appropriate validation rules for each selected column
    - Generate complete Great Expectations configurations with proper parameters
    - Populate all required fields automatically

    Return the response as a JSON object with exactly these fields:
    {
        "rules": [
            {
                "rule_name": "descriptive_name",
                "rule_type": "exact_expectation_type_from_supported_list",
                "description": "what this rule checks and which column it validates",
                "parameters": "Complete parameters object with exact structure shown above",
                "ge_config": "Complete Great Expectations configuration with proper column references"
            }
        ],
        "summary": "Brief summary of the rules generated, which columns were selected for validation, and why these rules were chosen"
    }

    EXAMPLES OF VALID RULE STRUCTURES:
    - For a required ID column: {"rule_type": "expect_column_values_to_not_be_null", "parameters": {"column": "id"}}
    - For an email column: {"rule_type": "expect_column_values_to_match_regex", "parameters": {"column": "email", "pattern": "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$", "mostly": 0.95}}
    - For a name column: {"rule_type": "expect_column_value_lengths_to_be_between", "parameters": {"column": "name", "min_value": 1, "max_value": 100}}
    - For a unique identifier: {"rule_type": "expect_column_values_to_be_unique", "parameters": {"column": "user_id"}}
    - For an age column: {"rule_type": "expect_column_values_to_be_between", "parameters": {"column": "age", "min_value": 0, "max_value": 120}}

    IMPORTANT: 
    - Return ONLY the raw JSON object. Do NOT wrap it in markdown code blocks, do NOT add any formatting, do NOT add any text before or after. Just the pure JSON object.
    - Each rule must include the specific column name in the parameters object
    - Use ONLY the exact expectation types listed above
    - Generate rules that will actually validate data quality (not just pass everything)
    - Populate ALL fields automatically - don't ask the user for any additional information
    """
    
    inputs = {
        "table_name": request.table_name,
        "table_schema": request.table_schema,
        "sample_data": request.sample_data,
        "natural_language_description": request.natural_language_description
    }
    
    try:
        ai_response = call_openai_with_cache(prompt, inputs, db=db)
        return AIResponse(
            response=ai_response,
            confidence=0.9,
            can_generate_sql=False,
            explanation="AI-generated intelligent rules based on table analysis"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate intelligent rules: {str(e)}")

@router.post("/generate-user-rule", response_model=AIResponse, tags=["ai"])
def generate_user_rule(request: RuleGenerationRequest, db: Session = Depends(get_db)) -> AIResponse:
    """Generate a Great Expectations rule based on user's natural language description"""
    
    prompt = """You are an expert data quality engineer. Based on the user's natural language description and table schema, generate a working Great Expectations rule.

    CONTEXT: You have access to the complete table schema (column names, data types, constraints) and sample data. Use this information to generate a rule that matches the user's requirements.

    CRITICAL REQUIREMENTS:
    1. Use ONLY these exact Great Expectations expectation types that are supported by the validation engine:
       - "expect_column_values_to_not_be_null" (for required columns)
       - "expect_column_values_to_match_regex" (for text format validation)
       - "expect_column_value_lengths_to_be_between" (for string length validation)
       - "expect_column_values_to_be_unique" (for unique constraints)
       - "expect_column_values_to_be_between" (for numeric range validation)

    2. Each rule MUST have these exact parameter structures:
       - For "expect_column_values_to_not_be_null": {"column": "column_name"}
       - For "expect_column_values_to_match_regex": {"column": "column_name", "pattern": "regex_pattern", "mostly": 0.95}
       - For "expect_column_value_lengths_to_be_between": {"column": "column_name", "min_value": 1, "max_value": 255}
       - For "expect_column_values_to_be_unique": {"column": "column_name"}
       - For "expect_column_values_to_be_between": {"column": "column_name", "min_value": 0, "max_value": 100}

    3. The "column" parameter MUST match an actual column name from the table schema
    4. Generate a rule that will actually fail when data is invalid (don't make it too permissive)
    5. Use realistic validation criteria based on the user's description and data types

    USER REQUEST: The user has provided a natural language description of what they want to validate. Analyze this description and:
    - Determine which column(s) need validation
    - Choose the appropriate expectation type
    - Set realistic validation parameters
    - Ensure the rule will actually work when executed

    Return the response as a JSON object with exactly these fields:
    {
        "rule_name": "descriptive_name_based_on_user_request",
        "rule_type": "exact_expectation_type_from_supported_list",
        "description": "what this rule checks based on user's description",
        "parameters": "Complete parameters object with exact structure shown above",
        "ge_config": "Complete Great Expectations configuration with proper column references"
    }

    EXAMPLES OF VALID RULE STRUCTURES:
    - For a required ID column: {"rule_type": "expect_column_values_to_not_be_null", "parameters": {"column": "id"}}
    - For an email column: {"rule_type": "expect_column_values_to_match_regex", "parameters": {"column": "email", "pattern": "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$", "mostly": 0.95}}
    - For a name column: {"rule_type": "expect_column_value_lengths_to_be_between", "parameters": {"column": "name", "min_value": 1, "max_value": 100}}
    - For a unique identifier: {"rule_type": "expect_column_values_to_be_unique", "parameters": {"column": "user_id"}}
    - For an age column: {"rule_type": "expect_column_values_to_be_between", "parameters": {"column": "age", "min_value": 0, "max_value": 120}}

    IMPORTANT: 
    - Return ONLY the raw JSON object. Do NOT wrap it in markdown code blocks, do NOT add any formatting, do NOT add any text before or after. Just the pure JSON object.
    - Each rule must include the specific column name in the parameters object
    - Use ONLY the exact expectation types listed above
    - Generate a rule that will actually validate data quality (not just pass everything)
    - The rule should match the user's natural language description
    """
    
    inputs = {
        "table_name": request.table_name,
        "table_schema": request.table_schema,
        "sample_data": request.sample_data,
        "natural_language_description": request.natural_language_description
    }
    
    try:
        ai_response = call_openai_with_cache(prompt, inputs, db=db)
        return AIResponse(
            response=ai_response,
            confidence=0.9,
            can_generate_sql=False,
            explanation="AI-generated user rule based on natural language description"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate user rule: {str(e)}")

@router.delete("/cache/clear", tags=["ai"])
def clear_ai_cache(db: Session = Depends(get_db)):
    """Clear the AI response cache"""
    try:
        db.query(AICacheModel).delete()
        db.commit()
        return {"message": "AI cache cleared successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to clear cache: {str(e)}")

@router.get("/cache/status", tags=["ai"])
def get_cache_status(db: Session = Depends(get_db)):
    """Get cache status and statistics"""
    try:
        total_cache_entries = db.query(AICacheModel).count()
        oldest_entry = db.query(AICacheModel).order_by(AICacheModel.created_at.asc()).first()
        newest_entry = db.query(AICacheModel).order_by(AICacheModel.created_at.desc()).first()
        
        return {
            "total_cache_entries": total_cache_entries,
            "oldest_entry": oldest_entry.created_at.isoformat() if oldest_entry else None,
            "newest_entry": newest_entry.created_at.isoformat() if newest_entry else None,
            "cache_size_mb": total_cache_entries * 0.1  # Rough estimate
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get cache status: {str(e)}")
