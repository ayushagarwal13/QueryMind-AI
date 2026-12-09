from fastapi import APIRouter

from pydantic import BaseModel

from app.config import settings

from app.rag import embedding_service


router = APIRouter(
    prefix="/api/v1",
    tags=["System Configuration"]
)


# =========================================
# CONFIGURATION RESPONSE SCHEMA
# =========================================

class ConfigurationResponse(BaseModel):

    llm_provider: str

    llm_model: str

    embedding_model: str


# =========================================
# CONFIGURATION ENDPOINT
# =========================================

@router.get(
    "/configuration",
    response_model=ConfigurationResponse
)
def get_configuration() -> ConfigurationResponse:

    return ConfigurationResponse(

        llm_provider="NVIDIA",

        llm_model=settings.NVIDIA_MODEL,

        embedding_model=embedding_service.MODEL_NAME

    )
