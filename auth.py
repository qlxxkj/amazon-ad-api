# Amazon Advertising API (v4) 认证模块
# 使用 LWA (Login with Amazon) OAuth2 刷新令牌

import os
import time
import json
import requests
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()


class LWAAuth:
    """Amazon LWA 认证管理器"""

    TOKEN_URL = "https://api.amazon.com/auth/o2/token"

    def __init__(self):
        self.client_id = os.getenv("LWA_CLIENT_ID", "")
        self.client_secret = os.getenv("LWA_CLIENT_SECRET", "")
        self.refresh_token = os.getenv("REFRESH_TOKEN", "")
        self.access_token = ""
        self.token_expires_at = 0

    def get_access_token(self):
        """获取或刷新 Access Token"""
        # 检查当前 token 是否有效（提前 5 分钟刷新）
        if self.access_token and time.time() < self.token_expires_at - 300:
            return self.access_token

        # 校验必要凭证
        if not self.refresh_token:
            raise RuntimeError("缺少 REFRESH_TOKEN，请检查 .env 文件配置")
        if not self.client_id or not self.client_secret:
            raise RuntimeError("缺少 LWA_CLIENT_ID 或 LWA_CLIENT_SECRET，请检查 .env 文件配置")

        # 刷新 token
        payload = {
            "grant_type": "refresh_token",
            "refresh_token": self.refresh_token,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }

        response = requests.post(self.TOKEN_URL, data=payload)
        response.raise_for_status()

        data = response.json()
        self.access_token = data["access_token"]
        # expires_in 是秒数，转换为 Unix 时间戳
        self.token_expires_at = time.time() + data["expires_in"]

        return self.access_token

    def get_headers(self, region="US"):
        """获取完整的 API 请求头"""
        token = self.get_access_token()
        return {
            "Authorization": f"Bearer {token}",
            "Amazon-Advertising-API-Secret": self.client_secret,
            "Content-Type": "application/json",
        }

    def get_selling_partner_headers(self):
        """获取 SP-API 风格的请求头（部分 API 需要）"""
        token = self.get_access_token()
        seller_id = os.getenv("SELLER_ID", "")
        return {
            "Authorization": f"Bearer {token}",
            "Amazon-Advertising-API-Secret": self.client_secret,
            "Content-Type": "application/json",
            "SellerId": seller_id,
        }


def refresh_token_cmd():
    """命令行工具：获取 Refresh Token"""
    print("=" * 60)
    print("Amazon Advertising API - Refresh Token 获取工具")
    print("=" * 60)
    print()
    print("请按以下步骤操作：")
    print()
    print("1. 访问 https://developer.amazon.com，创建 LWA Security Profile")
    print("   获取 Client ID 和 Client Secret")
    print()
    print("2. 在 .env 文件中填入 LWA_CLIENT_ID 和 LWA_CLIENT_SECRET")
    print()
    print("3. 浏览器打开以下链接（替换 YOUR_CLIENT_ID）：")
    print("   https://www.amazon.com/ap/oa?client_id=YOUR_CLIENT_ID&scope=profile&response_type=code&redirect_uri=https://localhost")
    print()
    print("4. 登录后复制浏览器地址栏中的 code 参数")
    print()
    print("5. 运行以下命令获取 Refresh Token：")
    print("   python refresh_token.py --code YOUR_CODE")
    print()


def get_refresh_token_from_code(code, redirect_uri="https://localhost"):
    """用授权码换取 Refresh Token"""
    client_id = os.getenv("LWA_CLIENT_ID", "")
    client_secret = os.getenv("LWA_CLIENT_SECRET", "")

    if not client_id or not client_secret:
        raise RuntimeError(
            "缺少 LWA_CLIENT_ID 或 LWA_CLIENT_SECRET。"
            "\n请先在 .env 文件中配置凭证，或从 developer.amazon.com 创建 LWA Security Profile 获取。"
        )

    payload = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri,
        "client_id": client_id,
        "client_secret": client_secret,
    }

    try:
        response = requests.post("https://api.amazon.com/auth/o2/token", data=payload)
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response is not None else "?"
        body = ""
        try:
            body = e.response.text
        except Exception:
            pass
        raise RuntimeError(
            f"从 Amazon 获取 Refresh Token 失败 (HTTP {status})。"
            f"\n响应内容: {body}"
            f"\n请检查授权码是否有效、Client ID/Secret 是否正确。"
        )

    data = response.json()
    refresh_token = data.get("refresh_token")
    if not refresh_token:
        raise RuntimeError(f"Amazon 返回的响应中缺少 refresh_token。完整响应: {data}")

    print("Refresh Token:")
    print(refresh_token)
    print()
    print("请将此 Token 填入 .env 文件的 REFRESH_TOKEN 字段")

    return refresh_token
