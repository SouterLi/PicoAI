import requests
import json

class AMapWeatherMCP:
    """高德地图 MCP 天气查询封装类"""
    def __init__(self, api_key):
        self.api_key = api_key  # 你的高德 Web API Key
        self.base_url = "https://restapi.amap.com/v3/"  # 高德 MCP 基础地址

    def _get_location(self, city_name):
        """
        内部方法：将城市名转为经纬度（地理编码）
        :param city_name: 城市名（如"上海市"、"杭州市"）
        :return: 经纬度字符串（"经度,纬度"）或 None
        """
        params = {
            "key": self.api_key,
            "address": city_name,
            "city": city_name,  # 限定城市范围，提高精度
            "output": "json"
        }
        try:
            resp = requests.get(f"{self.base_url}geocode/geo", params=params, timeout=10)
            resp.raise_for_status()
            result = resp.json()
            if result.get("status") == "1" and len(result.get("geocodes", [])) > 0:
                # 提取经纬度（高德坐标系 GCJ02）
                location = result["geocodes"][0]["location"]
                return location
            else:
                print(f"地理编码失败：{result.get('info')}（错误码：{result.get('infocode')}）")
                return None
        except Exception as e:
            print(f"地理编码请求异常：{str(e)}")
            return None

    def get_weather(self, city_name, extensions="base"):
        """
        核心方法：查询城市天气
        :param city_name: 城市名（如"北京市"、"广州市"）
        :param extensions: 天气类型：
                           - "base"：实时天气（默认）
                           - "all"：实时+未来3天预报
        :return: 格式化的天气数据（字典）
        """
        # 1. 先获取城市经纬度
        location = self._get_location(city_name)
        print("城市经纬度："+location)
        if not location:
            return {"success": False, "error": "无法获取城市经纬度"}

        # 2. 调用高德天气 MCP 接口
        params = {
            "key": self.api_key,
            "location": location,  # 经纬度（必填）
            "extensions": extensions,  # 天气类型
            "output": "json"
        }
        try:
            print(f"调试：天气接口请求参数：{params}")
            resp = requests.get(f"{self.base_url}weather/weatherInfo", params=params, timeout=10)
            resp.raise_for_status()
            result = resp.json()

            # 处理接口响应
            if result.get("status") != "1":
                return {
                    "success": False,
                    "error": f"天气查询失败：{result.get('info')}（错误码：{result.get('infocode')}）"
                }

            # 提取核心天气数据（格式化返回，便于使用）
            weather_data = result.get("lives", []) + result.get("forecasts", [])
            if not weather_data:
                return {"success": False, "error": "未查询到该城市天气数据"}

            # 整理返回格式（以实时天气为例，extensions=all 会包含预报）
            return {
                "success": True,
                "city": city_name,
                "location": location,
                "weather": weather_data[0]  # 实时/预报核心数据
            }
        except requests.exceptions.Timeout:
            return {"success": False, "error": "请求超时，请检查网络"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "网络连接失败"}
        except Exception as e:
            return {"success": False, "error": f"未知异常：{str(e)}"}

# ------------------- 测试使用 -------------------
if __name__ == "__main__":
    # 替换为你的高德 Web API Key
    AMAP_KEY = "ceb7c0a290858b8f765562f269382f2d"
    weather_mcp = AMapWeatherMCP(AMAP_KEY)

    # 示例1：查询北京市实时天气
    beijing_weather = weather_mcp.get_weather("北京市")
    print("【北京市实时天气】")
    print(json.dumps(beijing_weather, ensure_ascii=False, indent=2))

    # 示例2：查询上海市实时+未来3天预报
    shanghai_weather = weather_mcp.get_weather("上海市", extensions="all")
    print("\n【上海市实时+预报天气】")
    print(json.dumps(shanghai_weather, ensure_ascii=False, indent=2))