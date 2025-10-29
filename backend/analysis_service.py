import os
import google.generativeai as genai
# We are now importing ASYNC functions
from joern_manager import create_cpg, run_cpg_query 
import logging
import asyncio
import json
import zipfile

# --- Logging ---
logger = logging.getLogger(__name__)

# --- LLM Configuration ---
try:
    GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")
    if not GOOGLE_API_KEY:
        raise ValueError("ERROR: GOOGLE_API_KEY environment variable not set.")
    genai.configure(api_key=GOOGLE_API_KEY)
    llm = genai.GenerativeModel('gemini-2.5-flash-preview-09-2025')
except Exception as e:
    logger.error(f"Failed to configure LLM: {e}")
    llm = None

# --- Analysis Functions ---

def run_full_analysis(zip_path: str):
    """
    Main orchestration function:
    1. Unzips the file.
    2. Creates a CPG (asynchronously).
    3. Runs queries to get data (asynchronously).
    4. Uses LLM to generate diagrams.
    """
    if not llm:
        raise Exception("LLM is not configured. Check API key.")
    
    project_name = os.path.basename(zip_path).replace(".zip", "")
    # This is the path *inside the container*
    code_path = f"/app/uploads/{project_name}"
    
    # --- 1. Unzip File ---
    logger.info(f"Unzipping file {zip_path} to {code_path}")
    try:
        # Unzipping is sync, so we run it in a thread to not block the server
        await asyncio.to_thread(zipfile.ZipFile(zip_path, 'r').extractall, code_path)
    except Exception as e:
        logger.error(f"Failed to unzip file: {e}")
        raise Exception(f"Failed to unzip file: {e}")
    
    logger.info(f"Creating CPG for project: {project_name} from path: {code_path}")
    
    # --- 2. Create CPG (asynchronously) ---
    try:
        # This is the FIX: No more 'to_thread', just await the async function
        await create_cpg(code_path, project_name)
        logger.info(f"CPG creation complete for {project_name}.")
    except Exception as e:
        logger.error(f"CPG creation failed: {e}")
        raise Exception(f"Failed to create CPG: {e}")

    # --- 3. Run Queries (asynchronously) ---
    logger.info("Extracting data for diagrams...")
    try:
        # Get all function/method names
        functions_query = "cpg.method.name.l"
        # This is the FIX: No more 'to_thread'
        functions_data = await run_cpg_query(functions_query)
        
        # Get all function calls
        calls_query = "cpg.call.map(c => (c.method.fullName, c.method.filename, c.name)).l"
        # This is the FIX: No more 'to_thread'
        calls_data = await run_cpg_query(calls_query)

        # Create a simple representation of data
        stub_dfd_data = f"Functions: {functions_data}\nCalls: {calls_data}"
        stub_uid_data = "Page(Login) -> Action(Click) -> Endpoint(POST /login)" # TODO: Query this
        
        stub_metadata = {
            "entrypoints": ["/app/main.py", "/app/routes/auth.js"], # TODO: Query this
            "call_chains": calls_data.get('stdout', []),
            "insights": "Analysis complete."
        }
    except Exception as e:
        logger.error(f"CPG query failed: {e}")
        # Use stub data if queries fail
        stub_dfd_data = "Source(UserInput) -> Service(AuthService) -> Sink(Database)"
        stub_uid_data = "Page(Login) -> Action(Click) -> Endpoint(POST /login)"
        stub_metadata = {"error": "Failed to query CPG", "details": str(e)}

    # --- 4. Use LLM to Generate Diagrams ---
    logger.info("Generating diagrams with LLM...")
    try:
        # --- Generate DFD ---
        dfd_prompt = f"""
        Based on the following raw code analysis data: {stub_dfd_data},
        generate a Level 1 Data Flow Diagram (DFD) in Mermaid.js format.
        Nodes should be Functions, components, or services.
        Edges should represent data flow or function calls.
        Node Annotations: Include function name and a simple description.
        
        Example of a good Mermaid DFD:
        graph TD
            A[UserInput] --> B(ValidationService);
            B --> C{{Database}};
        
        Now, generate the diagram for the provided data. Only output the Mermaid code.
        """
        response = await llm.generate_content_async(dfd_prompt)
        dfd_mermaid = response.text.strip().replace("```mermaid", "").replace("```", "")
        
        # --- Generate UID ---
        uid_prompt = f"""
        Based on the following user interaction flow: {stub_uid_data},
        generate a User Interaction Diagram (UID) in Mermaid.js format.
        Nodes should be UI pages or components.
        Edges should be user actions (clicks, submits).
        Linkages should connect UI to backend processing.
        
        Example of a good Mermaid UID:
        graph TD
            PageA[Login Screen] -- Click Submit --> PageB(Processing...);
            PageB --> PageC[Dashboard];
        
        Now, generate the diagram for the provided data. Only output the Mermaid code.
        """
        response = await llm.generate_content_async(uid_prompt)
        uid_mermaid = response.text.strip().replace("```mermaid", "").replace("```", "")

    except Exception as e:
        logger.error(f"LLM generation failed: {e}")
        
        # Sanitize the error message to safely display in Mermaid
        safe_error = str(e).replace('"', "'").replace('\n', ' ').replace('\\', '/')

        # Use safe multi-line f-strings
        dfd_mermaid = f"""
        graph TD
            A[Error: LLM Failed]
            B[Check API Key or Server Status]
            A --> B
            C[Error Details]
            C --- D["{safe_error}"]
        """
        uid_mermaid = f"""
        graph TD
            A[Error: LLM Failed]
            B[Check API Key or Server Status]
            A --> B
            C[Error Details]
            C --- D["{safe_error}"]
        """

    # --- 5. Format Output ---
    return {
        "dfd_mermaid": dfd_mermaid,
        "uid_mermaid": uid_mermaid,
        "metadata": stub_metadata
    }

async def run_search_query(query: str):
    """
    Runs a specific query against the CPG.
    """
    if not llm:
        raise Exception("LLM is not configured. Check API key.")
        
    # --- 1. LLM translates natural language to a CPG query ---
    cpg_query_prompt = f"""
    You are a code analysis expert. A user wants to query a Code Property Graph (CPG).
    The user's natural language query is: "{query}"
    
    Translate this into a CPG query using the Joern query language (which is Scala-based).
    Common queries:
    - All functions: cpg.method.l
    - All function calls: cpg.call.l
    - Find a function named 'foo': cpg.method.name("foo").l
    - Find calls to 'foo': cpg.call.name("foo").l
    - Find all inputs: cpg.call.name(".*input.*|.*read.*").l
    
    Based on the user's query, generate the SINGLE best CPG query string.
    If the query is "Find all functions", you would respond with: cpg.method.l
    If the query is "Find the function 'main'", you would respond with: cpg.method.name("main").l
    
    Respond ONLY with the query string.
    Now, generate the query for: "{query}"
    """
    
    response = await llm.generate_content_async(cpg_query_prompt)
    generated_cpg_query = response.text.strip().replace("`", "")
    
    # --- 2. Run the CPG query (asynchronously) ---
    logger.info(f"Running generated CPG query: {generated_cpg_query}")
    
    try:
        # This is the FIX: No more 'to_thread'
        query_result = await run_cpg_query(generated_cpg_query)
    except Exception as e:
        logger.error(f"CPG query failed in thread: {e}")
        query_result = {"error": str(e), "query": generated_cpg_query}
    
    # --- 3. Format for user ---
    return json.dumps(query_result, indent=2)

