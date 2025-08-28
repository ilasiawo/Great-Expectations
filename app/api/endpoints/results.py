from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Optional
from pydantic import BaseModel
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.services.db_service import get_db, ValidationResult as ValidationResultModel, ExecutionSummary as ExecutionSummaryModel
import json
import uuid
from decimal import Decimal

router = APIRouter()

# Custom JSON encoder to handle Decimal types and Date types
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        elif isinstance(obj, datetime):
            return obj.isoformat()
        elif hasattr(obj, 'date'):  # Handle date objects
            return obj.isoformat()
        return super().default(obj)

# Helper function to safely serialize data
def safe_json_dumps(data):
    """Safely serialize data to JSON, handling Decimal types and Date types"""
    return json.dumps(data, cls=DecimalEncoder)

# Helper function to safely serialize row data for validation results
def safe_serialize_row(row_data):
    """Safely serialize a row of data for JSON response"""
    if not row_data:
        return {}
    
    serialized = {}
    for key, value in row_data.items():
        if value is None:
            serialized[key] = None
        elif isinstance(value, datetime):
            serialized[key] = value.isoformat()
        elif hasattr(value, 'date'):  # Handle date objects
            serialized[key] = value.isoformat()
        elif isinstance(value, Decimal):
            serialized[key] = float(value)
        else:
            serialized[key] = value
    
    return serialized

# Pydantic models for request/response
class RuleExecutionRequest(BaseModel):
    table_name: str
    rule_ids: List[int]
    include_sample_data: bool = False

class ValidationResult(BaseModel):
    rule_id: int
    rule_name: str
    rule_type: str
    status: str  # "passed", "failed", "error"
    success_count: int
    failure_count: int
    total_count: int
    failure_details: Optional[Dict] = None
    sample_failing_data: Optional[List[Dict]] = None
    execution_time: float
    executed_at: datetime

    class Config:
        from_attributes = True

class ExecutionSummary(BaseModel):
    execution_id: str
    table_name: str
    total_rules: int
    passed_rules: int
    failed_rules: int
    error_rules: int
    total_execution_time: float
    executed_at: datetime
    results: List[ValidationResult]

    class Config:
        from_attributes = True

def execute_great_expectations_rules(table_name: str, rule_ids: List[int], db: Session) -> List[Dict]:
    """Execute Great Expectations rules against the database table"""
    from app.services.db_service import Rule as RuleModel
    
    results = []
    
    # Get the rules from database
    rules = db.query(RuleModel).filter(
        RuleModel.id.in_(rule_ids),
        RuleModel.table_name == table_name
    ).all()
    
    if not rules:
        return []
    
    # Get sample data from the table for validation
    from app.services.db_service import get_table_sample
    raw_sample_data = get_table_sample(table_name, limit=100)  # Get up to 100 rows
    
    # Safely serialize the sample data to avoid JSON serialization issues
    sample_data = [safe_serialize_row(row) for row in raw_sample_data]
    
    if not sample_data:
        # If no data, mark all rules as passed with 0 counts
        for rule in rules:
            results.append({
                "rule_id": rule.id,
                "rule_name": rule.name,
                "rule_type": rule.rule_type,
                "status": "passed",
                "success_count": 0,
                "failure_count": 0,
                "total_count": 0,
                "failure_details": {"message": "No data in table to validate"},
                "sample_failing_data": [],
                "execution_time": 0.0,
                "executed_at": datetime.now(timezone.utc)
            })
        return results
    
    # Execute each rule
    for rule in rules:
        start_time = datetime.now(timezone.utc)
        
        try:
            # Parse rule parameters and configuration
            parameters = rule.parameters_dict if hasattr(rule, 'parameters_dict') else {}
            ge_config = rule.ge_config_dict if hasattr(rule, 'ge_config_dict') else {}
            
            print(f"DEBUG: Rule {rule.name} - Parameters: {parameters}, GE Config: {ge_config}")
            print(f"DEBUG: Rule column field: {rule.column}")
            
            # Get the column to validate
            column_name = parameters.get('column') or rule.column
            
            print(f"DEBUG: Final column name for validation: {column_name}")
            
            if not column_name:
                # If no column specified, skip this rule
                results.append({
                    "rule_id": rule.id,
                    "rule_name": rule.name,
                    "rule_type": rule.rule_type,
                    "status": "error",
                    "success_count": 0,
                    "failure_count": 0,
                    "total_count": 0,
                    "failure_details": {"message": "No column specified for validation"},
                    "sample_failing_data": [],
                    "execution_time": 0.0,
                    "executed_at": datetime.now(timezone.utc)
                })
                continue
            
            # Execute validation based on rule type
            validation_result = execute_rule_validation(
                rule.rule_type, 
                sample_data, 
                column_name, 
                parameters, 
                ge_config
            )
            
            execution_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            results.append({
                "rule_id": rule.id,
                "rule_name": rule.name,
                "rule_type": rule.rule_type,
                "status": validation_result["status"],
                "success_count": validation_result["success_count"],
                "failure_count": validation_result["failure_count"],
                "total_count": validation_result["total_count"],
                "failure_details": validation_result.get("failure_details"),
                "sample_failing_data": validation_result.get("sample_failing_data", []),
                "execution_time": execution_time,
                "executed_at": datetime.now(timezone.utc)
            })
            
        except Exception as e:
            execution_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            results.append({
                "rule_id": rule.id,
                "rule_name": rule.name,
                "rule_type": rule.rule_type,
                "status": "error",
                "success_count": 0,
                "failure_count": 0,
                "total_count": 0,
                "failure_details": {"message": f"Validation error: {str(e)}"},
                "sample_failing_data": [],
                "execution_time": execution_time,
                "executed_at": datetime.now(timezone.utc)
            })
    
    return results

def execute_rule_validation(rule_type: str, data: List[Dict], column: str, parameters: Dict, ge_config: Dict) -> Dict:
    """Execute a specific rule type against the data"""
    
    print(f"DEBUG: Executing rule validation - Type: {rule_type}, Column: {column}, Parameters: {parameters}, GE Config: {ge_config}")
    
    if not data:
        print("DEBUG: No data to validate")
        return {
            "status": "passed",
            "success_count": 0,
            "failure_count": 0,
            "total_count": 0
        }
    
    total_count = len(data)
    success_count = 0
    failure_count = 0
    failing_data = []
    
    # Extract column values
    column_values = [row.get(column) for row in data if column in row]
    print(f"DEBUG: Found {len(column_values)} values in column '{column}' out of {total_count} total rows")
    print(f"DEBUG: Sample column values: {column_values[:5]}")
    
    # Use ge_config if available, otherwise fall back to parameters
    if ge_config and "kwargs" in ge_config:
        # Use Great Expectations configuration
        ge_kwargs = ge_config["kwargs"]
        print(f"DEBUG: Using GE config kwargs: {ge_kwargs}")
        
        # Map GE expectation types to validation logic
        if rule_type in ["not_null", "expect_column_values_to_not_be_null"]:
            # Check for null values
            for i, value in enumerate(column_values):
                if value is None:
                    failure_count += 1
                    failing_data.append(data[i])
                else:
                    success_count += 1
                    
        elif rule_type in ["regex", "expect_column_values_to_match_regex"]:
            # Check regex pattern
            import re
            regex_pattern = ge_kwargs.get("regex", "^.*$")
            mostly = ge_kwargs.get("mostly", 1.0)
            
            try:
                pattern = re.compile(regex_pattern)
                for i, value in enumerate(column_values):
                    if value is None:
                        # Skip null values for regex validation
                        continue
                    if pattern.match(str(value)):
                        success_count += 1
                    else:
                        failure_count += 1
                        failing_data.append(data[i])
            except re.error:
                # Invalid regex
                return {
                    "status": "error",
                    "success_count": 0,
                    "failure_count": 0,
                    "total_count": total_count,
                    "failure_details": {"message": f"Invalid regex pattern: {regex_pattern}"}
                }
                
        elif rule_type in ["range", "expect_column_values_to_be_between"]:
            # Check range values
            min_value = ge_kwargs.get("min_value")
            max_value = ge_kwargs.get("max_value")
            
            for i, value in enumerate(column_values):
                if value is None:
                    continue
                try:
                    numeric_value = float(value) if value != "" else None
                    if numeric_value is None:
                        failure_count += 1
                        failing_data.append(data[i])
                    elif (min_value is None or numeric_value >= min_value) and (max_value is None or numeric_value <= max_value):
                        success_count += 1
                    else:
                        failure_count += 1
                        failing_data.append(data[i])
                except (ValueError, TypeError):
                    failure_count += 1
                    failing_data.append(data[i])
                
        elif rule_type in ["length", "expect_column_value_lengths_to_be_between"]:
            # Check string length
            min_length = ge_kwargs.get("min_value", 0)
            max_length = ge_kwargs.get("max_value")
            
            for i, value in enumerate(column_values):
                if value is None:
                    continue
                try:
                    value_length = len(str(value))
                    if min_length <= value_length and (max_length is None or value_length <= max_length):
                        success_count += 1
                    else:
                        failure_count += 1
                        failing_data.append(data[i])
                except (ValueError, TypeError):
                    failure_count += 1
                    failing_data.append(data[i])
                    
        elif rule_type in ["unique", "expect_column_values_to_be_unique"]:
            # Check for unique values
            seen_values = set()
            for i, value in enumerate(column_values):
                if value in seen_values:
                    failure_count += 1
                    failing_data.append(data[i])
                else:
                    seen_values.add(value)
                    success_count += 1
                    
        else:
            # Unknown rule type with GE config, mark as passed
            success_count = total_count
            failure_count = 0
            
    else:
        # Fall back to parameters-based validation (legacy support)
        print(f"DEBUG: No GE config, using parameters: {parameters}")
        
        # Map frontend rule types to backend validation logic
        if rule_type in ["not_null", "expect_column_values_to_not_be_null"]:
            # Check for null values
            for i, value in enumerate(column_values):
                if value is None:
                    failure_count += 1
                    failing_data.append(data[i])
                else:
                    success_count += 1
                    
        elif rule_type in ["regex", "expect_column_values_to_match_regex"]:
            # Check regex pattern
            import re
            regex_pattern = parameters.get("pattern", "^.*$")
            mostly = parameters.get("mostly", 1.0)
            
            try:
                pattern = re.compile(regex_pattern)
                for i, value in enumerate(column_values):
                    if value is None:
                        # Skip null values for regex validation
                        continue
                    if pattern.match(str(value)):
                        success_count += 1
                    else:
                        failure_count += 1
                        failing_data.append(data[i])
            except re.error:
                # Invalid regex
                return {
                    "status": "error",
                    "success_count": 0,
                    "failure_count": 0,
                    "total_count": total_count,
                    "failure_details": {"message": f"Invalid regex pattern: {regex_pattern}"}
                }
                
        elif rule_type in ["range", "expect_column_values_to_be_between"]:
            # Check range values
            min_value = parameters.get("min_value")
            max_value = parameters.get("max_value")
            
            for i, value in enumerate(column_values):
                if value is None:
                    continue
                try:
                    numeric_value = float(value) if value != "" else None
                    if numeric_value is None:
                        failure_count += 1
                        failing_data.append(data[i])
                    elif (min_value is None or numeric_value >= min_value) and (max_value is None or numeric_value <= max_value):
                        success_count += 1
                    else:
                        failure_count += 1
                        failing_data.append(data[i])
                except (ValueError, TypeError):
                    failure_count += 1
                    failing_data.append(data[i])
                
        elif rule_type in ["length", "expect_column_value_lengths_to_be_between"]:
            # Check string length
            min_length = parameters.get("min_value", 0)
            max_length = parameters.get("max_value")
            
            for i, value in enumerate(column_values):
                if value is None:
                    continue
                try:
                    value_length = len(str(value))
                    if min_length <= value_length and (max_length is None or value_length <= max_length):
                        success_count += 1
                    else:
                        failure_count += 1
                        failing_data.append(data[i])
                except (ValueError, TypeError):
                    failure_count += 1
                    failing_data.append(data[i])
                    
        elif rule_type in ["unique", "expect_column_values_to_be_unique"]:
            # Check for unique values
            seen_values = set()
            for i, value in enumerate(column_values):
                if value in seen_values:
                    failure_count += 1
                    failing_data.append(data[i])
                else:
                    seen_values.add(value)
                    success_count += 1
                    
        else:
            # Default: mark as passed for unknown rule types
            success_count = total_count
            failure_count = 0
    
    # Determine status
    if failure_count == 0:
        status = "passed"
    else:
        status = "failed"
    
    # Prepare failure details
    failure_details = None
    if failure_count > 0:
        failure_details = {
            "message": f"Found {failure_count} values that failed validation",
            "total_checked": total_count,
            "rule_type": rule_type
        }
    
    # Safely serialize failing data to avoid JSON serialization issues
    safe_failing_data = [safe_serialize_row(row) for row in failing_data[:5]]
    
    return {
        "status": status,
        "success_count": success_count,
        "failure_count": failure_count,
        "total_count": total_count,
        "failure_details": failure_details,
        "sample_failing_data": safe_failing_data  # Limit to 5 examples
    }

@router.post("/{table_name}/run-rules", response_model=ExecutionSummary, tags=["results"])
def run_rules(table_name: str, request: RuleExecutionRequest, db: Session = Depends(get_db)) -> ExecutionSummary:
    """Run Great Expectations rules against a table"""
    try:
        if not request.rule_ids:
            raise HTTPException(status_code=400, detail="No rule IDs provided")
        
        # Execute rule execution
        start_time = datetime.now(timezone.utc)
        results = execute_great_expectations_rules(table_name, request.rule_ids, db)
        end_time = datetime.now(timezone.utc)
        
        execution_time = (end_time - start_time).total_seconds()
        
        # Calculate summary
        passed_rules = sum(1 for r in results if r["status"] == "passed")
        failed_rules = sum(1 for r in results if r["status"] == "failed")
        error_rules = sum(1 for r in results if r["status"] == "error")
        
        execution_id = f"exec_{uuid.uuid4().hex[:8]}_{int(datetime.utcnow().timestamp())}"
        
        # Create execution summary in database
        db_execution = ExecutionSummaryModel(
            execution_id=execution_id,
            table_name=table_name,
            total_rules=len(results),
            passed_rules=passed_rules,
            failed_rules=failed_rules,
            error_rules=error_rules,
            total_execution_time=execution_time,
            executed_at=start_time
        )
        
        db.add(db_execution)
        db.commit()
        db.refresh(db_execution)
        
        # Store validation results in database
        for result in results:
            db_result = ValidationResultModel(
                execution_id=execution_id,
                table_name=table_name,
                rule_id=result["rule_id"],
                rule_name=result["rule_name"],
                rule_type=result["rule_type"],
                status=result["status"],
                success_count=result["success_count"],
                failure_count=result["failure_count"],
                total_count=result["total_count"],
                failure_details=safe_json_dumps(result["failure_details"]) if result["failure_details"] else None,
                sample_failing_data=safe_json_dumps(result["sample_failing_data"]) if result["sample_failing_data"] else None,
                execution_time=result["execution_time"],
                executed_at=result["executed_at"]
            )
            db.add(db_result)
        
        db.commit()
        
        # Convert to response model
        summary = ExecutionSummary(
            execution_id=execution_id,
            table_name=table_name,
            total_rules=len(results),
            passed_rules=passed_rules,
            failed_rules=failed_rules,
            error_rules=error_rules,
            total_execution_time=execution_time,
            executed_at=start_time,
            results=[ValidationResult(**result) for result in results]
        )
        
        return summary
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to run rules: {str(e)}")

@router.get("/{table_name}/latest", response_model=ExecutionSummary, tags=["results"])
def get_latest_results(table_name: str, db: Session = Depends(get_db)) -> ExecutionSummary:
    """Get the latest validation results for a table"""
    try:
        # Find the most recent execution for this table
        latest_execution = db.query(ExecutionSummaryModel).filter(
            ExecutionSummaryModel.table_name == table_name
        ).order_by(ExecutionSummaryModel.executed_at.desc()).first()
        
        if not latest_execution:
            raise HTTPException(status_code=404, detail="No results found for this table")
        
        # Get validation results for this execution
        validation_results = db.query(ValidationResultModel).filter(
            ValidationResultModel.execution_id == latest_execution.execution_id
        ).all()
        
        # Convert to response models
        results = []
        for result in validation_results:
            result_dict = {
                "rule_id": result.rule_id,
                "rule_name": result.rule_name,
                "rule_type": result.rule_type,
                "status": result.status,
                "success_count": result.success_count,
                "failure_count": result.failure_count,
                "total_count": result.total_count,
                "failure_details": json.loads(result.failure_details) if result.failure_details else None,
                "sample_failing_data": json.loads(result.sample_failing_data) if result.sample_failing_data else None,
                "execution_time": float(result.execution_time),
                "executed_at": result.executed_at
            }
            results.append(ValidationResult(**result_dict))
        
        summary = ExecutionSummary(
            execution_id=latest_execution.execution_id,
            table_name=latest_execution.table_name,
            total_rules=latest_execution.total_rules,
            passed_rules=latest_execution.passed_rules,
            failed_rules=latest_execution.failed_rules,
            error_rules=latest_execution.error_rules,
            total_execution_time=float(latest_execution.total_execution_time),
            executed_at=latest_execution.executed_at,
            results=results
        )
        
        return summary
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get latest results: {str(e)}")

@router.get("/{table_name}/history", response_model=List[ExecutionSummary], tags=["results"])
def get_execution_history(table_name: str, limit: int = 10, db: Session = Depends(get_db)) -> List[ExecutionSummary]:
    """Get execution history for a table"""
    try:
        # Get executions for this table
        executions = db.query(ExecutionSummaryModel).filter(
            ExecutionSummaryModel.table_name == table_name
        ).order_by(ExecutionSummaryModel.executed_at.desc()).limit(limit).all()
        
        result = []
        for execution in executions:
            # Get validation results for this execution
            validation_results = db.query(ValidationResultModel).filter(
                ValidationResultModel.execution_id == execution.execution_id
            ).all()
            
            # Convert to response models
            results = []
            for result_item in validation_results:
                result_dict = {
                    "rule_id": result_item.rule_id,
                    "rule_name": result_item.rule_name,
                    "rule_type": result_item.rule_type,
                    "status": result_item.status,
                    "success_count": result_item.success_count,
                    "failure_count": result_item.failure_count,
                    "total_count": result_item.total_count,
                    "failure_details": json.loads(result_item.failure_details) if result_item.failure_details else None,
                    "sample_failing_data": json.loads(result_item.sample_failing_data) if result_item.sample_failing_data else None,
                    "execution_time": float(result_item.execution_time),
                    "executed_at": result_item.executed_at
                }
                results.append(ValidationResult(**result_dict))
            
            summary = ExecutionSummary(
                execution_id=execution.execution_id,
                table_name=execution.table_name,
                total_rules=execution.total_rules,
                passed_rules=execution.passed_rules,
                failed_rules=execution.failed_rules,
                error_rules=execution.error_rules,
                total_execution_time=float(execution.total_execution_time),
                executed_at=execution.executed_at,
                results=results
            )
            result.append(summary)
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get execution history: {str(e)}")

@router.get("/execution/{execution_id}", response_model=ExecutionSummary, tags=["results"])
def get_execution_by_id(execution_id: str, db: Session = Depends(get_db)) -> ExecutionSummary:
    """Get specific execution results by ID"""
    try:
        execution = db.query(ExecutionSummaryModel).filter(
            ExecutionSummaryModel.execution_id == execution_id
        ).first()
        
        if not execution:
            raise HTTPException(status_code=404, detail="Execution not found")
        
        # Get validation results for this execution
        validation_results = db.query(ValidationResultModel).filter(
            ValidationResultModel.execution_id == execution_id
        ).all()
        
        # Convert to response models
        results = []
        for result in validation_results:
            result_dict = {
                "rule_id": result.rule_id,
                "rule_name": result.rule_name,
                "rule_type": result.rule_type,
                "status": result.status,
                "success_count": result.success_count,
                "failure_count": result.failure_count,
                "total_count": result.total_count,
                "failure_details": json.loads(result.failure_details) if result.failure_details else None,
                "sample_failing_data": json.loads(result.sample_failing_data) if result.sample_failing_data else None,
                "execution_time": float(result.execution_time),
                "executed_at": result.executed_at
            }
            results.append(ValidationResult(**result_dict))
        
        summary = ExecutionSummary(
            execution_id=execution.execution_id,
            table_name=execution.table_name,
            total_rules=execution.total_rules,
            passed_rules=execution.passed_rules,
            failed_rules=execution.failed_rules,
            error_rules=execution.error_rules,
            total_execution_time=float(execution.total_execution_time),
            executed_at=execution.executed_at,
            results=results
        )
        
        return summary
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get execution: {str(e)}")

@router.delete("/execution/{execution_id}", tags=["results"])
def delete_execution(execution_id: str, db: Session = Depends(get_db)):
    """Delete execution results (for cache management)"""
    try:
        # Delete validation results first
        db.query(ValidationResultModel).filter(
            ValidationResultModel.execution_id == execution_id
        ).delete()
        
        # Delete execution summary
        execution = db.query(ExecutionSummaryModel).filter(
            ExecutionSummaryModel.execution_id == execution_id
        ).first()
        
        if not execution:
            raise HTTPException(status_code=404, detail="Execution not found")
        
        db.delete(execution)
        db.commit()
        
        return {"message": "Execution results deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete execution: {str(e)}")

@router.get("/cache/status", tags=["results"])
def get_cache_status(db: Session = Depends(get_db)):
    """Get cache status and statistics"""
    try:
        total_executions = db.query(ExecutionSummaryModel).count()
        total_rules_executed = db.query(ValidationResultModel).count()
        
        # Get last updated time
        last_execution = db.query(ExecutionSummaryModel).order_by(
            ExecutionSummaryModel.executed_at.desc()
        ).first()
        
        return {
            "total_cached_executions": total_executions,
            "total_rules_executed": total_rules_executed,
            "cache_size_mb": total_executions * 0.1,  # Rough estimate
            "last_updated": last_execution.executed_at.isoformat() if last_execution else None
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get cache status: {str(e)}")
