# Amazon Advertising API v4 客户端
# 封装所有 API 调用

import os
import time
import json
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional
from rich.console import Console
from rich.table import Table

import requests

from auth import LWAAuth, BASE_URL

console = Console()


class AmazonAdClient:
    """Amazon Advertising API v4 客户端"""

    def __init__(self):
        self.auth = LWAAuth()
        self.headers = self.auth.get_headers()
        self.seller_id = os.getenv("SELLER_ID", "")

    def _request(self, method: str, endpoint: str, params: dict = None, data: dict = None) -> dict:
        """发送 API 请求"""
        url = f"{BASE_URL}{endpoint}"
        headers = self.auth.get_headers()

        if data:
            headers["Content-Type"] = "application/json"

        try:
            response = requests.request(
                method, url,
                params=params,
                json=data,
                headers=headers,
                timeout=30,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            console.print(f"[red]API 错误: {e.response.status_code}[/red]")
            console.print(f"[dim]{e.response.text}[/dim]")
            raise

    # ==================== 广告活动管理 ====================

    def get_campaigns(self, ad_type: str = "SP", status: str = "enabled", limit: int = 50) -> list:
        """
        获取广告活动列表

        Args:
            ad_type: "SP"(Sponsored Products) | "SB"(Sponsored Brands) | "SD"(Sponsored Display)
            status: "enabled" | "paused" | "archived" | "all"
            limit: 返回数量上限
        """
        params = {
            "campaignType": ad_type,
            "pageSize": min(limit, 50),
            "pageNumber": 1,
        }
        if status != "all":
            params["state"] = status

        endpoint = f"/sp/{ad_type.lower()}/campaigns"
        data = self._request("GET", endpoint, params=params)
        return data.get("campaigns", [])

    def get_campaign_by_id(self, campaign_id: str, ad_type: str = "SP") -> dict:
        """获取单个广告活动详情"""
        endpoint = f"/sp/{ad_type.lower()}/campaigns/{campaign_id}"
        return self._request("GET", endpoint)

    def create_campaign(self, campaign_data: dict) -> dict:
        """创建广告活动"""
        ad_type = campaign_data.get("campaignType", "SP")
        endpoint = f"/sp/{ad_type.lower()}/campaigns"
        return self._request("POST", endpoint, data=campaign_data)

    def update_campaign(self, campaign_id: str, campaign_data: dict) -> dict:
        """更新广告活动"""
        ad_type = campaign_data.get("campaignType", "SP")
        endpoint = f"/sp/{ad_type.lower()}/campaigns/{campaign_id}"
        return self._request("PUT", endpoint, data=campaign_data)

    def pause_campaign(self, campaign_id: str, ad_type: str = "SP") -> dict:
        """暂停广告活动"""
        return self.update_campaign(campaign_id, {"state": "paused"})

    def enable_campaign(self, campaign_id: str, ad_type: str = "SP") -> dict:
        """启用广告活动"""
        return self.update_campaign(campaign_id, {"state": "enabled"})

    def delete_campaign(self, campaign_id: str, ad_type: str = "SP") -> dict:
        """删除广告活动"""
        endpoint = f"/sp/{ad_type.lower()}/campaigns/{campaign_id}"
        return self._request("DELETE", endpoint)

    # ==================== 广告组管理 ====================

    def get_ad_groups(self, campaign_id: str, ad_type: str = "SP") -> list:
        """获取广告活动下的广告组"""
        params = {"campaignId": campaign_id, "pageSize": 50}
        endpoint = f"/sp/{ad_type.lower()}/adGroups"
        data = self._request("GET", endpoint, params=params)
        return data.get("adGroups", [])

    # ==================== 关键词管理 ====================

    def get_keywords(self, campaign_id: str, ad_type: str = "SP") -> list:
        """获取广告活动中的关键词"""
        params = {"campaignId": campaign_id, "pageSize": 100}
        endpoint = f"/sp/{ad_type.lower()}/keywords"
        data = self._request("GET", endpoint, params=params)
        return data.get("keywords", [])

    def add_keywords(self, campaign_id: str, keywords: list, ad_type: str = "SP") -> dict:
        """
        批量添加关键词

        Args:
            campaign_id: 广告活动 ID
            keywords: [{"keywordText": "running shoes", "matchType": "PHRASE", "bid": 0.5}]
        """
        payload = {
            "campaignId": campaign_id,
            "keywords": keywords,
        }
        endpoint = f"/sp/{ad_type.lower()}/keywords"
        return self._request("POST", endpoint, data=payload)

    def update_keyword_bid(self, campaign_id: str, keyword_id: str, bid: float, ad_type: str = "SP") -> dict:
        """更新关键词竞价"""
        payload = {"bid": bid}
        endpoint = f"/sp/{ad_type.lower()}/keywords/{keyword_id}"
        return self._request("PUT", endpoint, data=payload)

    def remove_keywords(self, campaign_ids: list, keyword_ids: list, ad_type: str = "SP") -> dict:
        """批量删除关键词"""
        payload = {
            "campaignIds": campaign_ids,
            "keywordIds": keyword_ids,
        }
        endpoint = f"/sp/{ad_type.lower()}/keywords"
        return self._request("DELETE", endpoint, data=payload)

    # ==================== 产品/ASIN 管理 ====================

    def get_target_asins(self, campaign_id: str, ad_type: str = "SP") -> list:
        """获取广告活动中投放的 ASIN"""
        params = {"campaignId": campaign_id, "pageSize": 100}
        endpoint = f"/sp/{ad_type.lower()}/targetedProducts"
        data = self._request("GET", endpoint, params=params)
        return data.get("products", [])

    # ==================== 报告获取 ====================

    def get_report(self, report_type: str, start_date: str = None, end_date: str = None,
                   campaign_ids: list = None) -> dict:
        """
        创建并获取广告报告

        Args:
            report_type: "campaign" | "adGroup" | "keyword" | "targeting" | "product"
            start_date: YYYY-MM-DD
            end_date: YYYY-MM-DD
        """
        if not start_date:
            start_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        if not end_date:
            end_date = datetime.now().strftime("%Y-%m-%d")

        payload = {
            "reportType": report_type,
            "dateRange": {
                "startDate": start_date,
                "endDate": end_date,
            },
        }
        if campaign_ids:
            payload["campaignIds"] = campaign_ids

        endpoint = f"/reports"
        return self._request("POST", endpoint, data=payload)

    def get_report_status(self, report_id: str) -> dict:
        """查询报告生成状态"""
        endpoint = f"/reports/{report_id}"
        return self._request("GET", endpoint)

    def download_report(self, report_id: str) -> bytes:
        """下载报告文件"""
        endpoint = f"/reports/{report_id}/download"
        response = requests.get(
            f"{BASE_URL}{endpoint}",
            headers=self.auth.get_headers(),
            timeout=60,
        )
        response.raise_for_status()
        return response.content

    # ==================== 数据导出为 DataFrame ====================

    def campaigns_to_dataframe(self, ad_type: str = "SP", status: str = "enabled") -> pd.DataFrame:
        """将广告活动列表转为 DataFrame"""
        campaigns = self.get_campaigns(ad_type=ad_type, status=status)
        df = pd.DataFrame(campaigns)
        if not df.empty:
            df["dailyBudget"] = df.get("dailyBudget", 0)
            df["status"] = df.get("state", "")
        return df

    def keywords_to_dataframe(self, campaign_id: str, ad_type: str = "SP") -> pd.DataFrame:
        """将关键词列表转为 DataFrame"""
        keywords = self.get_keywords(campaign_id=campaign_id, ad_type=ad_type)
        return pd.DataFrame(keywords)

    # ==================== 概览统计 ====================

    def get_summary(self, days: int = 7, ad_type: str = "SP") -> dict:
        """
        获取近期广告概览统计
        """
        from_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")

        params = {
            "dateFrom": from_date,
            "dateTo": to_date,
        }

        # 获取活动总数、预算、花费等汇总数据
        endpoint = f"/sp/{ad_type.lower()}/summary"
        try:
            data = self._request("GET", endpoint, params=params)
            return data
        except Exception as e:
            console.print(f"[yellow]摘要接口不可用: {e}[/yellow]")
            return {}

    def print_campaign_summary(self, days: int = 7):
        """打印广告活动概览表格"""
        campaigns = self.get_campaigns(status="all", limit=50)

        if not campaigns:
            console.print("[yellow]没有找到广告活动[/yellow]")
            return

        table = Table(title="广告活动概览")
        table.add_column("活动名称", style="cyan")
        table.add_column("状态", justify="center")
        table.add_column("日预算", justify="right")
        table.add_column("广告组数", justify="right")
        table.add_column("类型", justify="center")

        for c in campaigns[:20]:
            status_color = {
                "enabled": "[green]● 启用[/green]",
                "paused": "[yellow]● 暂停[/yellow]",
                "archived": "[red]● 归档[/red]",
            }.get(c.get("state", ""), c.get("state", ""))

            budget = c.get("dailyBudget", "N/A")
            if isinstance(budget, (int, float)):
                budget = f"${budget:.2f}"

            table.add_row(
                c.get("campaignName", "未知"),
                status_color,
                str(budget),
                str(len(c.get("adGroupIds", []))),
                c.get("campaignType", "?"),
            )

        console.print(table)
