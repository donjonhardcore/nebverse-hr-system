from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import os
import logging

# Database URL - same as designation backend
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@127.0.0.1:5432/postgres"
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Department(Base):
    __tablename__ = "department"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    parent = Column(Integer, ForeignKey("department.id"), nullable=True)

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic models
class DepartmentCreate(BaseModel):
    name: str
    parent: Optional[int] = None

class DepartmentResponse(BaseModel):
    id: int
    name: str
    parent: Optional[int] = None

    class Config:
        from_attributes = True

# FastAPI app
app = FastAPI(title="Department Management API")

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

@app.post("/department/")
async def create_department(department: DepartmentCreate):
    try:
        logger.info(f"Creating department: name='{department.name}' parent={department.parent}")
        db = SessionLocal()
        
        # Validate parent department if provided
        if department.parent is not None:
            parent_dept = db.query(Department).filter(Department.id == department.parent).first()
            if not parent_dept:
                raise HTTPException(status_code=400, detail=f"Parent department with ID {department.parent} not found")
        
        db_department = Department(
            name=department.name,
            parent=department.parent
        )
        db.add(db_department)
        db.commit()
        db.refresh(db_department)
        logger.info(f"Department created: {db_department.id}")
        return db_department
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating department: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.get("/department/")
async def get_departments():
    try:
        db = SessionLocal()
        departments = db.query(Department).all()
        return departments
    except Exception as e:
        logger.error(f"Error fetching departments: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.get("/department/{department_id}")
async def get_department(department_id: int):
    try:
        db = SessionLocal()
        department = db.query(Department).filter(Department.id == department_id).first()
        if department is None:
            raise HTTPException(status_code=404, detail="Department not found")
        return department
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching department {department_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.put("/department/{department_id}")
async def update_department(department_id: int, department: DepartmentCreate):
    try:
        logger.info(f"Updating department {department_id}: name='{department.name}' parent={department.parent}")
        db = SessionLocal()
        
        # Check if department exists
        db_department = db.query(Department).filter(Department.id == department_id).first()
        if not db_department:
            raise HTTPException(status_code=404, detail="Department not found")
        
        # Validate parent department if provided
        if department.parent is not None:
            parent_dept = db.query(Department).filter(Department.id == department.parent).first()
            if not parent_dept:
                raise HTTPException(status_code=400, detail=f"Parent department with ID {department.parent} not found")
            # Prevent circular references (can't set parent to itself)
            if department.parent == department_id:
                raise HTTPException(status_code=400, detail="Department cannot be its own parent")
        
        # Update department
        db_department.name = department.name
        db_department.parent = department.parent
        
        db.commit()
        db.refresh(db_department)
        logger.info(f"Department {department_id} updated successfully")
        return db_department
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating department {department_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.delete("/department/{department_id}")
async def delete_department(department_id: int):
    try:
        logger.info(f"Deleting department {department_id}")
        db = SessionLocal()
        
        # Check if department exists
        db_department = db.query(Department).filter(Department.id == department_id).first()
        if not db_department:
            raise HTTPException(status_code=404, detail="Department not found")
        
        # Check if this department has children (departments that have this as parent)
        children = db.query(Department).filter(Department.parent == department_id).all()
        if children:
            child_names = [child.name for child in children]
            raise HTTPException(
                status_code=400, 
                detail=f"Cannot delete department '{db_department.name}' because it has child departments: {', '.join(child_names)}"
            )
        
        # Delete the department
        db.delete(db_department)
        db.commit()
        
        logger.info(f"Department {department_id} deleted successfully")
        return {"message": f"Department '{db_department.name}' deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting department {department_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
