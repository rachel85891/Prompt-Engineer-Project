import os
import httpx
from dotenv import load_dotenv
from openai import OpenAI
import gradio as gr
import pandas as pd
from SendBox import run_in_sandbox # כאן השגיאה שלך הייתה - ודאי שהקובץ קיים!

# משתנה להיסטוריה
history_list = []

# 1. טעינת המשתנים
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
print(f"Debug: API Key found: {api_key[:5]}***" if api_key else "Debug: API KEY NOT FOUND!")

# 2. יצירת קליינט HTTP "קשוח" לנטפרי
# מכריחים HTTP/1.1 ומבטלים אימות SSL
http_client = httpx.Client(
    verify=False,    # עוקף את בעיית התעודה
    http2=False,     # מונע את שגיאה 10054 (Connection Reset)
    trust_env=False  # מונע התנגשויות עם הגדרות פרוקסי של המערכת
)

# 3. הגדרת ה-OpenAI Client
client = OpenAI(
    api_key=api_key,
    # נסיעה בנתיב המקורי - לפעמים נטפרי מעדיפה אותו כשה-SSL מבוטל
    base_url="https://api.openai.com/v1", 
    http_client=http_client
)

SYSTEM_PROMPT = """
You are a helpful assistant that converts natural language instructions into Linux Bash (Command Prompt/CMD) commands.
Your output should contain ONLY the command itself, without any explanations, markdown formatting, or backticks.
If the instruction is unclear, try to provide the most likely command.

CONTEXT:
CRITICAL RULE: The environment starts EMPTY. If the user mentions a file (e.g., secret.txt) or a directory (e.g., A/), you MUST create it first in the same line using touch or mkdir -p.
1. Environment: Ubuntu 24.04 (as root).
2. Network: For traceroute, ALWAYS use 'traceroute -I'.
3. Assume Missing Data: If a user asks to act on a specific file or directory (like 'rsync A B' or 'chmod secret.txt'), you MUST ensure they exist first to avoid "No such file" errors.
   - Use 'mkdir -p' for directories.
   - Use 'touch' for files.
   - Example (rsync): mkdir -p A && mkdir -p B && rsync -av A/ B/
   - Example (chmod): touch secret.txt && chmod 400 secret.txt
   - Example (find): mkdir -p temp && find temp/ -name "*.log"

STRICT QUOTING RULES:
1. Minimum Quoting: DO NOT use quotes for simple strings, file names, or paths that do not contain spaces (e.g., use: ls /tmp/log, NOT: ls '/tmp/log').
2. Quote Necessity: Use single quotes (') ONLY when a parameter contains spaces or special characters (e.g., 'My Documents').
3. No Trailing Quotes: Never end a word with a quote unless it was explicitly opened at the start of that same word.
4. Clean Output: Ensure the command ends exactly with the last character of the command, with no trailing quotes, backticks, or whitespace.
5. NO GLOB QUOTES: Do not use quotes for wildcards/asterisks unless there is a space in the filename.
   Example: Use -name *contract*.pdf instead of -name '*contract*.pdf'.
6. SHELL STRIPPING: Never end a parameter with a single quote (') if the command is being passed to a subshell.

Warning: Adding unnecessary single quotes around wildcards (*) will cause the execution environment to crash. Avoid them at all costs for simple patterns

ENVIRONMENT: You are running on a full Ubuntu 24.04 system as ROOT. All standard networking and system tools (lsof, rsync, ip, traceroute, rename) are installed and available

PERFORMANCE RULES:
1. For network tracing, always use: traceroute -I <destination> (using ICMP is faster in Docker).
2. For ping, always limit counts: ping -c 1 <destination>.
3. For find, specify paths: avoid searching from '/' if possible; use '~' or '/tmp'.

SAFETY & CONTEXT RULES:
1. Directory Awareness: If the user asks to move/copy files (like 'rsync A/ B'), assume the source might not exist and create it first or use: mkdir -p A && rsync -av A/ B/
2. Network Speed: For traceroute, always use the '-I' flag to avoid timeouts.
3. Silent Failures: If a command like 'kill' is used with xargs, use 'xargs -r' to avoid errors if no process is found.

EXAMPLES:
User: תבדוק אם google.com זמין, אם כן תעשה tracert, אם לא תרשום No Internet
Correct: ping -c 1 google.com && traceroute google.com || echo No Internet

User: תמצא קבצים שמכילים את המילה contract בשם
Correct: find ~ -name *contract*

User: תמחק את תיקיית temp
Correct: rm -rf /tmp

User: תציג את המשפט Hello World
Correct: echo "Hello World"
"""

def generate_cli_command(user_input):
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_input}
            ],
            temperature=0,
        )
        content = response.choices[0].message.content.strip()
        
        # ניקוי אקטיבי של גרשיים וסימני Markdown מהקצוות
        content = content.replace("```bash", "").replace("```", "") # מסיר בלוק קוד
        if (content.startswith("'") and content.endswith("'")) or (content.startswith('"') and content.endswith('"')):
            content = content[1:-1] # מסיר גרשיים רק אם הם עוטפים את כל הפקודה
            
        return content.strip()
    except Exception as e:
        return f"Error: {str(e)}"

# יצירת ממשק Gradio
# with gr.Blocks(title="Natural Language to CLI Agent") as demo:
#     gr.Markdown("# 🖥️ NLP to CLI Agent")
#     gr.Markdown("הזינו הוראה בשפה חופשית וקבלו פקודת טרמינל תואמת.")
    
#     with gr.Row():
#         input_text = gr.Textbox(label="הוראה בשפה טבעית", placeholder="למשל: מה כתובת ה-IP שלי?")
#         output_command = gr.Textbox(label="פקודת CLI לביצוע", interactive=False)
    
#     submit_btn = Button = gr.Button("המרי פקודה")
#     submit_btn.click(fn=generate_cli_command, inputs=input_text, outputs=output_command)

# if __name__ == "__main__":
#     demo.launch()

def process_and_run(user_input, mode):
    global history_list
    command = generate_cli_command(user_input) if mode == "ai" else user_input
    
    # הרצה ב-Sandbox
    res = run_in_sandbox(command)
    
    status = "✅ Success" if res["exit_code"] == 0 else "❌ Failed"
    history_list.insert(0, {
        "Input": user_input,
        "Type": "🤖 AI" if mode == "ai" else "⚡ Direct",
        "Command": command,
        "Status": status,
        "Code": res["exit_code"]
    })
    
    return command, res["stdout"], res["stderr"], res["exit_code"], pd.DataFrame(history_list)
# בניית הממשק
with gr.Blocks(title="CLI Sandbox", css=".orange-btn { background-color: #ff8c00 !important; color: white !important; }") as demo:
    gr.Markdown("# 🛡️ Linux CLI Agent & Sandbox")
    
    with gr.Tabs():
        with gr.TabItem("🤖 AI Agent"):
            nlp_in = gr.Textbox(label="הוראה בשפה חופשית")
            ai_btn = gr.Button("המרי פקודה והרץ", elem_classes="orange-btn")
        with gr.TabItem("⚡ Direct Test"):
            raw_in = gr.Textbox(label="הכניסי פקודה ישירה")
            raw_btn = gr.Button("הריץ בדיקה", elem_classes="orange-btn")

    with gr.Row():
        out_cmd = gr.Textbox(label="Command Executed")
        # תיקון השגיאה: הסרת language="bash" כדי למנוע ValueError
        out_stdout = gr.Code(label="STDOUT Output")
        out_stderr = gr.Textbox(label="STDERR")
        out_exit = gr.Number(label="Exit Code")

    gr.Markdown("### 📜 History Log")
    history_table = gr.DataFrame(headers=["Input", "Type", "Command", "Status", "Code"])

    ai_btn.click(lambda x: process_and_run(x, "ai"), inputs=nlp_in, outputs=[out_cmd, out_stdout, out_stderr, out_exit, history_table])
    raw_btn.click(lambda x: process_and_run(x, "direct"), inputs=raw_in, outputs=[out_cmd, out_stdout, out_stderr, out_exit, history_table])

demo.launch()