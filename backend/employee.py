from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, EmailStr
from typing import Optional
from sqlalchemy import create_engine, Column, Integer, String, Boolean, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import os
import logging
import requests

# Database URL - same as other backends
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@127.0.0.1:5432/postgres"
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Employee(Base):
    __tablename__ = "employee"
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, nullable=False, index=True, default=1)  # Multi-tenancy support with default
    employee_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True, index=True)
    user_role = Column(String, nullable=False)
    designation_id = Column(Integer, nullable=True)  # Removed ForeignKey constraint
    department_id = Column(Integer, nullable=True)  # Removed ForeignKey constraint
    reporting_to = Column(Integer, nullable=True)   # Self-referencing for reporting structure
    status = Column(String, default="Active")
    is_active = Column(Boolean, default=True)

# Create tables
Base.metadata.create_all(bind=engine)

# Check if tenant_id column exists, if not add it
def ensure_tenant_id_column():
    try:
        with engine.connect() as conn:
            # Check if tenant_id column exists
            result = conn.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'employee' AND column_name = 'tenant_id'
            """))
            
            if not result.fetchone():
                # Add tenant_id column if it doesn't exist
                conn.execute(text("ALTER TABLE employee ADD COLUMN tenant_id INTEGER NOT NULL DEFAULT 1"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_employee_tenant_id ON employee(tenant_id)"))
                
                # Remove the global unique constraint on email
                try:
                    conn.execute(text("ALTER TABLE employee DROP CONSTRAINT IF EXISTS ix_employee_email"))
                except:
                    pass
                
                # Create a composite unique constraint on email + tenant_id
                conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_employee_email_tenant ON employee(email, tenant_id)"))
                
                conn.commit()
                logging.info("Added tenant_id column and updated email constraints")
            else:
                logging.info("tenant_id column already exists")
                
                # Still need to update email constraints
                try:
                    # Remove the global unique constraint on email if it exists
                    conn.execute(text("ALTER TABLE employee DROP CONSTRAINT IF EXISTS ix_employee_email"))
                except:
                    pass
                
                # Create a composite unique constraint on email + tenant_id
                conn.execute(text("DROP INDEX IF EXISTS ix_employee_email_tenant"))
                conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_employee_email_tenant ON employee(email, tenant_id)"))
                
                conn.commit()
                logging.info("Updated email constraints for multi-tenancy")
                
    except Exception as e:
        logging.error(f"Error ensuring tenant_id column: {e}")

# Ensure tenant_id column exists
ensure_tenant_id_column()

# Pydantic models
class EmployeeCreate(BaseModel):
    tenant_id: int = 1  # Default to 1 for now
    employee_id: str
    name: str
    email: str
    user_role: str
    designation_id: Optional[int] = None
    department_id: Optional[int] = None
    reporting_to: Optional[int] = None
    status: str = "Active"

class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    user_role: Optional[str] = None
    designation_id: Optional[int] = None
    department_id: Optional[int] = None
    reporting_to: Optional[int] = None
    status: Optional[str] = None

class EmployeeResponse(BaseModel):
    id: int
    tenant_id: int
    employee_id: str
    name: str
    email: str
    user_role: str
    designation_id: Optional[int] = None
    department_id: Optional[int] = None
    reporting_to: Optional[int] = None
    status: str
    is_active: bool

    class Config:
        from_attributes = True

# FastAPI app
app = FastAPI(title="Employee Management API")

# CORS middleware
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Helper function to validate foreign keys
def validate_foreign_keys(db, designation_id=None, department_id=None, reporting_to=None, tenant_id=None):
    """Validate that foreign key references exist within the same tenant"""
    if designation_id is not None:
        try:
            # Use container name instead of localhost for Docker networking
            response = requests.get(f"http://nebverse-designation-api:8000/designation/{designation_id}")
            if response.status_code != 200:
                raise HTTPException(status_code=400, detail=f"Designation with ID {designation_id} not found")
            # TODO: Add tenant validation for designation
        except requests.RequestException:
            raise HTTPException(status_code=400, detail=f"Could not validate designation ID {designation_id}")
    
    if department_id is not None:
        try:
            # Use container name instead of localhost for Docker networking
            response = requests.get(f"http://nebverse-department-api:8001/department/{department_id}")
            if response.status_code != 200:
                raise HTTPException(status_code=400, detail=f"Department with ID {department_id} not found")
            # TODO: Add tenant validation for department
        except requests.RequestException:
            raise HTTPException(status_code=400, detail=f"Could not validate department ID {department_id}")
    
    if reporting_to is not None:
        db_employee = db.query(Employee).filter(
            Employee.id == reporting_to,
            Employee.tenant_id == tenant_id  # Ensure same tenant
        ).first()
        if not db_employee:
            raise HTTPException(status_code=400, detail=f"Reporting manager with ID {reporting_to} not found in your organization")
    
    return True

@app.post("/employee/")
async def create_employee(employee: EmployeeCreate):
    try:
        logger.info(f"Creating employee: tenant_id={employee.tenant_id} employee_id='{employee.employee_id}' name='{employee.name}' email='{employee.email}'")
        db = SessionLocal()
        
        # Check if employee_id already exists within the same tenant
        existing_employee = db.query(Employee).filter(
            Employee.employee_id == employee.employee_id,
            Employee.tenant_id == employee.tenant_id
        ).first()
        if existing_employee:
            raise HTTPException(status_code=400, detail=f"Employee ID '{employee.employee_id}' already exists in your organization")
        
        # Check if email already exists within the same tenant
        existing_email = db.query(Employee).filter(
            Employee.email == employee.email,
            Employee.tenant_id == employee.tenant_id
        ).first()
        if existing_email:
            raise HTTPException(status_code=400, detail=f"Email '{employee.email}' already exists in your organization")
        
        # Validate foreign keys
        validate_foreign_keys(db, employee.designation_id, employee.department_id, employee.reporting_to, employee.tenant_id)
        
        db_employee = Employee(
            tenant_id=employee.tenant_id,
            employee_id=employee.employee_id,
            name=employee.name,
            email=employee.email,
            user_role=employee.user_role,
            designation_id=employee.designation_id,
            department_id=employee.department_id,
            reporting_to=employee.reporting_to,
            status=employee.status
        )
        db.add(db_employee)
        db.commit()
        db.refresh(db_employee)
        logger.info(f"Employee created: {db_employee.id}")
        return db_employee
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating employee: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.get("/employee/")
async def get_employees(tenant_id: int = 1):
    try:
        db = SessionLocal()
        employees = db.query(Employee).filter(
            Employee.is_active == True,
            Employee.tenant_id == tenant_id
        ).all()
        return employees
    except Exception as e:
        logger.error(f"Error fetching employees: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.get("/employee/{employee_id}")
async def get_employee(employee_id: int, tenant_id: int = 1):
    try:
        db = SessionLocal()
        employee = db.query(Employee).filter(
            Employee.id == employee_id,
            Employee.tenant_id == tenant_id
        ).first()
        if employee is None:
            raise HTTPException(status_code=404, detail="Employee not found")
        return employee
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching employee {employee_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.put("/employee/{employee_id}")
async def update_employee(employee_id: int, employee: EmployeeUpdate, tenant_id: int = 1):
    try:
        logger.info(f"Updating employee {employee_id} for tenant {tenant_id}")
        db = SessionLocal()
        
        # Check if employee exists within the same tenant
        db_employee = db.query(Employee).filter(
            Employee.id == employee_id,
            Employee.tenant_id == tenant_id
        ).first()
        if not db_employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        # Check if email is being changed and if new email already exists within the same tenant
        if employee.email is not None and employee.email != db_employee.email:
            existing_email = db.query(Employee).filter(
                Employee.email == employee.email,
                Employee.tenant_id == tenant_id
            ).first()
            if existing_email:
                raise HTTPException(status_code=400, detail=f"Email '{employee.email}' already exists in your organization")
        
        # Validate foreign keys
        validate_foreign_keys(
            db, 
            employee.designation_id, 
            employee.department_id, 
            employee.reporting_to,
            tenant_id
        )
        
        # Update employee fields
        if employee.name is not None:
            db_employee.name = employee.name
        if employee.email is not None:
            db_employee.email = employee.email
        if employee.user_role is not None:
            db_employee.user_role = employee.user_role
        if employee.designation_id is not None:
            db_employee.designation_id = employee.designation_id
        if employee.department_id is not None:
            db_employee.department_id = employee.department_id
        if employee.reporting_to is not None:
            # Prevent circular references (can't set reporting_to to itself)
            if employee.reporting_to == employee_id:
                raise HTTPException(status_code=400, detail="Employee cannot report to themselves")
            db_employee.reporting_to = employee.reporting_to
        if employee.status is not None:
            db_employee.status = employee.status
        
        db.commit()
        db.refresh(db_employee)
        logger.info(f"Employee {employee_id} updated successfully")
        return db_employee
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating employee {employee_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.delete("/employee/{employee_id}")
async def delete_employee(employee_id: int, tenant_id: int = 1):
    try:
        logger.info(f"Deleting employee {employee_id} for tenant {tenant_id}")
        db = SessionLocal()
        
        # Check if employee exists within the same tenant
        db_employee = db.query(Employee).filter(
            Employee.id == employee_id,
            Employee.tenant_id == tenant_id
        ).first()
        if not db_employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        # Check if this employee is a reporting manager for other employees within the same tenant
        subordinates = db.query(Employee).filter(
            Employee.reporting_to == employee_id,
            Employee.tenant_id == tenant_id
        ).all()
        if subordinates:
            subordinate_names = [sub.name for sub in subordinates]
            raise HTTPException(
                status_code=400, 
                detail=f"Cannot delete employee '{db_employee.name}' because they are a reporting manager for: {', '.join(subordinate_names)}"
            )
        
        # Soft delete - set is_active to False
        db_employee.is_active = False
        db_employee.status = "Inactive"
        db.commit()
        
        logger.info(f"Employee {employee_id} deleted successfully")
        return {"message": f"Employee '{db_employee.name}' deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting employee {employee_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.get("/employee/{employee_id}/details")
async def get_employee_details(employee_id: int, tenant_id: int = 1):
    """Get employee with expanded designation, department, and manager names"""
    try:
        db = SessionLocal()
        employee = db.query(Employee).filter(
            Employee.id == employee_id,
            Employee.tenant_id == tenant_id
        ).first()
        if employee is None:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        # Get designation name
        designation_name = None
        if employee.designation_id:
            try:
                response = requests.get(f"http://nebverse-designation-api:8000/designation/{employee.designation_id}")
                if response.status_code == 200:
                    designation_data = response.json()
                    designation_name = designation_data.get("name")
            except:
                designation_name = f"ID: {employee.designation_id}"
        
        # Get department name
        department_name = None
        if employee.department_id:
            try:
                response = requests.get(f"http://nebverse-department-api:8001/department/{employee.department_id}")
                if response.status_code == 200:
                    department_data = response.json()
                    department_name = department_data.get("name")
            except:
                department_name = f"ID: {employee.department_id}"
        
        # Get manager name
        manager_name = None
        if employee.reporting_to:
            manager = db.query(Employee).filter(
                Employee.id == employee.reporting_to,
                Employee.tenant_id == tenant_id
            ).first()
            if manager:
                manager_name = manager.name
            else:
                manager_name = f"ID: {employee.reporting_to}"
        
        return {
            "id": employee.id,
            "tenant_id": employee.tenant_id,
            "employee_id": employee.employee_id,
            "name": employee.name,
            "email": employee.email,
            "user_role": employee.user_role,
            "designation_id": employee.designation_id,
            "designation_name": designation_name,
            "department_id": employee.department_id,
            "department_name": department_name,
            "reporting_to": employee.reporting_to,
            "manager_name": manager_name,
            "status": employee.status,
            "is_active": employee.is_active
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching employee details {employee_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
