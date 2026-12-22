import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from app.services.rag_service import generate_answer
from app.security.authorization import get_current_user
from app.models import User 
from app.schemas import RecommedBooks
from app.services.langchain_agent_service import run_langchain_agent
from app.services.conversation_service import save_message, get_conversation
from app.services.contextual_rewriter import rewrite_contextual_query
from app.services.cache_service import get_cache, save_cache
from app.services.rate_limit_service import check_request_limit


router = APIRouter()

@router.post("/recommend_books")
def recommend_books(
    payload: RecommedBooks,
    current_user:User=Depends(get_current_user)):

    """
    Generate book recommendations and stream the response using SSE.

    Retrieves conversation history and rewrites the user's query
    to incorporate relevant conversational context. Checks Redis
    for a cached response and executes the recommendation agent
    if no cached response is available.

    Streams answer tokens and retrieved book sources to the client.
    Caches the generated answer and sources in Redis and stores
    the conversation messages.

    Args:
        payload (RecommedBooks): Contains the user's query and session ID.
        current_user (User): Authenticated user making the recommendation request.

    Returns:
        StreamingResponse: Server-Sent Events containing answer tokens
            and retrieved book sources.
    """

    check_request_limit(current_user.id)
    
    def stream_response():

        history = get_conversation(current_user.id, payload.session_id)
       
        contextual_query = rewrite_contextual_query(
            payload.query,
            history
        )
        print("ORIGINAL QUERY:", payload.query, flush=True)
        print("CONTEXTUAL QUERY:", contextual_query, flush=True)
        
        save_message(current_user.id, payload.session_id, "user", payload.query)

        result = get_cache(contextual_query, current_user.id)

        if result:
            print("CACHE HIT", flush=True)

            yield f"data: {json.dumps({'type': 'token', 'content': result['answer']})}\n\n"

            yield f"data: {json.dumps({'type': 'sources', 'data': result['sources']})}\n\n"
        else:
            print("CACHE MISS", flush=True)
            complete_answer = ""
            sources = []

            for event in run_langchain_agent(contextual_query):

                if event["type"] == "token":

                    complete_answer += event["content"]

                    yield f"data: {json.dumps(event)}\n\n"

                elif event["type"] == "sources":

                    sources = event["data"]

                    yield f"data: {json.dumps(event)}\n\n"

            
            result = {
                "answer": complete_answer,
                "sources": sources
            }

           
            save_cache(contextual_query, current_user.id, result)

        save_message(
            current_user.id,
            payload.session_id,
            "assistant",
            result["answer"],
            sources=result["sources"]
        )
        

    return StreamingResponse(
        stream_response(),
        media_type= "text/event-stream"
    )



@router.get("/conversations/{session_id}")
def get_conversation_history(
    session_id: str,
    current_user: User = Depends(get_current_user)
):
    """Retrieve conversation history for a specific session.

    Fetches previously stored conversation messages from Redis
    using the authenticated user's ID and the session ID.

    Args:
        session_id (str): Identifier of the conversation session.
        current_user (User): Authenticated user requesting the conversation history.

    Returns:
        dict: Contains the session ID and the conversation messages.
    """
    
    history = get_conversation(current_user.id, session_id)

    return {"session_id": session_id, "messages": history}