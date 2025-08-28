from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Optional
from pydantic import BaseModel
import json
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.services.db_service import get_db, Rule as RuleModel

router = APIRouter()

# Pydantic models for request/response
class RuleCreate(BaseModel):
    name: str
    description: str
    column: str
    rule_type: str  # e.g., "not_null", "range", "regex", "unique"
    parameters: Dict  # e.g., {"min": 18, "max": 99} for range
    ge_config: Dict  # Great Expectations configuration

class RuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    column: Optional[str] = None
    rule_type: Optional[str] = None
    parameters: Optional[Dict] = None
    ge_config: Optional[Dict] = None

class Rule(BaseModel):
    id: int
    table_name: str
    name: str
    description: str
    column: str
    rule_type: str
    parameters: Dict
    ge_config: Dict
    version: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ImportRulesRequest(BaseModel):
    source_table: str
    rule_ids: List[int]

@router.get("/{table_name}", response_model=List[Rule], tags=["rules"])
def list_rules(table_name: str, db: Session = Depends(get_db)) -> List[Rule]:
    """List all rules for a specific table"""
    try:
        rules = db.query(RuleModel).filter(RuleModel.table_name == table_name).all()
        
        result = []
        for rule in rules:
            rule_dict = {
                "id": rule.id,
                "table_name": rule.table_name,
                "name": rule.name,
                "description": rule.description,
                "column": rule.column,
                "rule_type": rule.rule_type,
                "parameters": rule.parameters_dict,
                "ge_config": rule.ge_config_dict,
                "version": rule.version,
                "created_at": rule.created_at,
                "updated_at": rule.updated_at
            }
            result.append(Rule(**rule_dict))
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch rules: {str(e)}")

@router.get("/{table_name}/export", tags=["rules"])
def export_rules(table_name: str, db: Session = Depends(get_db)):
    """Export all rules for a table as JSON"""
    try:
        rules = db.query(RuleModel).filter(RuleModel.table_name == table_name).all()
        
        export_data = []
        for rule in rules:
            rule_dict = {
                "id": rule.id,
                "table_name": rule.table_name,
                "name": rule.name,
                "description": rule.description,
                "column": rule.column,
                "rule_type": rule.rule_type,
                "parameters": json.loads(rule.parameters),
                "ge_config": json.loads(rule.ge_config),
                "version": rule.version,
                "created_at": rule.created_at.isoformat() if rule.created_at else None,
                "updated_at": rule.updated_at.isoformat() if rule.updated_at else None
            }
            export_data.append(rule_dict)
        
        return {"rules": export_data, "exported_at": datetime.now(timezone.utc).isoformat()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to export rules: {str(e)}")

@router.post("/{table_name}/cleanup", tags=["rules"])
def cleanup_orphaned_results(table_name: str, db: Session = Depends(get_db)):
    """Clean up orphaned validation results that reference deleted rules"""
    try:
        from app.services.db_service import ValidationResult
        
        # Find validation results that reference non-existent rules
        orphaned_results = db.query(ValidationResult).filter(
            ValidationResult.table_name == table_name
        ).all()
        
        cleaned_count = 0
        for result in orphaned_results:
            # Check if the referenced rule still exists
            rule_exists = db.query(RuleModel).filter(
                RuleModel.id == result.rule_id
            ).first()
            
            if not rule_exists:
                db.delete(result)
                cleaned_count += 1
        
        db.commit()
        
        return {
            "message": f"Cleanup completed",
            "cleaned_results": cleaned_count,
            "total_results": len(orphaned_results)
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to cleanup orphaned results: {str(e)}")

@router.post("/{table_name}/import", response_model=List[Rule], tags=["rules"])
def import_rules(table_name: str, import_request: ImportRulesRequest, db: Session = Depends(get_db)) -> List[Rule]:
    """Import rules from another table"""
    try:
        # Get source rules
        source_rules = db.query(RuleModel).filter(
            RuleModel.table_name == import_request.source_table,
            RuleModel.id.in_(import_request.rule_ids)
        ).all()
        
        if not source_rules:
            raise HTTPException(status_code=404, detail="No source rules found")
        
        imported_rules = []
        
        for source_rule in source_rules:
            # Check if rule with same name already exists
            existing_rule = db.query(RuleModel).filter(
                RuleModel.table_name == table_name,
                RuleModel.name == source_rule.name
            ).first()
            
            if existing_rule:
                continue  # Skip if rule already exists
            
            # Create new rule in target table
            new_rule = RuleModel(
                table_name=table_name,
                name=source_rule.name,
                description=source_rule.description,
                column=source_rule.column,
                rule_type=source_rule.rule_type,
                parameters=source_rule.parameters,
                ge_config=source_rule.ge_config,
                version=1,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            
            db.add(new_rule)
            imported_rules.append(new_rule)
        
        db.commit()
        
        # Convert to response models
        result = []
        for rule in imported_rules:
            rule_dict = {
                "id": rule.id,
                "table_name": rule.table_name,
                "name": rule.name,
                "description": rule.description,
                "column": rule.column,
                "rule_type": rule.rule_type,
                "parameters": json.loads(rule.parameters),
                "ge_config": json.loads(rule.ge_config),
                "version": rule.version,
                "created_at": rule.created_at,
                "updated_at": rule.updated_at
            }
            result.append(Rule(**rule_dict))
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to import rules: {str(e)}")

@router.get("/{table_name}/available", tags=["rules"])
def get_available_tables(db: Session = Depends(get_db)) -> List[str]:
    """Get list of tables that have rules (for import functionality)"""
    try:
        tables = db.query(RuleModel.table_name).distinct().all()
        return [table[0] for table in tables]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch available tables: {str(e)}")

@router.post("/{table_name}", response_model=Rule, tags=["rules"])
def create_rule(table_name: str, rule: RuleCreate, db: Session = Depends(get_db)) -> Rule:
    """Create a new rule for a specific table"""
    try:
        # Validate that the table exists (basic check)
        from app.services.db_service import list_tables
        available_tables = list_tables()
        if table_name not in available_tables:
            raise HTTPException(status_code=400, detail=f"Table '{table_name}' does not exist")
        
        # Create new rule
        new_rule = RuleModel(
            table_name=table_name,
            name=rule.name,
            description=rule.description,
            column=rule.column,
            rule_type=rule.rule_type,
            parameters=json.dumps(rule.parameters),
            ge_config=json.dumps(rule.ge_config),
            version=1,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        
        db.add(new_rule)
        db.commit()
        db.refresh(new_rule)
        
        # Return the created rule
        rule_dict = {
            "id": new_rule.id,
            "table_name": new_rule.table_name,
            "name": new_rule.name,
            "description": new_rule.description,
            "column": new_rule.column,
            "rule_type": new_rule.rule_type,
            "parameters": rule.parameters,
            "ge_config": rule.ge_config,
            "version": new_rule.version,
            "created_at": new_rule.created_at,
            "updated_at": new_rule.updated_at
        }
        
        return Rule(**rule_dict)
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create rule: {str(e)}")

@router.get("/{table_name}/{rule_id}", response_model=Rule, tags=["rules"])
def get_rule(table_name: str, rule_id: int, db: Session = Depends(get_db)) -> Rule:
    """Get a specific rule by ID"""
    try:
        rule = db.query(RuleModel).filter(
            RuleModel.table_name == table_name,
            RuleModel.id == rule_id
        ).first()
        
        if not rule:
            raise HTTPException(status_code=404, detail="Rule not found")
        
        rule_dict = {
            "id": rule.id,
            "table_name": rule.table_name,
            "name": rule.name,
            "description": rule.description,
            "column": rule.column,
            "rule_type": rule.rule_type,
            "parameters": rule.parameters_dict,
            "ge_config": rule.ge_config_dict,
            "version": rule.version,
            "created_at": rule.created_at,
            "updated_at": rule.updated_at
        }
        
        return Rule(**rule_dict)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch rule: {str(e)}")

@router.put("/{table_name}/{rule_id}", response_model=Rule, tags=["rules"])
def update_rule(table_name: str, rule_id: int, rule: RuleUpdate, db: Session = Depends(get_db)) -> Rule:
    """Update an existing rule"""
    try:
        existing_rule = db.query(RuleModel).filter(
            RuleModel.table_name == table_name,
            RuleModel.id == rule_id
        ).first()
        
        if not existing_rule:
            raise HTTPException(status_code=404, detail="Rule not found")
        
        # Update fields
        if rule.name is not None:
            existing_rule.name = rule.name
        if rule.description is not None:
            existing_rule.description = rule.description
        if rule.column is not None:
            existing_rule.column = rule.column
        if rule.rule_type is not None:
            existing_rule.rule_type = rule.rule_type
        if rule.parameters is not None:
            existing_rule.parameters = json.dumps(rule.parameters)
        if rule.ge_config is not None:
            existing_rule.ge_config = json.dumps(rule.ge_config)
        
        existing_rule.updated_at = datetime.now(timezone.utc)
        existing_rule.version += 1
        
        db.commit()
        db.refresh(existing_rule)
        
        # Return updated rule
        rule_dict = {
            "id": existing_rule.id,
            "table_name": existing_rule.table_name,
            "name": existing_rule.name,
            "description": existing_rule.description,
            "column": existing_rule.column,
            "rule_type": existing_rule.rule_type,
            "parameters": json.loads(existing_rule.parameters),
            "ge_config": json.loads(existing_rule.ge_config),
            "version": existing_rule.version,
            "created_at": existing_rule.created_at,
            "updated_at": existing_rule.updated_at
        }
        
        return Rule(**rule_dict)
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update rule: {str(e)}")

@router.delete("/{table_name}/{rule_id}", tags=["rules"])
def delete_rule(table_name: str, rule_id: int, db: Session = Depends(get_db)):
    """Delete a rule and clean up associated results"""
    try:
        rule = db.query(RuleModel).filter(
            RuleModel.table_name == table_name,
            RuleModel.id == rule_id
        ).first()
        
        if not rule:
            raise HTTPException(status_code=404, detail="Rule not found")
        
        # Clean up associated validation results
        from app.services.db_service import ValidationResult, ExecutionSummary
        
        # Delete validation results for this rule
        db.query(ValidationResult).filter(
            ValidationResult.rule_id == rule_id
        ).delete()
        
        # Note: We don't delete execution summaries as they contain historical data
        # but we could mark them as "orphaned" if needed
        
        # Delete the rule
        db.delete(rule)
        db.commit()
        
        return {"message": "Rule deleted successfully and associated results cleaned up"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete rule: {str(e)}")
