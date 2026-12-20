from fastapi import FastAPI, HTTPException, status, Depends, Response
from app.schemas.repository import RepositoryRequest, RepositoryResponse
from app.services.repository_service import save_repository
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.clients.github_client import GitHubClient
from app.clients.github_exceptions import (
    GitHubRepositoryNotFoundError,
    GitHubRateLimitError,
    GitHubTimeoutError,
    GitHubError,
)

app = FastAPI(title = "Devlens API")

@app.get("/")
def read_root():
    return {"Hello": "Devlens"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.post("/repository", status_code = status.HTTP_201_CREATED, 
        responses={
        200: {"description": "Existing repository returned", "model": RepositoryResponse}
}, response_model = RepositoryResponse)
def create_repository(repo_request: RepositoryRequest, response: Response, db:Session = Depends(get_db)):
    try:
        with GitHubClient() as github:
            repository, created = save_repository(repo_request.repo_url, db, github)
        if created:
            response.status_code = status.HTTP_201_CREATED
        else:
            response.status_code = status.HTTP_200_OK
        return repository
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except GitHubRepositoryNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        ) from e
    except GitHubRateLimitError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        ) from e
    except GitHubTimeoutError as e:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(e)
        ) from e
    except GitHubError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e)
        ) from e