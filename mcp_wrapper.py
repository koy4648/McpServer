import json
import sys
import traceback
import os
import requests
from datetime import datetime

def blackbox_log(message):
  try:
    log_dir = r'C:\0.kys\2.edu\2507_ai_assistant_edu\log'
    os.makedirs(log_dir, exist_ok=True)
    log_file_path = os.path.join(log_dir, 'mcp_blackbox_log.txt')

    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')
    with open(log_file_path, 'a', encoding='utf-8') as f:
      f.write(f"[{timestamp}] {message}\n")
  except Exception as e:
    pass


blackbox_log("--- BLACKBOX SCRIPT EXECUTION STARTED ---")
FLASK_SERVER_URL = 'http://127.0.0.1:5000/execute_tool'

def send_response(response):
  print(json.dumps(response), flush=True)
  blackbox_log(f"Response sent: {response}")

def send_error(request_id, code, message):
  error_response = {
    "jsonrpc": "2.0",
    "id": request_id,
    "error": {"code": code, "message": message}
  }
  send_response(error_response)

try:
  while True:
    try:
      line = sys.stdin.readline()
      if not line:
        blackbox_log("STDIN closed, exiting.")
        break

      line = line.strip()
      if not line:
        continue

      blackbox_log(f"Raw input: {line}")
      request_data = json.loads(line)
      blackbox_log(f"Parsed request: {request_data}")

      request_id = request_data.get("id")
      method = request_data.get("method")
      params = request_data.get("params", {})

      if method == "initialize":
        blackbox_log("Processing 'initialize' request")
        response = {
          "jsonrpc": "2.0",
          "id": request_id,
          "result": {
            "protocolVersion": "2025-08-07",
            "capabilities": {
              "tools": {}
            },
            "serverInfo": {
              "name": "youngseo-mcp",
              "version": "1.0.0"
            }
          }
        }
        send_response(response)

      elif method == "notifications/initialized":
        blackbox_log("Received 'initialized' notification - no response needed")
        continue

      elif method == "tools/list":
        blackbox_log("Processing 'tools/list' request")
        response = {
          "jsonrpc": "2.0",
          "id": request_id,
          "result": {
            "tools": [
              {
                "name": "get_ocean_weather_observation",
                "description": "Get ocean weather observation data",
                "inputSchema": {
                  "type": "object",
                  "properties": {},
                  "additionalProperties": True
                }
              }
            ]
          }
        }
        send_response(response)

      elif method == "tools/call":
        tool_name = params.get("name")
        tool_args = params.get("arguments", {})
        blackbox_log(
          f"Processing tool call: {tool_name} with args: {tool_args}")

        try:
          server_payload = {
            "tool_name": tool_name,
            "tool_args": tool_args
          }
          blackbox_log(f"Sending to Flask: {server_payload}")

          flask_response = requests.post(
              FLASK_SERVER_URL,
              json=server_payload,
              timeout=30
          )
          flask_response.raise_for_status()

          result_from_flask = flask_response.json()
          blackbox_log(f"Flask response: {result_from_flask}")

          response = {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
              "content": [
                {
                  "type": "text",
                  "text": json.dumps(result_from_flask, ensure_ascii=False,
                                     indent=2)
                }
              ]
            }
          }
          send_response(response)

        except requests.exceptions.RequestException as e:
          blackbox_log(f"Flask request error: {str(e)}")
          send_error(request_id, -32603, f"Tool execution failed: {str(e)}")

        except Exception as e:
          blackbox_log(f"Tool execution error: {str(e)}")
          send_error(request_id, -32603, f"Tool execution error: {str(e)}")

      else:
        blackbox_log(f"Unknown method: {method}")
        send_error(request_id, -32601, f"Method not found: {method}")

    except json.JSONDecodeError as e:
      blackbox_log(f"JSON decode error: {str(e)}")
      send_error(None, -32700, "Parse error")
      continue

    except Exception as e:
      blackbox_log(f"Request processing error: {traceback.format_exc()}")
      send_error(request_data.get("id") if 'request_data' in locals() else None,
                 -32603, str(e))
      continue

except Exception as e:
  blackbox_log(f"!!!!! CRITICAL ERROR !!!!!\n{traceback.format_exc()}")
  send_error(None, -32603, str(e))
  sys.exit(1)

blackbox_log("Script exiting normally")