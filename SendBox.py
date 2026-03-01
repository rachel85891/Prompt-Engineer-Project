import subprocess

def run_in_sandbox(command, timeout=5): # אפשר לקצר את ה-timeout כי אין התקנות
    # ניקוי בסיסי של הפקודה
    command = command.strip().strip("'").strip('"')
    
    container_cmd = [
        'docker', 'run', '--rm',
        '--network', 'bridge',
        '--cap-add', 'NET_RAW',
        '--memory', '512m',
        'my-agent-env',  # משתמשים באימג' שבנינו (חייב להתאים לשם ב-build)
        'bash', '-c', f'timeout {timeout}s {command}'
    ]
    
    try:
        result = subprocess.run(container_cmd, capture_output=True, text=True)
        return {
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exit_code": result.returncode
        }
    except Exception as e:
        return {"stdout": "", "stderr": str(e), "exit_code": 255}