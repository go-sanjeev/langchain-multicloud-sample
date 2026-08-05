# =============================================================================
# DISCLAIMER: This is a reference sample application for educational and 
# tutorial purposes only. It is not intended for production use.
# =============================================================================

import os
import logging
import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

# Import LangChain components
from langchain_openai import AzureChatOpenAI
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import tool

# Load .env file
load_dotenv(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../.env')))

# Setup standard formatting for cloud logging endpoints
# Azure Log Analytics natively ingests stdout streams from container instances.
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s in %(name)s: %(message)s'
)
logger = logging.getLogger("azure_agent_runtime")

app = FastAPI(
    title="Azure OpenAI LangChain Agent Runtime",
    description="Sequential multi-agent LangChain service on Azure OpenAI."
)

class QueryRequest(BaseModel):
    input: str

# Define custom agent tools
@tool
def get_current_time() -> str:
    """Returns the current server date and time. Use this when the user asks for the date or time."""
    logger.info("Tool invocation: get_current_time executing.")
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

@tool
def get_platform_info() -> str:
    """Returns information about the underlying server deployment platform."""
    logger.info("Tool invocation: get_platform_info executing.")
    return "This agent is running on Azure OpenAI Agent Runtime."

research_tools = [get_current_time, get_platform_info]

# Initialize LLM
azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
api_key = os.getenv("AZURE_OPENAI_API_KEY")
deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-01")

if not azure_endpoint or not api_key or not deployment_name:
    raise ValueError("Azure OpenAI configuration missing: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, and AZURE_OPENAI_DEPLOYMENT_NAME must be set.")

logger.info(f"Connecting to Azure OpenAI resource at '{azure_endpoint}' using deployment '{deployment_name}'...")
llm = AzureChatOpenAI(
    azure_endpoint=azure_endpoint,
    api_key=api_key,
    azure_deployment=deployment_name,
    api_version=api_version
)

# 1. Setup Agent A: Researcher (Has access to tools)
logger.info("Initializing Agent A (Researcher)...")
researcher_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an Information Researcher. Your job is to gather specific facts, "
        "such as date/time and platform details, using your tools. "
        "Output your findings clearly in raw bullet points."
    ),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad"),
])
researcher_agent = create_tool_calling_agent(llm, research_tools, researcher_prompt)
researcher_executor = AgentExecutor(
    agent=researcher_agent,
    tools=research_tools,
    verbose=True,
    handle_parsing_errors=True
)

# 2. Setup Agent B: Summarizer (No tools)
logger.info("Initializing Agent B (Summarizer)...")
summarizer_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an Executive Summarizer. Your job is to take raw research notes "
        "and rewrite them into a professional, concise executive paragraph. "
        "Do not invent facts; rely only on the researcher notes."
    ),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad"),
])
summarizer_agent = create_tool_calling_agent(llm, [], summarizer_prompt)
summarizer_executor = AgentExecutor(
    agent=summarizer_agent,
    tools=[],
    verbose=True,
    handle_parsing_errors=True
)

# Simple in-memory session history
chat_history = []
logger.info("Agent setup complete. Ready to receive requests.")

@app.post("/query")
def query_agent(request: QueryRequest):
    """Orchestrates sequential execution of Researcher -> Summarizer."""
    logger.info(f"Query request received. Input: '{request.input}'")
    try:
        # Step 1: Run Researcher
        logger.info("Step 1: Running Researcher Agent...")
        research_response = researcher_executor.invoke({
            "input": request.input,
            "chat_history": chat_history
        })
        research_notes = research_response["output"]
        logger.info("Step 1 Complete. Facts collected successfully.")

        # Step 2: Feed Researcher output to Summarizer
        logger.info("Step 2: Running Summarizer Agent...")
        summarizer_input = (
            f"User Topic: {request.input}\n\n"
            f"Raw Researcher Facts:\n{research_notes}"
        )
        
        summary_response = summarizer_executor.invoke({
            "input": summarizer_input,
            "chat_history": chat_history
        })
        final_output = summary_response["output"]
        logger.info("Step 2 Complete. Summarizer finished execution.")
        
        # Save session history
        chat_history.append(("human", request.input))
        chat_history.append(("ai", final_output))
        
        logger.info("Request completed successfully.")
        return {
            "output": final_output
        }
    except Exception as e:
        logger.error(f"Error executing sequential Azure agents: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8002)
