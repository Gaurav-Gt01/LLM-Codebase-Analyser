import time
import logging
from cpgqls_client import CPGQLSClient
import asyncio

# Set up logger
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Joern server address *inside* the docker network
JOERN_HOST = "joern" 
JOERN_PORT = 8080

def get_joern_client():
    """
    Creates and returns a CPGQLSClient.
    """
    return CPGQLSClient(JOERN_HOST, JOERN_PORT)

def wait_for_joern(timeout=120):
    """
    Asynchronously waits for the Joern server to be ready.
    This will be awaited directly by the FastAPI startup event.
    """
    logger.info(f"Attempting to connect to Joern server at {JOERN_HOST}:{JOERN_PORT}...")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            client = get_joern_client()
            # This is the FIX:
            # We call the ASYNC version of execute and await it.
            result = await client.execute("val a = 1")
            
            # If the query succeeds, Joern is ready
            logger.info("Joern server is up and running.")
            return True
            
        except Exception as e:
            # This will catch connection refused, etc.
            logger.info(f"Joern not ready yet, retrying... (Error: {e})")
            await asyncio.sleep(5) # Use async sleep
    
    # If we exit the loop, it's a timeout
    logger.error(f"Failed to connect to Joern server after {timeout} seconds.")
    raise Exception(f"Joern server is not reachable after {timeout} seconds.")

def create_cpg(code_path: str, project_name: str):
    """
    Tells Joern to create a CPG asynchronously.
    """
    logger.info(f"Creating CPG for {project_name} at {code_path}...")
    client = get_joern_client()
    
    query = f'importCode(inputPath="{code_path}", projectName="{project_name}")'
    
    try:
        # Await the async execute method
        result = await client.execute_async(query)
        logger.info(f"CPG creation for {project_name} result: {result}")
        return result
    except Exception as e:
        logger.error(f"Failed to create CPG for {project_name}: {e}")
        raise

def run_cpg_query(query: str):
    """
    Runs a CPG query asynchronously.
    """
    logger.info(f"Running CPG query: {query}")
    client = get_joern_client()
    try:
        # Await the async execute method
        result = await client.execute(query)
        return result
    except Exception as e:
        logger.error(f"Failed to run CPG query '{query}': {e}")
        raise

