# =============================================================================
# DISCLAIMER: This is a reference sample application for educational and 
# tutorial purposes only. It is not intended for production use.
# =============================================================================

import logging

# We create a standard logger instance. Once the GCP logging client attaches,
# standard logger.info/logger.warning calls will route to Google Cloud Logging automatically.
logger = logging.getLogger("gcp_agent_runtime")

class GoogleCloudAgent:
    """
    TUTORIAL CODE: Google Cloud Gemini Agent Platform Agent Runtime.
    Conforms to Vertex AI Reasoning Engine specification with Cloud Logging integration.

    BEST PRACTICE:
    All LangChain and Vertex AI imports are placed inside the set_up() method. 
    Because this class is serialized using cloudpickle on deployment and de-serialized 
    in GCP, importing modules inside set_up() avoids PicklingErrors and ensures the 
    serialized binary payload is kept minimal.
    """
    def __init__(self, project: str, location: str, model_name: str):
        self.project = project
        self.location = location
        self.model_name = model_name

    def set_up(self):
        """
        Executed inside the Google Cloud Agent Runtime container upon initialization.
        Configures GCP Logging and LangChain executors.
        """
        import vertexai
        from langchain_google_vertexai import ChatVertexAI
        from langchain.agents import AgentExecutor, create_tool_calling_agent
        from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
        from langchain_core.tools import tool
        import datetime

        # ---------------------------------------------------------------------
        # NATIVE GOOGLE CLOUD LOGGING SETUP
        # ---------------------------------------------------------------------
        try:
            import google.cloud.logging
            # Setup logging client to route standard Python logs to Google Cloud Logging
            client = google.cloud.logging.Client(project=self.project)
            client.setup_logging()
            logger.info("Successfully initialized Google Cloud logging handler inside Agent Runtime.")
        except Exception as e:
            # Fallback to standard stream logs if client credentials are not found (e.g. during local tests)
            logging.basicConfig(level=logging.INFO)
            logger.warning(f"Could not connect to GCP Logging service. Defaulting to standard console logging. Error: {e}")

        # ---------------------------------------------------------------------
        # CUSTOM AGENT TOOLS
        # ---------------------------------------------------------------------
        @tool
        def get_current_time() -> str:
            """Returns the current server date and time. Use this when the user asks for the date or time."""
            logger.info("Tool invocation: get_current_time executing.")
            return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        @tool
        def get_platform_info() -> str:
            """Returns information about the underlying server deployment platform."""
            logger.info("Tool invocation: get_platform_info executing.")
            return f"This agent is running on Google Cloud Gemini Agent Platform Agent Runtime (Reasoning Engine)."

        research_tools = [get_current_time, get_platform_info]

        logger.info(f"Initializing Vertex AI SDK for project '{self.project}' in region '{self.location}'")
        vertexai.init(project=self.project, location=self.location)
        
        # Instantiate LLM
        llm = ChatVertexAI(
            project=self.project,
            location=self.location,
            model_name=self.model_name
        )

        # 1. Setup Agent A: Researcher
        logger.info("Setting up Agent A (Researcher)...")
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
        self.researcher_executor = AgentExecutor(
            agent=researcher_agent,
            tools=research_tools,
            verbose=True,
            handle_parsing_errors=True
        )

        # 2. Setup Agent B: Summarizer
        logger.info("Setting up Agent B (Summarizer)...")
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
        self.summarizer_executor = AgentExecutor(
            agent=summarizer_agent,
            tools=[],
            verbose=True,
            handle_parsing_errors=True
        )
        
        self.chat_history = []
        logger.info("Agent setup complete.")

    def query(self, input: str) -> dict:
        """
        Main query entrypoint invoked via the GCP Agent Runtime.
        """
        logger.info(f"Received query request. Input text: '{input}'")
        
        # Step 1: Run Researcher Agent to get facts
        logger.info("Running Step 1: Researcher Agent Executor starting.")
        research_response = self.researcher_executor.invoke({
            "input": input,
            "chat_history": self.chat_history
        })
        research_notes = research_response["output"]
        logger.info("Step 1 Complete. Researcher gathered facts successfully.")

        # Step 2: Feed output of Researcher Agent into Summarizer Agent
        logger.info("Running Step 2: Summarizer Agent Executor starting.")
        summarizer_input = (
            f"User Topic: {input}\n\n"
            f"Raw Researcher Facts:\n{research_notes}"
        )
        
        summary_response = self.summarizer_executor.invoke({
            "input": summarizer_input,
            "chat_history": self.chat_history
        })
        final_output = summary_response["output"]
        logger.info("Step 2 Complete. Summarizer finished execution.")
        
        # Save session history
        self.chat_history.append(("human", input))
        self.chat_history.append(("ai", final_output))
        
        logger.info("Query query transaction successfully logged in session chat history.")
        return {
            "output": final_output
        }
