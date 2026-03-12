from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, HttpUrl
import urllib.parse
from core.config import settings
from core.github_client import github_api
from core.logger import logger

router = APIRouter()

class RepoRegistrationRequest(BaseModel):
    repo_url: HttpUrl

@router.post("/api/register-repo")
async def register_repository(request: RepoRegistrationRequest):
    """
    Registers the backend's webhook onto the user's provided public GitHub repository.
    """
    # 1. Parse 'https://github.com/username/repo' into 'username/repo'
    url_str = str(request.repo_url)
    parsed = urllib.parse.urlparse(url_str)
    
    if parsed.netloc != "github.com":
        raise HTTPException(status_code=400, detail="Invalid URL. Must be a github.com repository.")
        
    path_parts = parsed.path.strip("/").split("/")
    if len(path_parts) < 2:
        raise HTTPException(status_code=400, detail="Invalid GitHub URL format. Expected github.com/user/repo")
        
    repo_name = f"{path_parts[0]}/{path_parts[1]}"
    
    if path_parts[1].endswith(".git"):
        repo_name = repo_name[:-4]

    logger.info(f"Attempting to register webhook for repository: {repo_name}")

    if not settings.GITHUB_TOKEN:
        logger.error("GITHUB_TOKEN missing in backend configuration")
        raise HTTPException(status_code=500, detail="Backend configuration error (Missing GitHub Token).")

    # 2. Build the exact webhook callback URL using our PUBLIC address
    webhook_target_url = f"{settings.BACKEND_PUBLIC_URL.rstrip('/')}/api/webhook"

    # 3. Use GitHub API to register the hook
    success = github_api.create_webhook(repo_name, webhook_target_url, settings.WEBHOOK_SECRET)

    if success:
        return {
            "status": "success", 
            "repo": repo_name, 
            "message": f"Successfully connected to {repo_name}! AI will now review all new PRs."
        }
    else:
        # We don't want to leak exactly why it failed to the frontend in all cases, 
        # but 404/403 are usually permission issues
        raise HTTPException(
            status_code=400, 
            detail=f"Failed to connect to {repo_name}. Ensure your GitHub Token has 'repo' admin rights."
        )
