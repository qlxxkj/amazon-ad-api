# Amazon Advertising API 主入口
# 提供命令行交互界面

import sys
import argparse
from rich.console import Console
from rich.prompt import Prompt

from client import AmazonAdClient
from analyzer import AdAnalyzer
from auth import refresh_token_cmd, get_refresh_token_from_code

console = Console()


def cmd_list(args):
    """列出广告活动"""
    client = AmazonAdClient()
    campaigns = client.get_campaigns(ad_type=args.type, status=args.status, limit=args.limit)

    if not campaigns:
        console.print("[yellow]没有找到广告活动[/yellow]")
        return

    client.print_campaign_summary(days=7)


def cmd_analyze(args):
    """分析广告数据"""
    analyzer = AdAnalyzer()
    analyzer.print_analysis_report(days=args.days)


def cmd_create(args):
    """创建广告活动"""
    client = AmazonAdClient()

    campaign_data = {
        "campaignName": args.name,
        "campaignType": args.type or "SP",
        "state": "enabled",
        "dailyBudget": args.budget or 10.0,
        "bidding": {
            "dynamicBids": "DOWN_ONLY",
        },
    }

    if args.targeting:
        campaign_data["targeting"] = args.targeting

    try:
        result = client.create_campaign(campaign_data)
        console.print(f"[green]✓ 广告活动创建成功: {result.get('campaignId', '')}[/green]")
    except Exception as e:
        console.print(f"[red]✗ 创建失败: {e}[/red]")


def cmd_pause(args):
    """暂停广告活动"""
    client = AmazonAdClient()
    try:
        client.pause_campaign(args.campaign_id, args.type)
        console.print(f"[green]✓ 活动已暂停: {args.campaign_id}[/green]")
    except Exception as e:
        console.print(f"[red]✗ 暂停失败: {e}[/red]")


def cmd_enable(args):
    """启用广告活动"""
    client = AmazonAdClient()
    try:
        client.enable_campaign(args.campaign_id, args.type)
        console.print(f"[green]✓ 活动已启用: {args.campaign_id}[/green]")
    except Exception as e:
        console.print(f"[red]✗ 启用失败: {e}[/red]")


def cmd_keywords(args):
    """管理关键词"""
    client = AmazonAdClient()

    if args.action == "list":
        df = client.keywords_to_dataframe(args.campaign_id, args.type)
        if not df.empty:
            console.print(df.to_string(index=False))
        else:
            console.print("[yellow]没有找到关键词[/yellow]")

    elif args.action == "add":
        keywords = []
        for kw in args.keyword:
            parts = kw.split(":")
            if len(parts) >= 2:
                keywords.append({
                    "keywordText": parts[0].strip(),
                    "matchType": parts[1].strip().upper() if len(parts) > 1 else "EXACT",
                    "bid": float(parts[2]) if len(parts) > 2 else 0.5,
                })

        if keywords:
            result = client.add_keywords(args.campaign_id, keywords, args.type)
            console.print(f"[green]✓ 添加了 {len(keywords)} 个关键词[/green]")

    elif args.action == "bid":
        try:
            client.update_keyword_bid(args.campaign_id, args.keyword_id, args.bid, args.type)
            console.print(f"[green]✓ 关键词竞价已更新: {args.keyword_id}[/green]")
        except Exception as e:
            console.print(f"[red]✗ 更新失败: {e}[/red]")


def cmd_report(args):
    """生成广告报告"""
    analyzer = AdAnalyzer()
    df = analyzer.analyze_campaigns(days=args.days)

    if df.empty:
        console.print("[yellow]没有数据可导出[/yellow]")
        return

    output_file = args.output or f"ad_report_{args.days}days.csv"
    df.to_csv(output_file, index=False, encoding="utf-8-sig")
    console.print(f"[green]✓ 报告已导出到: {output_file}[/green]")


def cmd_interactive(args):
    """交互式模式"""
    console.print("[bold cyan]亚马逊广告管理工具 - 交互模式[/bold cyan]")
    console.print("输入数字选择操作，输入 'q' 退出\n")

    client = AmazonAdClient()
    analyzer = AdAnalyzer()

    while True:
        try:
            choice = Prompt.ask(
                "\n[bold]请选择操作[/bold]",
                choices=[
                    "1", "2", "3", "4", "5", "6", "7", "8", "9", "q",
                ],
                default="1",
            )

            if choice == "q":
                console.print("[green]再见![/green]")
                break
            elif choice == "1":
                console.print("\n[cyan]📋 广告活动列表[/cyan]")
                client.print_campaign_summary(days=7)
            elif choice == "2":
                console.print("\n[cyan]📊 广告数据分析[/cyan]")
                analyzer.print_analysis_report(days=7)
            elif choice == "3":
                cid = Prompt.ask("请输入广告活动 ID")
                console.print(f"\n[cyan]🔑 关键词列表: {cid}[/cyan]")
                df = client.keywords_to_dataframe(cid)
                if not df.empty:
                    console.print(df.to_string(index=False))
            elif choice == "4":
                console.print("\n[cyan]💡 优化建议[/cyan]")
                analyzer._print_suggestions()
            elif choice == "5":
                console.print("\n[cyan]📈 导出报告[/cyan]")
                df = analyzer.analyze_campaigns(days=7)
                if not df.empty:
                    df.to_csv("ad_report.csv", index=False, encoding="utf-8-sig")
                    console.print("[green]✓ 报告已导出到 ad_report.csv[/green]")
            elif choice == "6":
                console.print("\n[cyan]📝 创建广告活动[/cyan]")
                name = Prompt.ask("活动名称")
                budget = float(Prompt.ask("日预算 ($)", default="10.0"))
                result = client.create_campaign({
                    "campaignName": name,
                    "campaignType": "SP",
                    "state": "enabled",
                    "dailyBudget": budget,
                    "bidding": {"dynamicBids": "DOWN_ONLY"},
                })
                console.print(f"[green]✓ 创建成功: {result.get('campaignId', '')}[/green]")
            elif choice == "7":
                console.print("\n[cyan]⏸️  暂停活动[/cyan]")
                cid = Prompt.ask("活动 ID")
                client.pause_campaign(cid)
                console.print("[green]✓ 已暂停[/green]")
            elif choice == "8":
                console.print("\n[cyan]▶️  启用活动[/cyan]")
                cid = Prompt.ask("活动 ID")
                client.enable_campaign(cid)
                console.print("[green]✓ 已启用[/green]")
            elif choice == "9":
                console.print("\n[cyan]🔄 刷新 Token[/cyan]")
                refresh_token_cmd()

        except KeyboardInterrupt:
            console.print("\n[yellow]中断[/yellow]")
            break
        except Exception as e:
            console.print(f"[red]错误: {e}[/red]")


def main():
    parser = argparse.ArgumentParser(description="Amazon Advertising API 管理工具")
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # list
    p_list = subparsers.add_parser("list", help="列出广告活动")
    p_list.add_argument("--type", "-t", default="SP", help="广告类型: SP, SB, SD")
    p_list.add_argument("--status", "-s", default="enabled", help="状态: enabled, paused, archived, all")
    p_list.add_argument("--limit", "-l", type=int, default=50, help="返回数量")
    p_list.set_defaults(func=cmd_list)

    # analyze
    p_analyze = subparsers.add_parser("analyze", help="分析广告数据")
    p_analyze.add_argument("--days", "-d", type=int, default=7, help="分析天数")
    p_analyze.set_defaults(func=cmd_analyze)

    # create
    p_create = subparsers.add_parser("create", help="创建广告活动")
    p_create.add_argument("--name", "-n", required=True, help="活动名称")
    p_create.add_argument("--type", "-t", default="SP", help="广告类型")
    p_create.add_argument("--budget", "-b", type=float, default=10.0, help="日预算")
    p_create.set_defaults(func=cmd_create)

    # pause
    p_pause = subparsers.add_parser("pause", help="暂停广告活动")
    p_pause.add_argument("campaign_id", help="活动 ID")
    p_pause.set_defaults(func=cmd_pause)

    # enable
    p_enable = subparsers.add_parser("enable", help="启用广告活动")
    p_enable.add_argument("campaign_id", help="活动 ID")
    p_enable.set_defaults(func=cmd_enable)

    # keywords
    p_kw = subparsers.add_parser("keywords", help="管理关键词")
    p_kw.add_argument("campaign_id", help="活动 ID")
    p_kw.add_argument("--action", "-a", required=True, choices=["list", "add", "bid"], help="操作")
    p_kw.add_argument("--keyword", "-k", nargs="+", help="关键词 (格式: text:matchType:bid)")
    p_kw.add_argument("--bid", type=float, help="竞价金额")
    p_kw.add_argument("--keyword-id", help="关键词 ID")
    p_kw.set_defaults(func=cmd_keywords)

    # report
    p_report = subparsers.add_parser("report", help="导出广告报告")
    p_report.add_argument("--days", "-d", type=int, default=7, help="天数")
    p_report.add_argument("--output", "-o", help="输出文件名")
    p_report.set_defaults(func=cmd_report)

    # interactive
    p_interactive = subparsers.add_parser("interactive", "-i", help="交互模式")
    p_interactive.set_defaults(func=cmd_interactive)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    args.func(args)


if __name__ == "__main__":
    main()
