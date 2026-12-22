import os
import json
import uuid
import streamlit as st
import requests


API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")


st.set_page_config(
    page_title="Book Recommendation",
    layout="wide"
)

st.markdown("""
<style>
/* Move the entire user message, including its avatar, to the right */
[data-testid="stChatMessage"]:has(.user-marker) {
    flex-direction: row-reverse !important;
    width: fit-content !important;
    max-width: 75% !important;
    margin-left: auto !important;
    margin-right: 0 !important;
}

/* Keep assistant messages on the left */
[data-testid="stChatMessage"]:has(.assistant-marker) {
    width: 100% !important;
    margin-left: 0 !important;
    margin-right: auto !important;
}

/* Align user text to the right */
[data-testid="stChatMessage"]:has(.user-marker) [data-testid="stChatMessageContent"] {
    text-align: right;
}

.user-marker,
.assistant-marker {
    display: none !important;
}
</style>
""", unsafe_allow_html=True)

st.title("Book Recommendation system")
st.caption(
    "Ask questions about books in knowledge base "
    "and get answers from AI Agent"
)


def stream_answer(question: str, session_id:str, token: str):
    """
    Send a question to the FastAPI endpoint and stream its response.

    Sends the question and session ID as a JSON payload using an HTTP POST
    request with bearer token authentication. Reads the Server-Sent Events
    (SSE) response line by line, parses each data event from JSON into a
    Python dictionary, and yields events as soon as they are received.

    Args:
        question (str): The user's question to send to the API.
        session_id (str): Identifier of the conversation session.
        token (str): Bearer authentication token for accessing the API.

    Yields:
        dict: A parsed SSE event containing response data, such as
            generated tokens or retrieved book sources.

    Raises:
        requests.exceptions.HTTPError: If the API returns an unsuccessful
            HTTP status code.
        requests.exceptions.Timeout: If the connection or response
            exceeds the configured timeout.
        requests.exceptions.RequestException: If an HTTP request error
            occurs.
        json.JSONDecodeError: If an SSE data payload contains invalid JSON.
    """

    payload = {"query": question,
            "session_id": session_id}

    headers = {
        "Authorization": f"Bearer {token}"
    }


    with requests.post(
        f"{API_URL}/recommend_books",
        json=payload,
        headers=headers,
        stream=True,
        timeout=(5, 120)
    ) as response:

        response.raise_for_status()
        response.encoding = "utf-8"

        for line in response.iter_lines(decode_unicode=True):
            if line and line.startswith("data:"):
                event_data = line[len("data:"):].strip()
                event = json.loads(event_data)
                yield event


def get_chat_history(session_id: str, token: str):
    """Retrieve conversation history from the FastAPI endpoint.

    Sends an HTTP GET request with bearer token authentication
    to retrieve previously stored messages for a specific session.

    Args:
        session_id (str): Identifier of the conversation session.
        token (str): Bearer authentication token for accessing the API.

    Returns:
        list: A list of conversation messages retrieved from the API.

    Raises:
        requests.exceptions.HTTPError: If the API returns an unsuccessful
            HTTP status code.
        requests.exceptions.RequestException: If an HTTP request error
            occurs.
        KeyError: If the response does not contain the expected
            "messages" key.
        ValueError: If the response contains invalid JSON.
    """

    headers = {"Authorization": f"Bearer {token}"}

    response = requests.get(
        f"{API_URL}/conversations/{session_id}",
        headers=headers
    )

    response.raise_for_status()

    return response.json()["messages"]
                    

def display_chat_message(role, content):
    """Display a chat message in the Streamlit chat interface.

    Renders a message using Streamlit's chat message component
    and applies a role-specific CSS marker for styling.

    Args:
        role (str): Role of the message sender, either "user" or "assistant".
        content (str): Text content of the chat message.
    """

    marker = "user-marker" if role == "user" else "assistant-marker"

    with st.chat_message(role):
        st.markdown(
            f'<span class="{marker}"></span>',
            unsafe_allow_html=True
        )
        st.markdown(content)

if "access_token" not in st.session_state:
    st.session_state.access_token = None

if not st.session_state.access_token:

    st.subheader("Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):

        response = requests.post(
            f"{API_URL}/token",
            data={
                "username": username,
                "password": password
            }
        )

        if response.status_code == 200:
            token_data = response.json()

            st.session_state.access_token = token_data["access_token"]

            st.success("Login successful!")
            st.rerun()

        else:
            st.error("Invalid username or password")
    
else:

    question = st.chat_input("Ask something...")

    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())

    session_id = st.session_state.session_id
    messages = get_chat_history(
        session_id,
        st.session_state.access_token
    )

    for message in messages:
        display_chat_message(
            message["role"],
            message["content"]
        )

        if message["role"] == "assistant":

            sources = message.get("sources", [])


            if sources:
                st.subheader("Recommended Books")

                for s in sources:
                    with st.container(border=True):
                        st.markdown(f"### {s['title']}")
                        st.caption(f"Author: {s['author']}")
                        st.caption(f"Book ID: {s['book_id']}")

                        description = s["description"]

                        st.write(
                            description[:150] + "..."
                            if len(description) > 250
                            else description
                        )

                        if len(description) > 150:
                            with st.expander("Read full description"):
                                st.write(description)

# Handle the user's question and display the streamed AI response.

# When the user submits a non-empty question, this block:
# 1. Displays the user's question in the chat interface.
# 2. Initializes placeholders for the generated answer and source metadata.
# 3. Sends the question to the FastAPI backend through stream_answer().
# 4. Processes incoming SSE events based on their event type.
# 5. Displays generated answer tokens incrementally in the Streamlit interface.
# 6. Collects retrieved book sources and displays them after generation.
# 7. Handles connection, timeout, HTTP, and request-related errors.

    if question:
        display_chat_message("user", question)

        with st.chat_message("assistant"):
            answer = ""
            sources=[]

            try:
                with st.spinner("Generating answer..."):
                    
                    answer_placeholder= st.empty()
                    
                    for event in stream_answer(question,
                                            session_id,
                                            st.session_state.access_token):
                        
                        event_type = event.get("type")

                        if event_type == "token":
                            answer += event.get("content","")
                            answer_placeholder.markdown(
                                answer + "▌"
                            )

                        elif event_type == "sources":
                            sources= event.get("data",[])

                    
                        elif event_type == "error":
                            st.error(event.get("content","Unknown error"))
                            break
                
                    answer_placeholder.markdown(answer)
                    
                    if sources:
                        st.subheader("Recommended Books")

                        for s in sources:
                            with st.container(border=True):
                                st.markdown(f"### {s['title']}")
                                st.caption(f"Author: {s['author']}")
                                st.caption(f"Book ID: {s['book_id']}")
                                
                                description = s["description"]

                                st.write(description[:150] + "..." if len(description) > 250 else description)

                                if len(description) > 150:
                                    with st.expander("Read full description"):
                                        st.write(description)
                                        
            except requests.exceptions.ConnectionError:
                st.error(
                    "Cannot connect to FastAPI."
                    "Please check whether the backend is running."
                )

            except requests.exceptions.Timeout:
                st.error("The request timed out.")

            except requests.exceptions.HTTPError as e:
                st.error(f"FastaAPI returned an HTTP error:{e}")

            except requests.exceptions.RequestException as e:
                st.error(f"Request failed:{e}")