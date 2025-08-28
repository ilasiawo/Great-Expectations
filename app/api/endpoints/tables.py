from fastapi import APIRouter, HTTPException
from typing import List, Dict
from app.services.db_service import list_tables, get_table_schema, get_table_sample

router = APIRouter()

@router.get("/", tags=["tables"])
def list_all_tables() -> List[str]:
    """List all tables in the database"""
    try:
        tables = list_tables()
        if not tables:
            # If no tables exist, create sample tables
            from app.services.db_service import create_sample_tables, init_db
            init_db()
            create_sample_tables()
            tables = list_tables()
        return tables
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list tables: {str(e)}")

@router.get("/{table_name}/schema", tags=["tables"])
def get_table_schema_endpoint(table_name: str) -> Dict:
    """Get schema for a specific table"""
    try:
        schema = get_table_schema(table_name)
        if not schema["columns"]:
            raise HTTPException(status_code=404, detail=f"Table '{table_name}' not found or has no columns")
        return schema
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get schema for table '{table_name}': {str(e)}")

@router.get("/{table_name}/sample", tags=["tables"])
def get_table_sample_endpoint(table_name: str, limit: int = 10) -> List[Dict]:
    """Get sample data from a specific table"""
    try:
        if limit > 100:  # Prevent excessive data retrieval
            limit = 100
        
        sample_data = get_table_sample(table_name, limit)
        if not sample_data:
            raise HTTPException(status_code=404, detail=f"Table '{table_name}' not found or has no data")
        return sample_data
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get sample data for table '{table_name}': {str(e)}")
