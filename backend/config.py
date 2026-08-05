import os
import logging
from dotenv import load_dotenv

load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agent_backend")

class Config:
    # Deployment Platform selection: "google-cloud", "aws", "azure"
    DEPLOYMENT_PLATFORM = os.getenv("DEPLOYMENT_PLATFORM", "google-cloud").lower()

    # Google Cloud Settings (Gemini Agent Platform - Vertex AI Reasoning Engine REST Endpoint)
    GOOGLE_PROJECT_ID = os.getenv("GOOGLE_PROJECT_ID")
    GOOGLE_LOCATION = os.getenv("GOOGLE_LOCATION", "us-central1")
    GOOGLE_REASONING_ENGINE_ID = os.getenv("GOOGLE_REASONING_ENGINE_ID")

    # AWS Settings (Bedrock Agent Runtime Endpoint)
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    AWS_BEDROCK_AGENT_ID = os.getenv("AWS_BEDROCK_AGENT_ID")
    AWS_BEDROCK_AGENT_ALIAS_ID = os.getenv("AWS_BEDROCK_AGENT_ALIAS_ID")

    # Azure Settings (Azure OpenAI completions API Endpoint)
    AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
    AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
    AZURE_OPENAI_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
    AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-01")

    @classmethod
    def validate(cls):
        logger.info(f"Validating backend client configuration for platform: {cls.DEPLOYMENT_PLATFORM}")
        if cls.DEPLOYMENT_PLATFORM == "google-cloud":
            if not cls.GOOGLE_PROJECT_ID or not cls.GOOGLE_REASONING_ENGINE_ID:
                raise ValueError("google-cloud platform deployment requires GOOGLE_PROJECT_ID and GOOGLE_REASONING_ENGINE_ID.")
        elif cls.DEPLOYMENT_PLATFORM == "aws":
            if not cls.AWS_BEDROCK_AGENT_ID or not cls.AWS_BEDROCK_AGENT_ALIAS_ID:
                raise ValueError("aws platform deployment requires AWS_BEDROCK_AGENT_ID and AWS_BEDROCK_AGENT_ALIAS_ID.")
        elif cls.DEPLOYMENT_PLATFORM == "azure":
            if not cls.AZURE_OPENAI_ENDPOINT or not cls.AZURE_OPENAI_API_KEY or not cls.AZURE_OPENAI_DEPLOYMENT_NAME:
                raise ValueError("azure platform deployment requires AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, and AZURE_OPENAI_DEPLOYMENT_NAME.")
        else:
            raise ValueError(f"Unsupported DEPLOYMENT_PLATFORM: {cls.DEPLOYMENT_PLATFORM}. Supported: google-cloud, aws, azure")
