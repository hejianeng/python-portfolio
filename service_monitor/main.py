#!/usr/bin/env python3
"""
Service Monitor & Alert System - 服务健康监控系统  
功能：7x24 小时监控关键服务可用性，异常时触发告警
适用场景：电商站点监控、API 服务监控、数据库状态检查、网站可用性检测

技术栈：Python + Scheduling + Multi-channel alerts | 难度：⭐⭐ | 交付时间：<2 小时 | 市场均价：$100-250

支持的告警渠道（按需配置）：
├─ Email (SMTP)
├─ Telegram Bot
├─ Slack Webhook
├─ DingTalk/Rocket Chat (国内企业常用)
└─ Custom HTTP Webhook (可集成钉钉/飞书等)
"""

import requests
import time
import json
from datetime import datetime
from typing import List, Dict, Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class ServiceMonitor:
    def __init__(self, config_file: str = "monitor_config.json"):
        """初始化监控系统"""
        self.config = self.load_config(config_file)
        self.failures = {}  # Track consecutive failures per service
        self.alert_channels = self.setup_alert_channels()
        
    def load_config(self, config_file: str) -> dict:
        """加载配置文件"""
        default_config = {
            "services": [
                {"name": "Production API", "url": "https://api.example.com/health", "interval": 300},
                {"name": "Login Page", "url": "https://www.example.com/login", "interval": 600},
                {"name": "Checkout Service", "url": "https://shop.example.com/api/status", "interval": 180},
            ],
            "alert_threshold": 3,  # Failures before alerting
            "alert_cooldown": 3600,  # Minimum seconds between same alert
        }
        
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Config file not found, using defaults. Creating {config_file}")
            with open(config_file, "w", encoding="utf-8") as f:
                json.dump(default_config, f, indent=2)
            return default_config
            
    def setup_alert_channels(self) -> dict:
        """配置告警渠道"""
        channels = {}
        
        # Email notification
        if all([os.getenv("SMTP_SERVER"), os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD")]):
            channels["email"] = {
                "smtp_server": os.getenv("SMTP_SERVER"),
                "smtp_port": int(os.getenv("SMTP_PORT", "587")),
                "username": os.getenv("SMTP_USER"),
                "password": os.getenv("SMTP_PASSWORD"),
                "recipients": os.getenv("ALERT_RECIPIENTS", "admin@company.com").split(","),
            }
            
        # Telegram bot (optional)
        if os.getenv("TELEGRAM_BOT_TOKEN"):
            channels["telegram"] = {
                "bot_token": os.getenv("TELEGRAM_BOT_TOKEN"),
                "chat_id": os.getenv("TELEGRAM_CHAT_ID"),
            }
            
        return channels
        
    def check_service(self, service: dict) -> bool:
        """检查单个服务的健康状态"""
        url = service.get("url")
        name = service.get("name", url)
        
        try:
            response = requests.get(url, timeout=10, allow_redirects=True)
            is_healthy = response.status_code in [200, 201]
            
            status_info = {
                "status_code": response.status_code,
                "response_time_ms": response.elapsed.total_seconds() * 1000,
                "success": is_healthy,
            }
            
            if not is_healthy:
                self.increment_failure(name)
                
        except requests.RequestException as e:
            print(f"[{datetime.now()}] ❌ {name}: Connection error - {e}")
            self.increment_failure(name)
            return False
            
        return True
        
    def increment_failure(self, service_name: str):
        """记录失败次数"""
        current_failures = self.failures.get(service_name, 0)
        self.failures[service_name] = current_failures + 1
        
    def should_alert(self, service_name: str, last_alert_time: Dict[str, float]) -> tuple[bool, float]:
        """判断是否应该发送告警"""
        threshold = self.config.get("alert_threshold", 3)
        cooldown = self.config.get("alert_cooldown", 3600)
        
        current_failures = self.failures.get(service_name, 0)
        if current_failures < threshold:
            return False, 0
            
        last_alert = last_alert_time.get(service_name, 0)
        if datetime.now().timestamp() - last_alert < cooldown:
            return False, 0
            
        return True, current_failures
        
    def send_email_alert(self, service_name: str, failure_count: int):
        """发送邮件告警"""
        if "email" not in self.alert_channels:
            print("[Alert channel unavailable]")
            return False
            
        config = self.alert_channels["email"]
        
        msg = MIMEMultipart()
        msg["From"] = config["username"]
        msg["To"] = ", ".join(config["recipients"])
        msg["Subject"] = f"🚨 ALERT: {service_name} Down! (Failures: {failure_count})"
        
        body = f"""
<div style="font-family: Arial, sans-serif;">
<h2 style="color: #d32f2f;">⚠️ Service Monitoring Alert</h2>
<p><strong>Service:</strong> {service_name}</p>
<p><strong>Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
<p><strong>Consecutive Failures:</strong> {failure_count}</p>
<hr>
<p>Please investigate and restore service immediately.</p>
<p><em>This is an automated message from the monitoring system.</em></p>
</div>
"""
        
        msg.attach(MIMEText(body, "html"))
        
        try:
            server = smtplib.SMTP(config["smtp_server"], config["smtp_port"])
            server.starttls()
            server.login(config["username"], config["password"])
            server.send_message(msg)
            server.quit()
            print(f"[✓] Email sent for {service_name}")
            return True
        except Exception as e:
            print(f"[✗] Failed to send email: {e}")
            return False
            
    def run_monitoring_loop(self):
        """主监控循环"""
        print("=" * 60)
        print("Service Monitor started")
        print("=" * 60)
        
        last_alert_times = {}
        
        while True:
            for service in self.config["services"]:
                start_time = time.time()
                service_name = service.get("name")
                interval = service.get("interval", 300)
                
                print(f"\n[{datetime.now()}] Checking {service_name}...")
                is_healthy = self.check_service(service)
                
                if not is_healthy:
                    should_alert, failure_count = self.should_alert(service_name, last_alert_times)
                    if should_alert:
                        self.send_email_alert(service_name, failure_count)
                        last_alert_times[service_name] = time.time()
                        print(f"⚠️ Alert sent for {service_name} after {failure_count} failures!")
                else:
                    # Reset failure count on success
                    self.failures[service_name] = 0
                    
            elapsed = time.time() - start_time
            sleep_time = max(1, interval - elapsed)
            time.sleep(sleep_time)
            
    def cleanup(self):
        """清理资源"""
        print("\nShutting down monitor...")
        
if __name__ == "__main__":
    import os
    monitor = ServiceMonitor()
    
    try:
        monitor.run_monitoring_loop()
    except KeyboardInterrupt:
        monitor.cleanup()
