from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from typing import List, Optional
import os
import shutil
from datetime import datetime

app = FastAPI(
    title="Mini Resume Management API",
    description="REST API for resume upload, storage, and filtering - TensorLogic.ai Assignment",
    version="1.0.0"
)

SQLALCHEMY_DATABASE_URL = "sqlite:///./candidates.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, 
    connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database
class CandidateDB(Base):
    __tablename__ = "candidates"
    
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, index=True)
    dob = Column(String)
    contact_number = Column(String)
    contact_address = Column(String)
    education_qualification = Column(String)
    graduation_year = Column(Integer)
    years_of_experience = Column(Float)
    skill_set = Column(String)
    resume_filename = Column(String)
    created_at = Column(String, default=lambda: datetime.now().isoformat())

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/candidates/")
async def create_candidate(
    full_name: str = Form(..., description="Full name of candidate"),
    dob: str = Form(..., description="Date of birth (YYYY-MM-DD)"),
    contact_number: str = Form(..., description="Phone number"),
    contact_address: str = Form(..., description="Address"),
    education_qualification: str = Form(..., description="Highest education"),
    graduation_year: str = Form(..., description="Year of graduation"),
    years_of_experience: str = Form(..., description="Years of experience"),
    skill_set: str = Form(..., description="Skills (comma-separated)"),
    resume: UploadFile = File(..., description="Resume PDF/DOC/DOCX")
):
    
    os.makedirs("uploads", exist_ok=True)
    
    if not resume.filename.lower().endswith(('.pdf', '.doc', '.docx')):
        raise HTTPException(status_code=400, detail="Only PDF, DOC, DOCX allowed")
    
    resume_path = f"uploads/{resume.filename}"
    with open(resume_path, "wb") as buffer:
        shutil.copyfileobj(resume.file, buffer)
    
    db = SessionLocal()
    candidate = CandidateDB(
        full_name=full_name,
        dob=dob,
        contact_number=contact_number,
        contact_address=contact_address,
        education_qualification=education_qualification,
        graduation_year=int(graduation_year),
        years_of_experience=float(years_of_experience),
        skill_set=skill_set,
        resume_filename=resume.filename
    )
    
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    db.close()
    
    return {
        "id": candidate.id,
        "full_name": candidate.full_name,
        "message": "Resume uploaded and candidate created successfully!",
        "resume_filename": candidate.resume_filename
    }

@app.get("/candidates/", response_model=List[dict])
async def list_candidates(
    skill: Optional[str] = Query(None, description="Filter by skill"),
    experience: Optional[float] = Query(None, description="Minimum experience"),
    graduation_year: Optional[int] = Query(None, description="Graduation year")
):
    db = SessionLocal()
    query = db.query(CandidateDB)
    
    if skill:
        query = query.filter(CandidateDB.skill_set.contains(skill))
    if experience:
        query = query.filter(CandidateDB.years_of_experience >= experience)
    if graduation_year:
        query = query.filter(CandidateDB.graduation_year == graduation_year)
    
    candidates = query.all()
    db.close()
    return [
        {
            "id": c.id,
            "full_name": c.full_name,
            "education_qualification": c.education_qualification,
            "graduation_year": c.graduation_year,
            "years_of_experience": c.years_of_experience,
            "skill_set": c.skill_set,
            "resume_filename": c.resume_filename
        }
        for c in candidates
    ]

@app.get("/candidates/{candidate_id}")
async def get_candidate(candidate_id: int):
    db = SessionLocal()
    candidate = db.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
    db.close()
    
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    return candidate

@app.delete("/candidates/{candidate_id}")
async def delete_candidate(candidate_id: int):
    db = SessionLocal()
    candidate = db.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
    
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    if candidate.resume_filename and os.path.exists(f"uploads/{candidate.resume_filename}"):
        os.remove(f"uploads/{candidate.resume_filename}")
    
    db.delete(candidate)
    db.commit()
    db.close()
    
    return {"message": "Candidate and resume deleted successfully"}

@app.get("/")
async def root():
    return {"message": "Mini Resume Management API - TensorLogic.ai Assignment"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
