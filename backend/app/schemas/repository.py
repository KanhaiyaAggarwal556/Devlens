from pydantic import BaseModel, ConfigDict
from datetime import datetime

class RepositoryRequest(BaseModel):
    repo_url: str

class RepositoryResponse(BaseModel):
    id: int
    repo_url: str
    owner: str 
    name: str
    created_at: datetime
    model_config =ConfigDict(from_attributes=True)