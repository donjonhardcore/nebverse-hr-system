from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import os
import logging

# Database URL - update with your actual credentials
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@127.0.0.1:5432/postgres"
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Designation(Base):
    __tablename__ = "designation"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    parent = Column(Integer, ForeignKey("designation.id"), nullable=True)
    parent_rel = relationship("Designation", remote_side=[id], backref="children")

Base.metadata.create_all(bind=engine)

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Or restrict to ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DesignationCreate(BaseModel):
    name: str
    parent: Optional[int] = None

@app.post("/designation/")
async def create_designation(designation: DesignationCreate):
    try:
        logging.info(f"Received request: name='{designation.name}' parent={designation.parent}")
        db = SessionLocal()
        
        # Validate parent designation if provided
        if designation.parent is not None:
            parent_designation = db.query(Designation).filter(Designation.id == designation.parent).first()
            if not parent_designation:
                raise HTTPException(status_code=400, detail=f"Parent designation with ID {designation.parent} not found")
        
        db_designation = Designation(
            name=designation.name,
            parent=designation.parent
        )
        db.add(db_designation)
        db.commit()
        db.refresh(db_designation)
        logging.info(f"Designation created: {db_designation.id}")
        return db_designation
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error creating designation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.get("/designation/")
async def get_designations():
    try:
        db = SessionLocal()
        designations = db.query(Designation).all()
        return designations
    except Exception as e:
        logging.error(f"Error fetching designations: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.get("/designation/{designation_id}")
async def get_designation(designation_id: int):
    try:
        db = SessionLocal()
        designation = db.query(Designation).filter(Designation.id == designation_id).first()
        if designation is None:
            raise HTTPException(status_code=404, detail="Designation not found")
        return designation
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error fetching designation {designation_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.put("/designation/{designation_id}")
async def update_designation(designation_id: int, designation: DesignationCreate):
    try:
        logging.info(f"Updating designation {designation_id}: name='{designation.name}' parent={designation.parent}")
        db = SessionLocal()
        
        # Check if designation exists
        db_designation = db.query(Designation).filter(Designation.id == designation_id).first()
        if not db_designation:
            raise HTTPException(status_code=404, detail="Designation not found")
        
        # Validate parent designation if provided
        if designation.parent is not None:
            parent_designation = db.query(Designation).filter(Designation.id == designation.parent).first()
            if not parent_designation:
                raise HTTPException(status_code=400, detail=f"Parent designation with ID {designation.parent} not found")
            # Prevent circular references (can't set parent to itself)
            if designation.parent == designation_id:
                raise HTTPException(status_code=400, detail="Designation cannot be its own parent")
        
        # Update designation
        db_designation.name = designation.name
        db_designation.parent = designation.parent
        
        db.commit()
        db.refresh(db_designation)
        logging.info(f"Designation {designation_id} updated successfully")
        return db_designation
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error updating designation {designation_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.delete("/designation/{designation_id}")
async def delete_designation(designation_id: int):
    try:
        logging.info(f"Deleting designation {designation_id}")
        db = SessionLocal()
        
        # Check if designation exists
        db_designation = db.query(Designation).filter(Designation.id == designation_id).first()
        if not db_designation:
            raise HTTPException(status_code=404, detail="Designation not found")
        
        # Check if this designation has children (designations that have this as parent)
        children = db.query(Designation).filter(Designation.parent == designation_id).all()
        if children:
            child_names = [child.name for child in children]
            raise HTTPException(
                status_code=400, 
                detail=f"Cannot delete designation '{db_designation.name}' because it has child designations: {', '.join(child_names)}"
            )
        
        # Delete the designation
        db.delete(db_designation)
        db.commit()
        
        logging.info(f"Designation {designation_id} deleted successfully")
        return {"message": f"Designation '{db_designation.name}' deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error deleting designation {designation_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()
