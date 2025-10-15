import requests
import json
import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import queue
import datetime
import random
import time
import uuid # For generating unique IDs
from fake_useragent import UserAgent # For generating realistic User-Agent strings
import subprocess
import platform

def release_and_renew_ip():
    """
    Releases and renews the IP address on a Windows system using ipconfig commands.
    This function requires administrator privileges to run successfully.
    """
    if platform.system() != "Windows":
        print("This function is designed for Windows operating systems only.")
        return

    print("Attempting to release and renew IP address...")

    try:
        # Release the IP address
        print("Releasing IP address...")
        release_command = ["ipconfig", "/release"]
        release_process = subprocess.run(
            release_command,
            capture_output=True,
            text=True,
            check=True,  # Raises an error for non-zero exit codes
            shell=False # Prefer shell=False for security and direct execution
        )
        print("Release command output:\n", release_process.stdout)
        if release_process.stderr:
            print("Release command errors:\n", release_process.stderr)

        # Renew the IP address
        print("\nRenewing IP address...")
        renew_command = ["ipconfig", "/renew"]
        renew_process = subprocess.run(
            renew_command,
            capture_output=True,
            text=True,
            check=True,
            shell=False
        )
        print("Renew command output:\n", renew_process.stdout)
        if renew_process.stderr:
            print("Renew command errors:\n", renew_process.stderr)

        print("\nIP address release and renewal process completed.")

    except subprocess.CalledProcessError as e:
        print(f"\nError executing command: {e}")
        print(f"Command: {e.cmd}")
        print(f"Stderr: {e.stderr}")
        print("Please ensure you are running the script with administrator privileges.")
    except FileNotFoundError:
        print("\nError: 'ipconfig' command not found. This is highly unusual on Windows.")
    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}")

# --- How to run this function ---
if __name__ == "__main__":
    # IMPORTANT: You MUST run your Python script/terminal as an administrator
    # for these commands to work.

    # Example of how to run the function:
    # 1. Save the code above as a .py file (e.g., ip_changer.py).
    # 2. Right-click on your Python IDE (like VS Code, PyCharm) or your
    #    terminal/command prompt icon.
    # 3. Select "Run as administrator."
    # 4. Navigate to the directory where you saved the file.
    # 5. Run the script: python ip_changer.py

    print("--- Starting IP Release/Renew Function ---")
    release_and_renew_ip()
    print("--- Finished IP Release/Renew Function ---")

# Initialize FakeUserAgent globally if you want to use it
# You might need to run this once to download the database:
# try:
#     ua = UserAgent()
# except Exception:
#     print("Warning: fake_useragent database not found. It will be downloaded on first use.")
#     print("If issues persist, try: pip install fake_useragent")
ua = UserAgent()

class VeniceChatApp:
    def __init__(self, master):
        self.master = master
        master.title("Venice AI Chat")
        master.geometry("600x700")

        # --- UI Elements ---
        self.output_label = tk.Label(master, text="AI Response:", font=("Arial", 12, "bold"))
        self.output_label.pack(pady=(10, 5))

        self.chat_history = scrolledtext.ScrolledText(master, wrap=tk.WORD, state='disabled', font=("Arial", 10), bg="#f0f0f0", fg="#333333")
        self.chat_history.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

        self.input_label = tk.Label(master, text="Your Prompt:", font=("Arial", 12, "bold"))
        self.input_label.pack(pady=(10, 5))

        self.user_input = scrolledtext.ScrolledText(master, height=4, wrap=tk.WORD, font=("Arial", 10))
        self.user_input.pack(padx=10, pady=5, fill=tk.X)
        self.user_input.bind("<Return>", self.send_message_event) # Bind Enter key

        self.send_button = tk.Button(master, text="Send", command=self.send_message, font=("Arial", 12), bg="#4CAF50", fg="white")
        self.send_button.pack(pady=10)

        # --- API Configuration ---
        self.api_url = "https://outerface.venice.ai/api/inference/chat"

        # Base headers - common, but some will be overridden/randomized
        self.base_api_headers = {
            "Host": "outerface.venice.ai",
            # "Cookie": This will be randomized or omitted if not critical
            "Sec-Ch-Ua-Platform": "\"Windows\"", # Keeping constant for simplicity or can be randomized
            "Accept-Language": "en-US,en;q=0.9",
            # "User-Agent": Will be randomized by fake_useragent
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

        # Queue for thread-safe UI updates
        self.response_queue = queue.Queue()
        self.master.after(100, self.process_queue) # Start checking the queue

    def send_message_event(self, event):
        if event.state & 0x1:
            return
        self.send_message()
        return "break"

    def send_message(self):
        user_prompt = self.user_input.get("1.0", tk.END).strip()
        if not user_prompt:
            return

        self.append_to_chat(f"You: {user_prompt}\n", "user")
        self.user_input.delete("1.0", tk.END)

        self.append_to_chat("AI: ", "ai_start")

        self.user_input.config(state='disabled')
        self.send_button.config(state='disabled')

        threading.Thread(target=self._call_api_stream, args=(user_prompt,)).start()

    def _call_api_stream(self, user_prompt_text):
        # --- Dynamically generate header and payload values ---
        current_timestamp = datetime.datetime.now(datetime.timezone.utc).astimezone().isoformat(timespec='milliseconds')

        # Generate a new random User-Agent for each request
        random_user_agent = ua.random

        # Generate a new Cookie string for each request
        # This is a simplified approach, a real browser manages more complex cookies.
        # If the API requires specific session cookies, this might need refinement.
        random_cookie = f"__client_uat={random.randint(0, 1)}; " \
                        f"__stripe_mid={uuid.uuid4()}; " \
                        f"__stripe_sid={uuid.uuid4()}; " \
                        f"ph_phc_{uuid.uuid4().hex[:30]}=%7B%22distinct_id%22%3A%22{uuid.uuid4()}%22%2C%22%24sesid%22%3A%5B{int(time.time()*1000)}%2C%22{uuid.uuid4()}%22%2C{int(time.time()*1000)-10000}%5D%2C%22%24epp%22%3Atrue%2C%22%24initial_person_info%22%3A%7B%22r%22%3A%22%24direct%22%2C%22u%22%3A%22https%3A%2F%2Fvenice.ai%2Fchat%2FjZHRCrO%22%7D%7D"


        # Construct dynamic headers
        dynamic_headers = self.base_api_headers.copy()
        dynamic_headers["X-Venice-Timestamp"] = current_timestamp
        dynamic_headers["User-Agent"] = random_user_agent
        dynamic_headers["Cookie"] = random_cookie # Add randomized cookie
        dynamic_headers["X-Venice-Version"] = f"interface@{datetime.datetime.now().strftime('%Y%m%d.%H%M%S')}+{uuid.uuid4().hex[:7]}"


        # Construct dynamic payload
        payload = {
            "characterId": "",
            "clientProcessingTime": random.randint(500, 1500), # Randomize client processing time
            "conversationType": "text",
            "includeVeniceSystemPrompt": True,
            "isCharacter": False,
            "modelId": "dolphin-3.0-mistral-24b-1dot1",
            "prompt": [{"content": user_prompt_text, "role": "user"}],
            "reasoning": True,
            "requestId": str(uuid.uuid4()), # Use UUID for a truly unique request ID
            "systemPrompt": "There are currently no saved notes.",
            "temperature": 0.7,
            "topP": 0.9,
            "userId": f"user_anon_{random.randint(10000000000, 99999999999)}", # Random 11-digit anon ID
            "webEnabled": True
        }

        try:
            with requests.post(self.api_url, headers=dynamic_headers, data=json.dumps(payload), stream=True, timeout=60) as response:
                response.raise_for_status()

                # Optional: Print dynamic headers and payload for debugging
                # print("--- Dynamic Headers for this request ---")
                # for header, value in dynamic_headers.items():
                #     print(f"{header}: {value}")
                # print("\n--- Dynamic Payload for this request ---")
                # print(json.dumps(payload, indent=2))
                # print("--------------------------------------\n")

                for line in response.iter_lines():
                    if line:
                        try:
                            decoded_line = line.decode('utf-8')
                            json_data = json.loads(decoded_line)
                            if "content" in json_data:
                                self.response_queue.put(json_data["content"])
                        except json.JSONDecodeError:
                            pass
            self.response_queue.put("STREAM_END_SIGNAL")
        except requests.exceptions.RequestException as e:
            self.response_queue.put(f"ERROR: {e}")
        finally:
            self.response_queue.put("API_CALL_COMPLETED")


    def process_queue(self):
        try:
            while True:
                message = self.response_queue.get_nowait()
                if message == "STREAM_END_SIGNAL":
                    continue
                elif message == "API_CALL_COMPLETED":
                    self.user_input.config(state='normal')
                    self.send_button.config(state='normal')
                    self.user_input.focus_set()
                    break
                elif message.startswith("ERROR:"):
                    self.append_to_chat(f"\n{message}\n", "error")
                    self.user_input.config(state='normal')
                    self.send_button.config(state='normal')
                    self.user_input.focus_set()
                    break
                else:
                    self.append_to_chat(message, "ai_chunk")
        except queue.Empty:
            pass
        finally:
            self.master.after(100, self.process_queue)

    def append_to_chat(self, message, tag=None):
        self.chat_history.config(state='normal')
        self.chat_history.insert(tk.END, message, tag)
        self.chat_history.see(tk.END)
        self.chat_history.config(state='disabled')

if __name__ == "__main__":
    root = tk.Tk()
    app = VeniceChatApp(root)

    app.chat_history.tag_config("user", foreground="#007bff", font=("Arial", 10, "bold"))
    app.chat_history.tag_config("ai_start", foreground="#28a745", font=("Arial", 10, "bold"))
    app.chat_history.tag_config("ai_chunk", foreground="#343a40")
    app.chat_history.tag_config("error", foreground="red", font=("Arial", 10, "bold"))

    root.mainloop()