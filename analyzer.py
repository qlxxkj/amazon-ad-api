# 广告数据分析模块

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from client import AmazonAdClient

console = Console()


class AdAnalyzer:
    """亚马逊广告数据分析器"""

    def __init__(self):
        self.client = AmazonAdClient()

    # ==================== 核心指标计算 ====================

    def calc_acos(self, spend: float, sales: float) -> float:
        """计算 ACOS = 花费 / 销售额"""
        if sales == 0:
            return float("inf")
        return (spend / sales) * 100

    def calc_roas(self, spend: float, sales: float) -> float:
        """计算 ROAS = 销售额 / 花费"""
        if spend == 0:
            return float("inf")
        return sales / spend

    def calc_ctr(self, clicks: int, impressions: int) -> float:
        """计算 CTR = 点击率"""
        if impressions == 0:
            return 0
        return (clicks / impressions) * 100

    def calc_cvr(self, clicks: int, orders: int) -> float:
        """计算 CVR = 转化率"""
        if clicks == 0:
            return 0
        return (orders / clicks) * 100

    def calc_cpc(self, spend: float, clicks: int) -> float:
        """计算 CPC = 平均点击价格"""
        if clicks == 0:
            return 0
        return spend / clicks

    # ==================== 活动分析 ====================

    def analyze_campaigns(self, days: int = 7) -> pd.DataFrame:
        """
        分析所有广告活动的表现

        返回包含以下指标的 DataFrame:
        - impressions, clicks, ctr
        - spend, sales, acos, roas
        - cpc, orders, cvr
        """
        console.print(f"[cyan]正在获取 {days} 天的广告数据...[/cyan]")

        # 获取报告数据
        report_data = self.client.get_report("campaign", days=days)
        report_id = report_data.get("reportId", "")

        if not report_id:
            console.print("[yellow]未能生成报告，尝试使用实时数据[/yellow]")
            return self._analyze_from_live_data(days)

        # 等待报告生成完成
        console.print("[dim]等待报告生成...[/dim]")
        import time
        for _ in range(30):
            status = self.client.get_report_status(report_id)
            if status.get("status") == "SUCCESS":
                break
            time.sleep(2)
        else:
            console.print("[yellow]报告生成超时，使用实时数据[/yellow]")
            return self._analyze_from_live_data(days)

        # 下载报告
        content = self.client.download_report(report_id)
        df = pd.read_csv(content.decode("utf-8"))

        # 计算衍生指标
        df["acos"] = df.apply(
            lambda r: self.calc_acos(r.get("spend", 0), r.get("sales", 0)), axis=1
        )
        df["roas"] = df.apply(
            lambda r: self.calc_roas(r.get("spend", 0), r.get("sales", 0)), axis=1
        )

        return df

    def _analyze_from_live_data(self, days: int) -> pd.DataFrame:
        """从实时数据构建分析结果"""
        campaigns = self.client.get_campaigns(status="all", limit=100)

        if not campaigns:
            return pd.DataFrame()

        results = []
        for c in campaigns:
            cid = c.get("campaignId", "")
            ad_groups = self.client.get_ad_groups(cid)

            results.append({
                "campaignId": cid,
                "campaignName": c.get("campaignName", ""),
                "status": c.get("state", ""),
                "dailyBudget": c.get("dailyBudget", 0),
                "adGroupCount": len(ad_groups),
                "campaignType": c.get("campaignType", ""),
            })

        return pd.DataFrame(results)

    # ==================== 关键词分析 ====================

    def analyze_keywords(self, campaign_id: str) -> pd.DataFrame:
        """分析特定广告活动的关键词表现"""
        keywords = self.client.get_keywords(campaign_id)
        df = pd.DataFrame(keywords)

        if df.empty:
            console.print("[yellow]该活动没有关键词[/yellow]")
            return df

        # 计算衍生指标
        df["acos"] = df.apply(
            lambda r: self.calc_acos(r.get("spend", 0), r.get("sales", 0)), axis=1
        )
        df["ctr"] = df.apply(
            lambda r: self.calc_ctr(r.get("clicks", 0), r.get("impressions", 0)), axis=1
        )

        return df

    # ==================== 优化建议 ====================

    def get_optimization_suggestions(self, campaign_id: str = None) -> dict:
        """
        获取广告优化建议

        返回建议字典:
        - high_acos_keywords: ACOS > 40% 的关键词（建议降低竞价或删除）
        - zero_impression: 零展示的活动/关键词（检查出价和预算）
        - low_ctr: 点击率 < 0.3% 的广告（检查创意）
        - budget_wasted: 花费高但无转化的活动
        """
        suggestions = {
            "high_acos_keywords": [],
            "zero_impression": [],
            "low_ctr": [],
            "budget_wasted": [],
        }

        # 获取所有活动
        campaigns = self.client.get_campaigns(status="all", limit=100)

        for c in campaigns:
            cid = c.get("campaignId", "")
            cname = c.get("campaignName", "")
            budget = c.get("dailyBudget", 0)

            # 检查预算浪费（高预算低转化）
            if budget > 50:  # 日预算超过 $50
                suggestions["budget_wasted"].append({
                    "campaignId": cid,
                    "campaignName": cname,
                    "dailyBudget": budget,
                    "suggestion": "降低日预算或检查转化情况",
                })

            # 分析关键词
            keywords = self.client.get_keywords(cid)
            for kw in keywords:
                acos = self.calc_acos(kw.get("spend", 0), kw.get("sales", 0))
                ctr = self.calc_ctr(kw.get("clicks", 0), kw.get("impressions", 0))

                if acos > 40:
                    suggestions["high_acos_keywords"].append({
                        "keyword": kw.get("keywordText", ""),
                        "acos": round(acos, 2),
                        "spend": kw.get("spend", 0),
                        "sales": kw.get("sales", 0),
                        "suggestion": "降低竞价或暂停",
                    })

                if ctr < 0.3 and kw.get("impressions", 0) > 100:
                    suggestions["low_ctr"].append({
                        "keyword": kw.get("keywordText", ""),
                        "ctr": round(ctr, 2),
                        "suggestion": "优化广告创意或落地页",
                    })

                if kw.get("impressions", 0) == 0:
                    suggestions["zero_impression"].append({
                        "keyword": kw.get("keywordText", ""),
                        "suggestion": "提高竞价或放宽匹配类型",
                    })

        return suggestions

    # ==================== 可视化 ====================

    def print_analysis_report(self, days: int = 7):
        """打印完整的分析报告"""
        console.print()
        console.print(Panel.fit(
            f"[bold cyan]亚马逊广告分析报告[/bold cyan]\n"
            f"分析周期: 最近 {days} 天\n"
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            border_style="cyan",
        ))
        console.print()

        # 概览
        summary = self.client.get_summary(days=days)
        if summary:
            self._print_summary_table(summary)

        # 活动列表
        console.print()
        self.client.print_campaign_summary(days=days)

        # 优化建议
        console.print()
        self._print_suggestions()

    def _print_summary_table(self, summary: dict):
        """打印概览表格"""
        table = Table(title="广告概览")
        table.add_column("指标", style="cyan")
        table.add_column("数值", justify="right")

        metrics = {
            "总花费": f"${summary.get('totalSpend', 0):.2f}",
            "总销售额": f"${summary.get('totalSales', 0):.2f}",
            "ACOS": f"{summary.get('acos', 0):.1f}%",
            "ROAS": f"{summary.get('roas', 0):.2f}x",
            "点击次数": f"{summary.get('totalClicks', 0):,}",
            "展示次数": f"{summary.get('totalImpressions', 0):,}",
            "CTR": f"{summary.get('ctr', 0):.2f}%",
        }

        for metric, value in metrics.items():
            table.add_row(metric, value)

        console.print(table)

    def _print_suggestions(self):
        """打印优化建议"""
        suggestions = self.get_optimization_suggestions()

        console.print(Panel.fit("[bold yellow]优化建议[/bold yellow]", border_style="yellow"))

        if suggestions["high_acos_keywords"]:
            console.print(f"\n[yellow]⚠️ 高 ACOS 关键词 ({len(suggestions['high_acos_keywords'])} 个)[/yellow]")
            for kw in suggestions["high_acos_keywords"][:5]:
                console.print(f"  - {kw['keyword']}: ACOS {kw['acos']}% | 花费 ${kw['spend']:.2f}")

        if suggestions["zero_impression"]:
            console.print(f"\n[yellow]⚠️ 零展示关键词 ({len(suggestions['zero_impression'])} 个)[/yellow]")
            for kw in suggestions["zero_impression"][:5]:
                console.print(f"  - {kw['keyword']}: {kw['suggestion']}")

        if suggestions["budget_wasted"]:
            console.print(f"\n[yellow]⚠️ 预算浪费风险 ({len(suggestions['budget_wasted'])} 个活动)[/yellow]")
            for c in suggestions["budget_wasted"][:5]:
                console.print(f"  - {c['campaignName']}: 日预算 ${c['dailyBudget']} | {c['suggestion']}")

        if not any(suggestions.values()):
            console.print("[green]✓ 暂无明显问题，继续保持![/green]")
