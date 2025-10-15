import requests
import json
import threading
import queue
import datetime
import random
import time
import uuid
from fake_useragent import UserAgent
import sys

# Initialize FakeUserAgent globally
try:
    ua = UserAgent()
except Exception:
    print("Warning: fake_useragent database not found. It will be downloaded on first use.")
    print("If issues persist, try: pip install fake_useragent")
    ua = UserAgent() # Attempt again after warning

class TerminalVeniceChat:
    def __init__(self):
        print("Welcome to Venice AI Chat (Terminal Version)!")
        print("Type 'exit' or 'quit' to end the chat.")

        # --- API Configuration ---
        self.api_url = "https://outerface.venice.ai/api/inference/chat"

        # Base headers - common, but some will be overridden/randomized
        self.base_api_headers = {
            "Host": "outerface.venice.ai",
            "Sec-Ch-Ua-Platform": "\"Windows\"",
            "Accept-Language": "en-US,en;q=0.9",
            "Content-Type": "application/json",
            "X-Venice-Locale": "en",
            "Accept": "*/*",
            "Origin": "https://venice.ai",
            "Sec-Fetch-Site": "same-site",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Dest": "empty",
            "Referer": "https://venice.ai/",
            "Accept-Encoding": "gzip, deflate, br",
            "Priority": "u=1, i"
        }

        self.response_queue = queue.Queue()
        self.chat_history = []
        self.stop_event = threading.Event()

    def run(self):
        # Start a separate thread to process API responses
        threading.Thread(target=self._process_responses, daemon=True).start()

        while not self.stop_event.is_set():
            try:
                user_prompt = input("\nYou: ").strip()
                if user_prompt.lower() in ["exit", "quit"]:
                    self.stop_event.set()
                    print("Exiting chat. Goodbye!")
                    break
                if not user_prompt:
                    continue

                self._display_message(f"You: {user_prompt}", "user")
                self._display_message("AI: ", "ai_start", end_line=False) # Start AI response on same line

                threading.Thread(target=self._call_api_stream, args=(user_prompt,)).start()

                # Wait for the current API call to complete before prompting for next input
                # This ensures clean output in the terminal
                self.response_queue.join() # Wait until all items in the queue have been gotten and processed.

            except EOFError: # Handle Ctrl+D
                self.stop_event.set()
                print("\nExiting chat. Goodbye!")
                break
            except KeyboardInterrupt: # Handle Ctrl+C
                self.stop_event.set()
                print("\nExiting chat. Goodbye!")
                break

    def _display_message(self, message, message_type="info", end_line=True):
        """Helper to print messages with some basic styling."""
        if message_type == "user":
            print(f"\033[94m{message}\033[0m") # Blue
        elif message_type == "ai_start":
            print(f"\033[92m{message}\033[0m", end="") # Green, no newline
            sys.stdout.flush() # Ensure it prints immediately
        elif message_type == "ai_chunk":
            print(f"\033[0m{message}\033[0m", end="") # Default color, no newline
            sys.stdout.flush()
        elif message_type == "error":
            print(f"\033[91m{message}\033[0m") # Red
        else:
            print(message)
        if end_line and message_type != "ai_start" and message_type != "ai_chunk":
            print() # Add a newline if it wasn't suppressed

    def _call_api_stream(self, user_prompt_text):
        current_timestamp = datetime.datetime.now(datetime.timezone.utc).astimezone().isoformat(timespec='milliseconds')
        random_user_agent = ua.random
        random_cookie = f"__client_uat={random.randint(0, 1)}; " \
                        f"__stripe_mid={uuid.uuid4()}; " \
                        f"__stripe_sid={uuid.uuid4()}; " \
                        f"ph_phc_{uuid.uuid4().hex[:30]}=%7B%22distinct_id%22%3A%22{uuid.uuid4()}%22%2C%22%24sesid%22%3A%5B{int(time.time()*1000)}%2C%22%24epp%22%3Atrue%2C%22%24initial_person_info%22%3A%7B%22r%22%3A%22%24direct%22%2C%22u%22%3A%22https%3A%2F%2Fvenice.ai%2Fchat%2FjZHRCrO%22%7D%7D"

        dynamic_headers = self.base_api_headers.copy()
        dynamic_headers["X-Venice-Timestamp"] = current_timestamp
        dynamic_headers["User-Agent"] = random_user_agent
        dynamic_headers["Cookie"] = random_cookie
        dynamic_headers["X-Venice-Version"] = f"interface@{datetime.datetime.now().strftime('%Y%m%d.%H%M%S')}+{uuid.uuid4().hex[:7]}"

        payload = {
            "characterId": "",
            "clientProcessingTime": random.randint(500, 1500),
            "conversationType": "text",
            "includeVeniceSystemPrompt": True,
            "isCharacter": False,
            "modelId": "dolphin-3.0-mistral-24b-1dot1",
            "prompt": [{"content": user_prompt_text, "role": "user"}],
            "reasoning": True,
            "requestId": str(uuid.uuid4()),
            "systemPrompt": "There are currently no saved notes.",
            "temperature": 0.7,
            "topP": 0.9,
            "userId": f"user_anon_{random.randint(10000000000, 99999999999)}",
            "webEnabled": True
        }

        try:
            with requests.post(self.api_url, headers=dynamic_headers, data=json.dumps(payload), stream=True, timeout=60) as response:
                response.raise_for_status()
                full_ai_response = ""
                for line in response.iter_lines():
                    if line:
                        try:
                            decoded_line = line.decode('utf-8')
                            json_data = json.loads(decoded_line)
                            if "content" in json_data:
                                chunk = json_data["content"]
                                self.response_queue.put(chunk)
                                full_ai_response += chunk
                        except json.JSONDecodeError:
                            pass
                self.response_queue.put("\n") # Add a final newline after AI response
                self.chat_history.append({"role": "ai", "content": full_ai_response})

        except requests.exceptions.RequestException as e:
            self.response_queue.put(f"ERROR: {e}\n")
        finally:
            self.response_queue.task_done() # Mark this task as done

    def _process_responses(self):
        """Processes messages from the queue and prints them to the terminal."""
        while not self.stop_event.is_set():
            try:
                message = self.response_queue.get(timeout=0.1) # Short timeout
                if message.startswith("ERROR:"):
                    self._display_message(message, "error")
                else:
                    self._display_message(message, "ai_chunk", end_line=False)
                self.response_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error in response processing thread: {e}")
                self.stop_event.set()


if __name__ == "__main__":
    chat_app = TerminalVeniceChat()
    chat_app.run()
