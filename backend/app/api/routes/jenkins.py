
import requests

from fastapi import APIRouter, HTTPException

from app.services.jenkins import JenkinsService


router = APIRouter(
    prefix="/api/jenkins",
    tags=["Jenkins"],
)


@router.get("/health")
def jenkins_health():

    jenkins = JenkinsService()

    try:
        return jenkins.check_connection()

    except requests.RequestException:
        raise HTTPException(
            status_code=503,
            detail="Jenkins connection failed",
        )

    finally:
        jenkins.close()

