# Amazon Advertising API (v4) 配置

## 1. 注册 Amazon Advertising API 开发者账号

1. 访问 https://sellercentral.amazon.com/ 登录你的卖家后台
2. 进入 Apps & Services → Your Services → Register a New App
3. 填写应用信息：
   - App Name: 如 "My Ad Manager"
   - App Contact Email: 你的联系邮箱
   - LWA Client ID: 创建 LWA 应用获取
   - LWA Client Secret: 创建 LWA 应用获取

## 2. 创建 LWA 应用（Login with Amazon）

1. 访问 https://developer.amazon.com/loginandpaywithamazon/lwa.html
2. 点击 "Create a new security profile"
3. 记下 Client ID 和 Client Secret

## 3. 获取 Refresh Token

# 替换 YOUR_CLIENT_ID, YOUR_CLIENT_SECRET, MERCHANT_SCHEME
# MERCHANT_SCHEME: "AMAZON" 或 "AMAZON_US"（根据你的站点）

# 获取授权码（浏览器打开）
# https://www.amazon.com/ap/oa?client_id=YOUR_CLIENT_ID&scope=profile&response_type=code&redirect_uri=https://your-callback

# 用授权码换取 Refresh Token
# python refresh_token.py

## 4. API 端点

# 美国站点: https://advertising-api.amazon.com
# 欧洲站点: https://advertising-api.eu
# 日本站点: https://advertising-api.amazon.com

## 5. 环境变量

# 创建 .env 文件（参考 .env.example）

import os

# LWA 认证
LWA_CLIENT_ID = os.getenv("LWA_CLIENT_ID", "")
LWA_CLIENT_SECRET = os.getenv("LWA_CLIENT_SECRET", "")
REFRESH_TOKEN = os.getenv("REFRESH_TOKEN", "")

# 卖家信息
SELLER_ID = os.getenv("SELLER_ID", "")

# API 区域
# "US" | "EU" | "FE"
REGION = os.getenv("REGION", "US")

# API 端点
API_ENDPOINTS = {
    "US": "https://advertising-api.amazon.com",
    "EU": "https://advertising-api.eu",
    "FE": "https://advertising-api.amazon.com",
}

BASE_URL = API_ENDPOINTS.get(REGION, API_ENDPOINTS["US"])

print(f"API Endpoint: {BASE_URL}")
print(f"Region: {REGION}")
print(f"Seller ID: {SELLER_ID}")
