import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from core.config import settings
from core.logger import logger

class GitHubClient:
    """GitHub API client with retry logic and request timeouts."""
    
    TIMEOUT = 30  # seconds

    def __init__(self):
        self.session = requests.Session()

        # Retry on transient failures and rate limits
        retry_strategy = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("https://", adapter)

        self.session.headers.update({
            "Accept": "application/vnd.github.v3+json",
            "Authorization": f"Bearer {settings.GITHUB_TOKEN}" if settings.GITHUB_TOKEN else ""
        })

    def get_pr_files(self, repo_name: str, pr_number: int) -> list:
        url = f"https://api.github.com/repos/{repo_name}/pulls/{pr_number}/files"
        try:
            res = self.session.get(url, timeout=self.TIMEOUT)
            if res.status_code == 200:
                return res.json()
            logger.error(f"Error fetching PR files: HTTP {res.status_code} — {res.text[:200]}")
        except requests.RequestException as e:
            logger.error(f"Network error fetching PR files: {e}")
        return []

    def get_pr_details(self, repo_name: str, pr_number: int) -> dict:
        url = f"{self.base_url}/repos/{repo_name}/pulls/{pr_number}"
        try:
            resp = requests.get(url, headers=self.headers, timeout=10)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            logger.error(f"Failed to fetch PR details: {e}")
            return {}

    def fetch_raw_code(self, raw_url: str) -> str:
        if not raw_url:
            return ""
        try:
            resp = requests.get(raw_url, timeout=10)
            resp.raise_for_status()
            return resp.text
        except requests.RequestException as e:
            logger.error(f"Failed to fetch raw code: {e}")
            return ""

    def get_file_content(self, repo_name: str, file_path: str, ref: str) -> dict:
        """
        Fetch file details (including content and SHA) via GitHub API.
        Required for updating a file.
        """
        url = f"{self.base_url}/repos/{repo_name}/contents/{file_path}?ref={ref}"
        try:
            resp = requests.get(url, headers=self.headers, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            # Content is base64 encoded
            decoded_content = base64.b64decode(data['content']).decode('utf-8')
            return {"sha": data["sha"], "content": decoded_content}
        except requests.RequestException as e:
            logger.error(f"Failed to get file content for {file_path} on {ref}: {e}")
            return None

    def update_file(self, repo_name: str, file_path: str, new_content: str, commit_message: str, file_sha: str, branch: str) -> bool:
        """
        Push a commit directly to the branch modifying the specified file.
        """
        url = f"{self.base_url}/repos/{repo_name}/contents/{file_path}"
        encoded_content = base64.b64encode(new_content.encode('utf-8')).decode('utf-8')
        
        payload = {
            "message": commit_message,
            "content": encoded_content,
            "sha": file_sha,
            "branch": branch
        }
        
        try:
            resp = requests.put(url, headers=self.headers, json=payload, timeout=10)
            resp.raise_for_status()
            logger.info(f"Successfully pushed commit to {file_path} on branch {branch}")
            return True
        except requests.RequestException as e:
            logger.error(f"Failed to update file {file_path}: {e}")
            return False

    def post_comment(self, repo_name: str, pr_number: int, body: str):
        url = f"https://api.github.com/repos/{repo_name}/issues/{pr_number}/comments"
        try:
            res = self.session.post(url, json={"body": body}, timeout=self.TIMEOUT)
            if res.status_code == 201:
                logger.info(f"Review posted to PR #{pr_number}")
            else:
                logger.error(f"Failed to post comment: HTTP {res.status_code} — {res.text[:200]}")
        except requests.RequestException as e:
            logger.error(f"Network error posting comment: {e}")

    def set_status_check(self, repo_name: str, sha: str, state: str, description: str):
        url = f"https://api.github.com/repos/{repo_name}/statuses/{sha}"
        payload = {
            "state": state,
            "description": description[:140],
            "context": "XAI PR Gatekeeper"
        }
        try:
            res = self.session.post(url, json=payload, timeout=self.TIMEOUT)
            if res.status_code == 201:
                logger.info(f"Status check '{state}' set for commit {sha[:7]}")
            else:
                logger.warning(f"Status check response: HTTP {res.status_code}")
        except requests.RequestException as e:
            logger.error(f"Network error setting status check: {e}")

    def create_webhook(self, repo_name: str, webhook_url: str, secret: str) -> bool:
        """Create or update a webhook on a target repository"""
        url = f"https://api.github.com/repos/{repo_name}/hooks"
        
        payload = {
            "name": "web",
            "active": True,
            "events": ["pull_request"],
            "config": {
                "url": webhook_url,
                "content_type": "json",
                "insecure_ssl": "0",
                "secret": secret
            }
        }
        
        try:
            res = self.session.post(url, json=payload, timeout=self.TIMEOUT)
            if res.status_code == 201:
                logger.info(f"✅ Successfully created webhook on {repo_name} pointing to {webhook_url}")
                return True
            else:
                # If it already exists (422), that's often fine, but we'll log it
                logger.error(f"Failed to create webhook on {repo_name}: HTTP {res.status_code} - {res.text[:200]}")
                return False
        except requests.RequestException as e:
            logger.error(f"Network error creating webhook: {e}")
            return False

github_api = GitHubClient()