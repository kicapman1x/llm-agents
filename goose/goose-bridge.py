from flask import Flask, request, jsonify
import json
import requests
import subprocess
import os

CHAT_ID = os.environ.get("CHAT_ID")
BOT_TOKEN = os.environ.get("BOT_TOKEN")
GOOSE_BIN = "/root/.local/bin/goose"

app = Flask(__name__)

def run_goose(prompt):
    cmd = [
        GOOSE_BIN,
        "run",
        "-q",
        "-n", "debug",
        "--output-format", "json",
        "-t", prompt
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(f"Goose failed: {result.stderr}")

    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as e:
        print("Goose output was not valid JSON:")
        print(result.stdout)
        raise e

def extract_text(response):
    messages = response.get("messages", [])

    assistant_msgs = [m for m in messages if m.get("role") == "assistant"]

    if not assistant_msgs:
        return "No assistant response found."

    last_msg = assistant_msgs[-1]

    output = ""

    for item in last_msg.get("content", []):
        if item.get("type") == "text":
            output += item.get("text", "")

    return output.strip()

def send_to_telegram(message):
    print(message)
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }

    response = requests.post(url, json=payload)

    print("Status code:", response.status_code)
    print("Response:", response.text)

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()

    alerts = data.get("alerts", [])
    firing_alerts = [a for a in alerts if a.get("status") == "firing"]

    if firing_alerts:
        prompt = "Grafana has received the following alerts. Please investigate them. Do your best to determine the root cause and let us know your findings: "
        prompt = prompt + " alertname: " + str(data["alerts"][0]["labels"]["alertname"]) + " deployment_name: " + str(data["alerts"][0]["labels"]["deployment_name"]) + " namespace: "  + str(data["alerts"][0]["labels"]["namespace"]) + " annotations: " +  str(data["alerts"][0]["annotations"]["summary"])
        print(prompt)
        response=run_goose(prompt)
        clean_response=extract_text(response)
        send_to_telegram(clean_response)
    return jsonify({"status": "received"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)