import os
import gspread

from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool
from crewai_tools import SerperDevTool

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

load_dotenv()

# Initialize LLM
llm = LLM(model="gpt-4o-mini")


# 1. Build RAG
def build_vector_db():

    loader = PyPDFLoader("data/customer_support.pdf")

    docs = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=150
    )

    chunks = splitter.split_documents(docs)

    print("PDF pages loaded:", len(docs))
    print("Chunks created:", len(chunks))

    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small"
    )

    vector_db = FAISS.from_documents(chunks, embeddings)

    return vector_db


vector_db = build_vector_db()


# 2. Create custom RAG tool
@tool("Customer Support Knowledge Base")
def customer_support_rag_tool(query: str) -> str:
    """Search the customer support PDF for relevant information."""

    results = vector_db.similarity_search(query, k=4)

    context = "\n\n".join([
        doc.page_content for doc in results
    ])

    return context


# 3. Initialize web search tool
web_search_tool = SerperDevTool()


# 4. Connect to Google Sheets
def connect_google_sheet():

    gc = gspread.oauth(
        credentials_filename="credentials.json",
        authorized_user_filename="authorized_user.json",
        scopes=[
            "https://www.googleapis.com/auth/spreadsheets"
        ]
    )

    spreadsheet = gc.open_by_key(os.getenv("GOOGLE_SHEET_ID"))

    worksheet = spreadsheet.worksheet("Support Logs")

    return worksheet


# 5. Create custom Google Sheets logging tool
@tool("Google Sheets Logging Tool")
def google_sheets_logging_tool(query: str) -> str:
    """Log the customer query and exact responses from both tasks."""

    rag_response = rag_task.output.raw
    web_response = web_search_task.output.raw

    worksheet = connect_google_sheet()

    worksheet.append_row(
        [query, rag_response, web_response],
        value_input_option="RAW"
    )

    return "Responses successfully logged in Google Sheets."


# 6. Create RAG Agent
rag_agent = Agent(
    role="RAG Customer Support Agent",
    goal="Answer customer queries using the PDF knowledge base.",
    backstory=(
        "You are a helpful customer support agent. "
        "Answer only using the information retrieved from the PDF. "
        "If sufficient information is unavailable, clearly say so. "
        "Do not invent information."
    ),
    tools=[customer_support_rag_tool],
    llm=llm,
    verbose=False,
    allow_delegation=False
)


# 7. Create Web Search Agent
web_search_agent = Agent(
    role="Web Search Customer Support Agent",
    goal="Answer customer queries using public web search results.",
    backstory=(
        "You are an experienced web researcher. "
        "Search the internet using the original customer query. "
        "Provide accurate customer support answers based on search results. "
        "Include relevant source links."
    ),
    tools=[web_search_tool],
    llm=llm,
    verbose=False,
    allow_delegation=False
)


# 8. Create Logging Agent
logging_agent = Agent(
    role="Customer Support Logging Agent",
    goal="Record the customer query and both agent responses in Google Sheets.",
    backstory=(
        "You are responsible for maintaining customer support records. "
        "Use the logging tool to save the original customer query "
        "and both agent responses without modifying them. "
        "Confirm successful logging only when the tool succeeds."
    ),
    tools=[google_sheets_logging_tool],
    llm=llm,
    verbose=False,
    allow_delegation=False
)


# 9. Create RAG Task
rag_task = Task(
    description="""
    Customer query: {query}

    Use the custom RAG tool to retrieve relevant information
    from the customer support PDF.

    Generate a clear and concise answer based only on
    the retrieved information.

    If sufficient information is unavailable, clearly say so.
    """,
    expected_output="A concise customer support answer based on the PDF.",
    agent=rag_agent
)


# 10. Create Web Search Task
web_search_task = Task(
    description="""
    Customer query: {query}

    Use the web search tool to search the original query.

    Answer strictly using the public web search results.
    Do not use information from the RAG Agent.

    Do not use documentation for other products as evidence
    for Sabre-specific instructions.

    If reliable product-specific information is unavailable,
    clearly state that no verified public information was found.

    Include relevant source links.
    """,
    expected_output="An independently generated web-based answer with source links.",
    agent=web_search_agent,
    context=[]
)


# 11. Create Logging Task
logging_task = Task(
    description="""
    Customer query: {query}

    Call the Google Sheets Logging Tool exactly once
    using the original customer query.

    The tool automatically retrieves and saves the
    exact RAG and web search task responses.

    Return only the logging confirmation message.
    """,
    expected_output="A single sentence confirming the logging status.",
    agent=logging_agent,
    context=[rag_task, web_search_task]
)


# 12. Create Crew
crew = Crew(
    agents=[
        rag_agent,
        web_search_agent,
        logging_agent
    ],
    tasks=[
        rag_task,
        web_search_task,
        logging_task
    ],
    process=Process.sequential,
    verbose=False,
    cache=False
)


# 13. Execute the multi-agent workflow
if __name__ == "__main__":

    query = input("\nCustomer Query: ")

    result = crew.kickoff(
        inputs={"query": query}
    )

    print("\n" + "=" * 60)
    print("CUSTOMER SUPPORT - FINAL RESPONSES")
    print("=" * 60)

    print("\nRAG Agent Response:\n")
    print(result.tasks_output[0].raw)

    print("\nWeb Search Agent Response:\n")
    print(result.tasks_output[1].raw)

    print("\nLogging Agent Status:\n")
    print(result.tasks_output[2].raw)