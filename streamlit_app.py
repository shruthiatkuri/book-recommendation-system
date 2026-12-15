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


st.title("Book Recommendation system")
st.caption(
    "Ask questions about books in knowledge base "
    "and get answers from AI Agent"
)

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

    question=st.text_input(
        "Enter your question",
        placeholder="Ask something ....."
    )

    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())

    session_id = st.session_state.session_id
    

    API_URL= os.getenv(
        "API_URL",
        "http://127.0.0.1:8000")

    def stream_answer(question: str, session_id:str, token: str):
        """
        Send a question to the FastAPI endpoint and stream its response.

        Sends the question as a JSON payload using an HTTP POST request.
        Reads the Server-Sent Events (SSE) response line by line, parses
        each data event from JSON into a Python dictionary, and yields
        the event to the caller as soon as it is received.

        Args:
            question (str): The user's question to send to the API.

        Yields:
            dict: A parsed SSE event containing response data, such as
                generated tokens, source metadata, or completion status.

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

                    
# Handle the user's question and display the streamed AI response.
# When the user clicks the Ask button and enters a non-empty question,
# this block:
# 1. Initializes placeholders for the generated answer and source metadata.
# 2. Calls the FastAPI backend through stream_answer().
# 3. Processes incoming SSE events based on their event type.
# 4. Displays generated tokens incrementally in the Streamlit interface.
# 5. Collects source metadata and displays it after generation.
# 6. Handles connection, timeout, HTTP, and request errors.

    if st.button("Ask") and question.strip():
        st.subheader("Answer")

        answer=""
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