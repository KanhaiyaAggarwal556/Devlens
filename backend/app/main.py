from fastapi import FastAPI, HTTPException, status
from app.schemas.repository import RepositoryRequest
from app.services.repository_service import process_repository
app = FastAPI(title = "Devlens API")

@app.get("/")
def read_root():
    return {"Hello": "Devlens"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.post("/repository", status_code=201)
def create_repository(repo_request: RepositoryRequest):
    try:
        processed = process_repository(repo_request.repo_url)
        return processed
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )