# 获取 Refresh Token 工具

import argparse
import sys
import os
from auth import get_refresh_token_from_code

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="用授权码换取 Refresh Token")
    parser.add_argument("--code", "-c", help="授权码（从浏览器地址栏复制）")
    parser.add_argument("--write", "-w", action="store_true", help="自动将 Refresh Token 写入 .env 文件")
    args = parser.parse_args()

    if not args.code:
        print("用法: python refresh_token.py --code YOUR_AUTH_CODE")
        print()
        print("获取步骤:")
        print("1. 在 .env 中填入 LWA_CLIENT_ID 和 LWA_CLIENT_SECRET")
        print("2. 浏览器打开:")
        print("   https://www.amazon.com/ap/oa?client_id=YOUR_CLIENT_ID&scope=profile&response_type=code&redirect_uri=https://localhost")
        print("3. 登录后复制 URL 中的 code 参数")
        print("4. 运行: python refresh_token.py --code xxxxx")
        sys.exit(1)

    try:
        refresh_token = get_refresh_token_from_code(args.code)
        if args.write:
            env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
            with open(env_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            updated = False
            new_lines = []
            for line in lines:
                if line.startswith("REFRESH_TOKEN="):
                    new_lines.append(f'REFRESH_TOKEN={refresh_token}\n')
                    updated = True
                else:
                    new_lines.append(line)
            if not updated:
                new_lines.append(f'\nREFRESH_TOKEN={refresh_token}\n')
            with open(env_path, "w", encoding="utf-8") as f:
                f.writelines(new_lines)
            print(f"\nRefresh Token 已自动写入 {env_path}")
    except Exception as e:
        print(f"\n错误: {e}")
        sys.exit(1)
