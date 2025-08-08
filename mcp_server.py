import os
import requests
import json
from datetime import datetime, timedelta
from flask import Flask, request, jsonify

AUTH_KEY1 = os.getenv("KMA_AUTH_KEY")
AUTH_KEY2 = os.getenv("WHOLESALE_KEY")

def get_ocean_weather_observation(tm: str = None, stn: int = 0, help: int = 1) -> str:
  if not AUTH_KEY1:
    return json.dumps({"error": "AuthKey를 확인하세요."})

  base_url = "https://apihub.kma.go.kr/api/typ01/url/kma_buoy2.php"
  params = {"authKey": AUTH_KEY1, "stn": stn, "help": help}

  if tm:
    params["tm"] = tm
  else:
    params["tm"] = datetime.now().strftime("%Y%m%d%H%M")

  try:
    response = requests.get(base_url, params=params)
    response.raise_for_status()

    parsed_data = parse_kma_text_data(response.text)

    return json.dumps(parsed_data, ensure_ascii=False, indent=2)

  except requests.exceptions.RequestException as e:
    return json.dumps({"error": f"기상청 API 호출 실패: {str(e)}"})

def parse_kma_text_data(raw_text: str) -> list[dict]:
  headers = [
    "TM", "STN", "WD1", "WS1", "WS1_GST", "WD2", "WS2", "WS2_GST", "PA", "HM", "TA", "TW", "WH_MAX", "WH_SIG", "WH_AVE", "WP", "WO", "AQC", "MQC"
  ]

  parsed_data = []
  lines = raw_text.strip().splitlines()

  for line in lines:
    if line.startswith("#") or not line:
      continue

    if 'YYMMDDHHMI' in line:
      continue

    values = [val.strip() for val in line.strip().split(',')][:-1]

    if len(values) == len(headers):
      record = dict(zip(headers, values))
      parsed_data.append(record)

  return parsed_data

def get_wholesale_price_by_fish(sale_date: str=None, whsal_cd: str="", large_cd: str="", mid_cd: str="") -> dict:
  if not AUTH_KEY2:
    return {"success": False, "error": "AuthKey를 확인하세요."}

  if sale_date is None:
    yesterday = datetime.now()- timedelta(days=1)
    sale_date = yesterday.strftime("%Y%m%d")
  if not whsal_cd:
    whsal_cd = "250001"
  if not large_cd:
    large_cd = "62"
  if not mid_cd:
    mid_cd = "09"

  params = { "SALEDATE": sale_date,"WHSALCD": whsal_cd,"LARGE": large_cd,"MID": mid_cd  }
  base_url = f"http://211.237.50.150:7080/openapi/{AUTH_KEY2}/json/Grid_20240625000000000653_1/1/1000"

  try:
    response = requests.get(base_url, params=params)
    response.raise_for_status()
    data = response.json()

    grid_data = next(iter(data.values()),None)

    if grid_data and 'row' in grid_data:
      parsed_data = grid_data['row']
    else:
      parsed_data = []
    return {"success": True, "data": parsed_data}

  except requests.exceptions.RequestException as e:
    return {"success": False, "error": f"API 호출 실패: {e}"}
  except (json.JSONDecodeError, StopIteration):
    return {"success": False, "error": "API 응답 형식이 유효하지 않거나 비어있습니다."}


AVAILABLE_TOOLS = {
  "get_ocean_weather_observation": {
    "function": get_ocean_weather_observation,
    "schema": {
      "name": "get_ocean_weather_observation",
      "description": "기상청 해양 종합 관측자료 API를 호출하여 해양 날씨 관측 데이터를 가져옵니다. 해양 관측 시각(tm)과 지점 번호(stn)를 입력할 수 있습니다.",
      "input_schema": {
        "type": "object",
        "properties": {
          "tm": {
            "type": "string",
            "description": "관측 시각 (YYYYMMDDHHMM 형식). 예: 202508071200. 지정하지 않으면 현재 시각을 사용합니다.",
            "nullable": True
          },
          "stn": {"type": "integer", "description": "지점 번호 (0은 전체 지점 조회).", "default": 0},
          "help": {"type": "integer", "description": "도움말 여부 (1은 도움말 포함).","default": 1}
        }
      }
    }
  },
  "get_wholesale_price_by_fish":{
    "function": get_wholesale_price_by_fish,
    "schema":{
      "name":"get_wholesale_price_by_fish",
      "description":"특정 날짜와 도매시장에서 거래된 수산물(전복, 김 등)의 평균 도매 가격을 조회하는 기능입니다. 사용자가 '어제 서울의 전복 가격 알려줘' 또는 '3일 전 부산 자갈치 시장 김 시세 어때?' 와 같이 수산물 시세를 물어볼 때 반드시 이 도구를 사용해야 합니다. - 품목 코드: '전복'은 LARGE '62', MID '09'를 사용하고, '김'은 LARGE '76', MID '01'을 사용하세요. - 시장 코드: 사용자가 시장 이름을 말하면 해당 지역 코드를 찾아야 합니다. 만약 시장 이름이 언급되지 않으면 자동으로 대전 시장을 조회합니다.",
        "type":"object",
        "properties":{
          "sale_date":{
            "type": "string",
            "description": "판매 날짜 (YYYYMMDD 형식). 예: 20250807. 지정하지 않으면 어제 날짜를 사용합니다.",
            "nullable": True
          },
          "whsal_cd":{
            "type": "string",
            "description": "도매 시장 코드. 예 :250001. 지정하지 않으면 대전 노은 시장의 코드를 사용합니다.",
            "nullable": True
          },
          "large_cd":{
            "type": "string",
            "description": "대분류. 예: 62. 지정하지 않으면 활 해면패류의 코드를 사용합니다.",
            "nullable": True
          },
          "mid_cd":{
            "type": "string",
            "description": "중분류. 예: 09. 지정하지 않으면 전복의 코드를 사용합니다.",
            "nullable": True
          }
        }
      }
    }
  }



def handle_execute_tool_request(tool_name: str, tool_args: dict) -> dict:
  if tool_name not in AVAILABLE_TOOLS:
    return {"success": False, "error": f"요청된 툴 '{tool_name}'을(를) 찾을 수 없습니다."}

  tool_info = AVAILABLE_TOOLS[tool_name]
  tool_function = tool_info["function"]

  print(f"\n[MCP 서버]: 툴 '{tool_name}' 실행 요청 수신. 인자: {tool_args}")

  try:
    schema_props = tool_info.get("schema", {}).get("input_schema", {}).get("properties", {})
    for param, props in schema_props.items():
      if param not in tool_args and "default" in props:
        tool_args[param] = props["default"]

    result_from_tool = tool_function(**tool_args)

    output_data = json.loads(result_from_tool)

    if isinstance(output_data, dict) and 'error' in output_data:
      return {"success": False,
              "error": f"Tool API Error: {output_data['error']}"}

    return {"success": True, "output": output_data}

  except json.JSONDecodeError:
    return {"success": False, "error": "Tool did not return valid JSON.",
            "raw_output": result_from_tool}
  except TypeError as e:
    return {"success": False, "error": f"툴 '{tool_name}'에 대한 인자 오류: {str(e)}"}
  except Exception as e:
    return {"success": False, "error": f"툴 '{tool_name}' 실행 중 오류 발생: {str(e)}"}

app = Flask(__name__)

@app.route('/execute_tool', methods=['POST'])
def execute_tool_endpoint():
  data = request.get_json()
  if not data or "tool_name" not in data or "tool_args" not in data:
    return jsonify({"success": False, "error": "Invalid request format."}), 400

  result = handle_execute_tool_request(data["tool_name"], data["tool_args"])
  return jsonify(result)

@app.route('/', methods=['GET'])
def index():
  tool_schemas = {name: details["schema"] for name, details in
                  AVAILABLE_TOOLS.items()}
  return jsonify({
    "server_name": "YoungseoKim Python MCP Server",
    "available_tools": tool_schemas
  })

if __name__ == "__main__":
  if not os.getenv("KMA_AUTH_KEY"):
    print("!!! 오류: KMA_AUTH_KEY 환경 변수가 설정되지 않았습니다. !!!")
  else:
    print("MCP 서버 시작. Claude에서 http://127.0.0.1:5000 주소로 연결하세요.")
    app.run(host='127.0.0.1', port=5000)


# if __name__ == "__main__":
#   print("MCP 서버 (간소화된 예시) 시작.")
#   print("--------------------------------------------------")
#
#   print("\n--- Claude Desktop이 'get_ocean_weather_observation' 툴 호출 시뮬레이션 ---")
#   print("\n시나리오 1: 특정 시각의 해양 관측 데이터를 요청 (tm='202310261000')")
#   mock_tool_request_1 = {
#     "tool_name": "get_ocean_weather_observation",
#     "tool_args": {"tm": "202608061000", "stn": 0}
#   }
#   server_response_1 = handle_execute_tool_request(
#       mock_tool_request_1["tool_name"],
#       mock_tool_request_1["tool_args"]
#   )
#   print(f"클로드 데스크탑으로 반환될 서버 응답:\n{server_response_1}")
#
#   print("\n시나리오 2: 현재 시각의 해양 관측 데이터를 요청 (tm 인자 생략)")
#   mock_tool_request_2 = {
#     "tool_name": "get_ocean_weather_observation",
#     "tool_args": {"stn": 0}
#   }
#   server_response_2 = handle_execute_tool_request(
#       mock_tool_request_2["tool_name"],
#       mock_tool_request_2["tool_args"]
#   )
#   print(f"클로드 데스크탑으로 반환될 서버 응답:\n{server_response_2}")
#
#   print("\n--- MCP 서버 설정 관련 ---")
#   print("참고: 실제 MCP 서버는 이 스크립트를 웹 서버로 실행해야 합니다 (예: Flask, FastAPI).")
#   print("클로드 데스크탑에서 '개발자 > 설정편집' 메뉴를 통해 MCP 서버의 URL과 포트를 설정해야 합니다. [2]")
#   print("MCP는 AI 모델과 외부 시스템 간의 상호운용성을 높입니다. [3]")

# Flask 서버 실행 부분