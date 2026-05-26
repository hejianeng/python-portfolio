#!/usr/bin/env python3
"""
Weather Alert Bot - 天气监控通知系统
功能：每6小时检查目标城市天气，异常时发送邮件报警
适用场景：户外活动策划、物流管理、农业监测等

技术栈：Python + OpenWeatherMap API + SMTP
难度：⭐⭐ | 交付时间：<2小时 | 市场均价：$50-150

使用方式：
1. 注册 OpenWeatherMap (https://openweathermap.org/api) 获取免费 API Key
2. pip install requests python-dotenv
3. 设置 .env 文件后运行 main.py
"""

import os
import json
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

# ━━━━━━━━━━━━━━━━━━━━━━ CONFIGURATION ━━━━━━━━━━━━━━━━━━━━━━
CITIES = [
    {"name": "Guangdong", "country": "China"},
    # {"name": "Shanghai", "country": "China"},
    # {"name": "Beijing", "country": "China"},
]

WEATHER_ALERTS = {
    "rain_threshold_mm": 10,      # 超过此雨量发送邮件提醒
    "temp_min_celsius": 10,       # 低于此温度报警
    "temp_max_celsius": 35,       # 高于此温度报警
}

EMAIL_CONFIG = {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "sender_email": os.getenv("SENDER_EMAIL", ""),
    "sender_password": os.getenv("SENDER_PASSWORD", ""),  # App Password, not regular password
    "recipient_emails": os.getenv("RECIPIENT_EMAILS", "").split(","),
}

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

# ━━━━━━━━━━━━━━━━━━━━━━ CORE FUNCTIONS ━━━━━━━━━━━━━━━━━━━━━━

def get_weather_data(city_name: str, country_code: str) -> Optional[dict]:
    """获取指定城市的实时天气数据"""
    params = {
        "q": f"{city_name},{country_code}",
        "appid": OPENWEATHER_API_KEY,
        "units": "metric",
    }
    
    try:
        response = requests.get(BASE_URL, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"[ERROR] Failed to fetch weather for {city_name}: {e}")
        return None

def check_weather_alerts(weather_data: dict) -> list[str]:
    """检查天气是否触发警报条件，返回所有警报消息"""
    alerts = []
    
    current = weather_data.get("current", {})
    temp = current.get("temp")
    humidity = current.get("humidity")
    rain_1h = current.get("rain", {}).get("1h", 0) if current.get("rain") else 0
    wind_speed = current.get("wind_speed", 0)
    
    # Temperature alerts
    if temp and temp < WEATHER_ALERTS["temp_min_celsius"]:
        alerts.append(f"⚠️ Cold alert: Temperature is {temp}°C (min: {WEATHER_ALERTS['temp_min_celsius']}°C)")
    elif temp and temp > WEATHER_ALERTS["temp_max_celsius"]:
        alerts.append(f"⚠️ Heat alert: Temperature is {temp}°C (max: {WEATHER_ALERTS['temp_max_celsius']}°C)")
    
    # Rain alert
    if rain_1h >= WEATHER_ALERTS["rain_threshold_mm"]:
        alerts.append(f"🌧️ Heavy rain alert: {rain_1h}mm in last hour (threshold: {WEATHER_ALERTS['rain_threshold_mm']}mm)")
    
    # High humidity
    if humidity and humidity > 90:
        alerts.append(f"💨 High humidity: {humidity}% (may cause discomfort)")
    
    return alerts

def send_email_alert(alerts: list[str], city_name: str):
    """发送电子邮件警报"""
    if not alerts or not EMAIL_CONFIG["sender_email"]:
        return False
    
    subject = f"🚨 Weather Alert for {city_name}"
    
    body = f"""
<h2>Weather Monitoring Alert</h2>
<p><strong>Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
<p><strong>City:</strong> {city_name}</p>
<hr>
<h3>Alert Details:</h3>
<ul>
{''.join([f'<li>{alert}</li>' for alert in alerts])}
</ul>
<p><em>This is an automated message from Weather Alert Bot.</em></p>
"""
    
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = EMAIL_CONFIG["sender_email"]
    msg["To"] = ", ".join(EMAIL_CONFIG["recipient_emails"])
    
    part = MIMEText(body, "html")
    msg.attach(part)
    
    try:
        server = smtplib.SMTP(EMAIL_CONFIG["smtp_server"], EMAIL_CONFIG["smtp_port"])
        server.starttls()
        server.login(EMAIL_CONFIG["sender_email"], EMAIL_CONFIG["sender_password"])
        server.send_message(msg)
        server.quit()
        
        print(f"[SUCCESS] Email alerts sent for {city_name}")
        return True
    except Exception as e:
        print(f"[ERROR] Failed to send email: {e}")
        return False

def log_results(city_name: str, weather_data: dict):
    """将结果保存到本地日志文件"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"weather_log_{timestamp}.json"
    
    with open(filename, "w", encoding="utf-8") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "city": city_name,
            "temperature": weather_data.get("current", {}).get("temp"),
            "feels_like": weather_data.get("current", {}).get("feels_like"),
            "humidity": weather_data.get("current", {}).get("humidity"),
            "rain_1h": weather_data.get("current", {}).get("rain", {}).get("1h", 0) if weather_data.get("current", {}).get("rain") else 0,
            "wind_speed": weather_data.get("wind", {}).get("speed"),
        }, f, indent=2, ensure_ascii=False)

# ━━━━━━━━━━━━━━━━━━━━━━ MAIN LOOP ━━━━━━━━━━━━━━━━━━━━━━

def monitor_city(city: dict):
    """监控单个城市"""
    city_name = city["name"]
    country_code = city.get("country", "CN")
    
    print(f"\n[{datetime.now()}] Checking weather for {city_name}...")
    
    data = get_weather_data(city_name, country_code)
    if not data:
        return
    
    check_weather_alerts(data)
    log_results(city_name, data)

def main():
    """主监控循环"""
    print("=" * 50)
    print("Weather Alert Bot started")
    print("=" * 50)
    
    for city in CITIES:
        monitor_city(city)
    
    print("\nMonitoring complete. Next check in 6 hours.")

if __name__ == "__main__":
    main()
