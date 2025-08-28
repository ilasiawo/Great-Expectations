import os
import json
from sqlalchemy import create_engine, text, MetaData, Table, Column, Integer, String, DateTime, Boolean, Numeric, Date, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime, timezone
from typing import List, Dict, Optional
from app.core.config import DATABASE_URL

# Create database engine from connection string
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Define database models
class Rule(Base):
    __tablename__ = "rules"
    
    id = Column(Integer, primary_key=True, index=True)
    table_name = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    column = Column(String, nullable=False)
    rule_type = Column(String, nullable=False)
    parameters = Column(Text)  # JSON string
    ge_config = Column(Text)   # JSON string
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    @property
    def parameters_dict(self) -> Dict:
        """Convert parameters JSON string to dictionary"""
        if self.parameters:
            try:
                return json.loads(self.parameters)
            except (json.JSONDecodeError, TypeError):
                return {}
        return {}
    
    @property
    def ge_config_dict(self) -> Dict:
        """Convert ge_config JSON string to dictionary"""
        if self.ge_config:
            try:
                return json.loads(self.ge_config)
            except (json.JSONDecodeError, TypeError):
                return {}
        return {}

class ValidationResult(Base):
    __tablename__ = "validation_results"
    
    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(String, nullable=False, index=True)
    table_name = Column(String, nullable=False, index=True)
    rule_id = Column(Integer, nullable=False)
    rule_name = Column(String, nullable=False)
    rule_type = Column(String, nullable=False)
    status = Column(String, nullable=False)  # passed, failed, error
    success_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    total_count = Column(Integer, default=0)
    failure_details = Column(Text)  # JSON string
    sample_failing_data = Column(Text)  # JSON string
    execution_time = Column(Numeric, default=0)
    executed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class ExecutionSummary(Base):
    __tablename__ = "execution_summaries"
    
    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(String, nullable=False, unique=True, index=True)
    table_name = Column(String, nullable=False, index=True)
    total_rules = Column(Integer, default=0)
    passed_rules = Column(Integer, default=0)
    failed_rules = Column(Integer, default=0)
    error_rules = Column(Integer, default=0)
    total_execution_time = Column(Numeric, default=0)
    executed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class AICache(Base):
    __tablename__ = "ai_cache"
    
    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String, nullable=False, unique=True, index=True)
    prompt = Column(Text, nullable=False)
    inputs = Column(Text, nullable=False)  # JSON string
    response = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initialize database tables"""
    try:
        Base.metadata.create_all(bind=engine)
        print("Database tables created successfully")
    except SQLAlchemyError as e:
        print(f"Error creating database tables: {e}")
        raise

def get_table_schema(table_name: str) -> List[Dict]:
    """Get table schema from database"""
    try:
        with engine.connect() as conn:
            # Get column information
            result = conn.execute(text(f"""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = :table_name
                ORDER BY ordinal_position
            """), {"table_name": table_name})
            
            columns = []
            for row in result:
                columns.append({
                    "name": row.column_name,
                    "type": row.data_type,
                    "nullable": row.is_nullable == "YES",
                    "default": row.column_default
                })
            
            return {"columns": columns}
    except SQLAlchemyError as e:
        print(f"Error getting schema for table {table_name}: {e}")
        return {"columns": []}

def get_table_sample(table_name: str, limit: int = 10) -> List[Dict]:
    """Get sample data from table"""
    try:
        with engine.connect() as conn:
            result = conn.execute(text(f"SELECT * FROM {table_name} LIMIT {limit}"))
            
            # Get column names - use keys() method for SQLAlchemy 2.0+
            if hasattr(result, 'keys'):
                columns = list(result.keys())
            else:
                # Fallback for older SQLAlchemy versions
                columns = [desc[0] for desc in result.description]
            
            # Convert rows to dictionaries
            rows = []
            for row in result:
                if hasattr(row, '_mapping'):
                    # SQLAlchemy 2.0+ Row objects
                    rows.append(dict(row._mapping))
                else:
                    # Fallback for older versions
                    row_dict = {}
                    for i, value in enumerate(row):
                        row_dict[columns[i]] = value
                    rows.append(row_dict)
            
            return rows
    except SQLAlchemyError as e:
        print(f"Error getting sample data for table {table_name}: {e}")
        return []

def list_tables() -> List[str]:
    """List all user data tables in the database that have data (excluding system and empty tables)"""
    # Use the fallback method directly since it's more reliable
    return _fallback_list_tables()

def _fallback_list_tables() -> List[str]:
    """Fallback method to list tables with data by checking each table individually"""
    try:
        with engine.connect() as conn:
            # Get all user tables first
            result = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_type = 'BASE TABLE'
                AND table_name NOT IN (
                    'ai_cache',
                    'execution_summaries', 
                    'validation_results',
                    'rules'
                )
                ORDER BY table_name
            """))
            
            # Get table names
            all_tables = []
            for row in result:
                if hasattr(row, '_mapping'):
                    all_tables.append(row._mapping['table_name'])
                elif hasattr(row, 'table_name'):
                    all_tables.append(row.table_name)
                else:
                    all_tables.append(row[0] if isinstance(row, (list, tuple)) else str(row))
            
            # Check each table for data
            tables_with_data = []
            for table_name in all_tables:
                try:
                    count_result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                    count = count_result.scalar()
                    if count and count > 0:
                        tables_with_data.append(table_name)
                except:
                    # Skip tables that can't be accessed
                    continue
            
            return tables_with_data
    except SQLAlchemyError as e:
        print(f"Error in fallback list tables: {e}")
        return []

def create_sample_tables():
    """Create sample tables if they don't exist"""
    try:
        with engine.begin() as conn:
            # Check if users table exists
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'users'
                );
            """))
            
            if not result.scalar():
                # Create users table
                conn.execute(text("""
                    CREATE TABLE users (
                        id SERIAL PRIMARY KEY,
                        email VARCHAR(255) NOT NULL,
                        age INTEGER,
                        created_at DATE
                    );
                """))
                
                # Insert sample data
                conn.execute(text("""
                    INSERT INTO users (email, age, created_at) VALUES
                        ('alice@example.com', 30, '2024-06-01'),
                        ('bob@example.com', NULL, '2024-06-02'),
                        ('charlie@bademail', 25, '2024-06-03'),
                        ('dave@example.com', 17, '2024-06-04'),
                        ('eve@example.com', 99, '2024-06-05');
                """))
            
            # Check if products table exists
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'products'
                );
            """))
            
            if not result.scalar():
                # Create products table
                conn.execute(text("""
                    CREATE TABLE products (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(100) NOT NULL,
                        price NUMERIC(10,2),
                        in_stock BOOLEAN DEFAULT true
                    );
                """))
                
                # Insert sample data
                conn.execute(text("""
                    INSERT INTO products (name, price, in_stock) VALUES
                        ('Widget', 10.00, true),
                        ('Gadget', 20.00, false),
                        ('Thingamajig', 15.00, true);
                """))
            
            # Check if orders table exists
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'orders'
                );
            """))
            
            if not result.scalar():
                # Create orders table
                conn.execute(text("""
                    CREATE TABLE orders (
                        id SERIAL PRIMARY KEY,
                        user_id INTEGER REFERENCES users(id),
                        product_id INTEGER REFERENCES products(id),
                        amount NUMERIC(10,2),
                        order_date DATE
                    );
                """))
                
                # Insert sample data
                conn.execute(text("""
                    INSERT INTO orders (user_id, product_id, amount, order_date) VALUES
                        (1, 2, 100.00, '2024-06-01'),
                        (2, 1, 200.00, '2024-06-02'),
                        (3, 3, NULL, '2024-06-03'),
                        (1, 2, 150.00, '2024-06-04'),
                        (5, 1, 300.00, '2024-06-05');
                """))
                
        print("Sample tables created successfully")
    except SQLAlchemyError as e:
        print(f"Error creating sample tables: {e}")
        raise
