"""
Multi-API Integration Service - 多平台 API 集成服务
功能：统一封装多个第三方 API 接口，提供标准 HTTP API 服务
适用场景：电商比价、短信通知、支付接入、地图服务等

技术栈：FastAPI + Docker | 难度：⭐⭐⭐ | 交付时间：<4 小时 | 市场均价：$150-400

可集成的热门 API（任选其一或多个）：
├─ Payment: Stripe, PayPal, Alipay (需要企业资质)
├─ SMS: Twilio, Aliyun SMS, Tencent Cloud SMS  
├─ Maps: Google Maps, Mapbox,高德地图
├─ Email: SendGrid, Mailgun, AWS SES
└─ Storage: AWS S3, 阿里云 OSS, 七牛云

客户报价策略：
- 单 API 集成：$80-150 (2-3h)
- 多 API 串联流程：$200-400 (5-8h)
- 定期维护/升级：$50/月或按次收费
"""

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional, List
import requests
import json
import os
from datetime import datetime

app = FastAPI(title="Unified API Gateway", version="1.0.0")

# ━━━━━━━━━━━━━━━━━━━━━━ MOCK DATA FOR DEMO ━━━━━━━━━━━━━━━━━━━━━━
# 实际使用时替换为真实 API Key

TWILIO_API_KEY = os.getenv("TWILIO_API_KEY", "demo_key")
STRIPE_API_KEY = os.getenv("STRIPE_API_KEY", "demo_key")
GOOGLE_MAPS_KEY = os.getenv("GOOGLE_MAPS_KEY", "demo_key")

# ━━━━━━━━━━━━━━━━━━━━━━ REQUEST MODELS ━━━━━━━━━━━━━━━━━━━━━━

class SmsRequest(BaseModel):
    to: str = Field(..., description="Recipient phone number (+1234567890)")
    message: str = Field(..., max_length=160, description="SMS content")
    
class PaymentRequest(BaseModel):
    amount: float = Field(..., gt=0, description="Amount in cents")
    currency: str = Field(default="usd", description="Currency code")
    description: str = Field(..., description="Payment description")

class MapRequest(BaseModel):
    address: str = Field(..., description="Address to geocode")
    api_type: str = Field(default="google", description="Maps provider: google, mapbox, gaode")

# ━━━━━━━━━━━━━━━━━━━━━─ SMS SERVICE (Twilio Demo) ━━━━━━━━━━━━━━━━━━━━━━

@app.post("/sms/send")
async def send_sms(request: SmsRequest):
    """Send SMS via Twilio (or similar service)"""
    # Demo: return success without actual API call
    if TWILIO_API_KEY.startswith("demo_"):
        return {
            "status": "demo_mode",
            "message": f"SMS would be sent to {request.to}: {request.message[:50]}...",
            "timestamp": datetime.now().isoformat()
        }
    
    # Real implementation would use twilio.rest.TwilioRestClient
    try:
        # response = twilio_client.messages.create(
        #     body=request.message,
        #     from_='+YOUR_TWILIO_NUMBER',
        #     to=request.to
        # )
        pass
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
    return {"status": "sent", "sid": "SMxxx123", "timestamp": datetime.now().isoformat()}

# ━━━━━━━━━━━━━━━━━━━━━─ PAYMENT SERVICE (Stripe Demo) ━━━━━━━━━━━━━━━━━━━━━━

@app.post("/payment/create")
async def create_payment(request: PaymentRequest):
    """Create payment intent via Stripe (or similar service)"""
    if STRIPE_API_KEY.startswith("demo_"):
        return {
            "status": "demo_mode",
            "amount_cents": request.amount,
            "currency": request.currency,
            "description": request.description,
            "client_secret": "pmc_demo_xxx"
        }
    
    # Real implementation: stripe.PaymentIntent.create(...)
    return {
        "status": "success", 
        "id": "pi_xxx", 
        "client_secret": "pi_xxx_secret"
    }

# ━━━━━━━━━━━━━━━━━━━━━─ MAPS SERVICE (Google Maps Demo) ━━━━━━━━━━━━━━━━━━━━━━

@app.get("/maps/geocode")
async def geocode_address(request: MapRequest):
    """Convert address to coordinates"""
    url = "https://maps.googleapis.com/maps/api/geocode/json"
    params = {
        "address": request.address,
        "key": GOOGLE_MAPS_KEY
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        result = response.json()
        
        if result.get("status") != "OK":
            raise HTTPException(status_code=404, detail="Address not found")
        
        location = result["results"][0]["geometry"]["location"]
        return {
            "latitude": location["lat"],
            "longitude": location["lng"],
            "formatted_address": result["results"][0]["formatted_address"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ━━━━━━━━━━━━━━━━━━━━━─ HEALTH CHECK & METRICS ━━━━━━━━━━━━━━━━━━━━━━

@app.get("/health")
async def health_check():
    """Service health status"""
    return {
        "status": "healthy",
        "uptime_seconds": 0,  # Would track real uptime
        "timestamp": datetime.now().isoformat()
    }

@app.get("/")
async def root():
    """API documentation link"""
    return {
        "title": "Unified API Gateway",
        "docs": "/docs",
        "endpoints": [
            "POST /sms/send",
            "POST /payment/create",
            "GET /maps/geocode",
            "GET /health"
        ]
    }

# ━━━━━━━━━━━━━━━━━━━━━─ DEPLOYMENT EXAMPLE ━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
